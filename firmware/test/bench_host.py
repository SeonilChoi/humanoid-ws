#!/usr/bin/env python3
"""B2 bench host for the ESP32-S3 safety board: stands in for the controller (no ROS, no motors).

Sends HOST_HELLO (1 s) and HOST_CMD (50 Hz) like the controller and prints ESP_STATUS and ESP_AUX
(battery-side voltage and battery temperatures of the safety carrier board; report only).
Frame format: humanoid-interfaces safety_frame/frame.h (PROTO_MAJOR must match the firmware).

    pip install pyserial
    python firmware/test/bench_host.py /dev/esp32_safety        # Windows: COM5

ESP_AUX also carries the longest time between two stop-decision ticks and, per input, the largest
difference between its two samples. Both are printed when a new maximum of this run appears, and
once more on quit.

Type a key and Enter:
    r  re-arm (one rising edge of the re-arm sequence = the joystick release combo)
    p  toggle the power request (off = the controller asks for motor power off)
    f  freeze / unfreeze the heartbeat counter (frames still go out, counter stops)
    s  stop / resume sending anything (like killing the controller)
    t  ToF floor calibration pulse
    q  quit (closing the port: the ESP32 sees the heartbeat stop)
"""
import struct
import sys
import threading
import time

import serial

PROTO_MAJOR, PROTO_MINOR = 2, 1
SYNC = b"\xa5\x5a"
HOST_HELLO, HOST_CMD, ESP_HELLO, ESP_STATUS, ESP_AUX = 0x01, 0x02, 0x81, 0x82, 0x83
CMD_POWER_REQ, CMD_TOF_CAL = 0x01, 0x08
STATES = {0: "TRIPPED", 1: "ARMING", 2: "ARMED", 3: "FAULT"}
TRIPS = {0: "-", 1: "reset", 2: "heartbeat lost", 3: "host power off", 4: "chain open (e-stop)",
         5: "arm failed", 7: "latched fault"}
FAULTS = {0x0001: "WELD", 0x0002: "ADC"}
STOPS = {0x01: "TOF_NEAR", 0x02: "TOF_FAULT", 0x04: "TOF_UNCAL", 0x08: "BATT_LOW", 0x10: "POWER_OFF"}


def aux_text(valid: bool, fault: bool, text: str) -> str:
    return text if valid else ("FAULT" if fault else "not read yet")


def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def frame(kind: int, payload: bytes) -> bytes:
    body = bytes([kind, len(payload)]) + payload
    return SYNC + body + struct.pack("<H", crc16(body))


def bits(value: int, names: dict) -> str:
    return ",".join(n for b, n in names.items() if value & b) or "-"


class Bench:
    def __init__(self, port: str):
        self.ser = serial.Serial(port, 460800, timeout=0.005)
        self.counter = 0
        self.rearm_seq = 0
        self.power_req = True
        self.frozen = False
        self.silent = False
        self.tof_cal_until = 0.0
        self.running = True
        self.last_line = ""
        self.last_aux = ""
        self.gap_max_us = 0
        self.diff_max_mv = [0, 0, 0]

    def send_loop(self):
        next_cmd = next_hello = time.monotonic()
        while self.running:
            now = time.monotonic()
            if not self.silent:
                if now >= next_hello:
                    self.ser.write(frame(HOST_HELLO, bytes([PROTO_MAJOR, PROTO_MINOR])))
                    next_hello = now + 1.0
                if now >= next_cmd:
                    if not self.frozen:
                        self.counter = (self.counter + 1) & 0xFFFFFFFF
                    flags = (CMD_POWER_REQ if self.power_req else 0) | (CMD_TOF_CAL if now < self.tof_cal_until else 0)
                    self.ser.write(frame(HOST_CMD, struct.pack("<IBBB", self.counter, 0, flags, self.rearm_seq)))
            next_cmd += 0.02
            time.sleep(max(0.0, next_cmd - time.monotonic()))

    def read_loop(self):
        buf = b""
        while self.running:
            buf += self.ser.read(256)
            while True:
                i = buf.find(SYNC)
                if i < 0 or len(buf) < i + 4:
                    buf = buf[max(0, len(buf) - 1):] if i < 0 else buf[i:]
                    break
                kind, n = buf[i + 2], buf[i + 3]
                if len(buf) < i + 6 + n:
                    buf = buf[i:]
                    break
                body, crc = buf[i + 2:i + 4 + n], struct.unpack("<H", buf[i + 4 + n:i + 6 + n])[0]
                buf = buf[i + 6 + n:]
                if crc16(body) != crc:
                    continue
                self.handle(kind, body[2:])

    def handle(self, kind: int, p: bytes):
        if kind == ESP_HELLO and len(p) == 14:
            print(f"ESP hello: proto {p[0]}.{p[1]}, fw {p[2]}.{p[3]}.{p[4]} ({p[5:13].decode(errors='replace')}), "
                  f"reset reason {p[13]}" + ("" if p[0] == PROTO_MAJOR else "  <-- PROTO_MAJOR differs"))
        elif kind == ESP_STATUS and len(p) == 16:
            st, trip, faults, stops, coil, mv, tof, age, up = struct.unpack("<BBHBBHHHI", p)
            line = (f"{STATES.get(st, st):8} coil {'ON ' if coil else 'off'} trip {TRIPS.get(trip, trip):20} "
                    f"V {mv / 1000:5.2f} faults {bits(faults, FAULTS):9} stop {bits(stops, STOPS):18} "
                    f"tof {'-' if tof == 0xFFFF else tof} mm | power_req {int(self.power_req)} "
                    f"{'FROZEN ' if self.frozen else ''}{'SILENT' if self.silent else ''}")
            if line != self.last_line:   # print changes only (voltage noise aside, a quiet bench prints little)
                print(f"{time.strftime('%H:%M:%S')} {line}")
                self.last_line = line
        elif kind == ESP_AUX and len(p) == 15:
            mv, t1, t2, fl, gap_us, *diff = struct.unpack("<HhhBH3H", p)
            if gap_us > self.gap_max_us or any(d > m for d, m in zip(diff, self.diff_max_mv)):
                self.gap_max_us = max(self.gap_max_us, gap_us)
                self.diff_max_mv = [max(d, m) for d, m in zip(diff, self.diff_max_mv)]
                print(f"{time.strftime('%H:%M:%S')} {self.max_text()}")
            line = (f"aux: battery {aux_text(fl & 0x01, fl & 0x08, f'{mv / 1000:.1f} V')}, "
                    f"temp1 {aux_text(fl & 0x02, fl & 0x10, f'{t1 / 10:.0f} C')}, "
                    f"temp2 {aux_text(fl & 0x04, fl & 0x20, f'{t2 / 10:.0f} C')}")
            if line != self.last_aux:   # rounded, so a steady bench prints once
                print(f"{time.strftime('%H:%M:%S')} {line}")
                self.last_aux = line

    def max_text(self) -> str:
        gap = ">= 65535" if self.gap_max_us >= 65535 else str(self.gap_max_us)
        d = self.diff_max_mv
        return (f"max of this run: tick gap {gap} us, sample difference battery {d[0]} mV, "
                f"temp1 {d[1]} mV, temp2 {d[2]} mV")

    def keys(self):
        for raw in sys.stdin:
            k = raw.strip().lower()
            if k == "r":
                self.rearm_seq = (self.rearm_seq + 1) & 0xFF
                print("re-arm")
            elif k == "p":
                self.power_req = not self.power_req
                print("power request", "on" if self.power_req else "off")
            elif k == "f":
                self.frozen = not self.frozen
                print("counter", "frozen" if self.frozen else "running")
            elif k == "s":
                self.silent = not self.silent
                print("sending", "stopped" if self.silent else "resumed")
            elif k == "t":
                self.tof_cal_until = time.monotonic() + 0.2
                print("ToF calibration")
            elif k == "q":
                break
        self.running = False


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    bench = Bench(sys.argv[1])
    for target in (bench.send_loop, bench.read_loop):
        threading.Thread(target=target, daemon=True).start()
    print(__doc__.split("Type a key")[1].strip())
    bench.keys()
    print(bench.max_text())
    time.sleep(0.05)
    bench.ser.close()


if __name__ == "__main__":
    main()
