"""PC tests for the ARTI-H1 firmware logic (pure C modules, built as a DLL/shared lib).

Run:  python firmware/test/test_logic.py
Needs clang (LLVM). No C library is needed: the modules use only stdint/stdbool/stddef.
"""
import ctypes as C
import math
import os
import platform
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.dirname(HERE)
# The frame codec has one copy, in the humanoid-interfaces folder at the top of this repository.
FRAME = os.path.join(os.path.dirname(os.path.dirname(FW)), "humanoid-interfaces", "safety_frame")
SRC = [os.path.join(FRAME, "frame.c")] + [
    os.path.join(FW, "safety-esp32", "lib", "safety_core", f) for f in ("safety_core.c", "tof_filter.c", "aux_core.c")
] + [os.path.join(FW, "estop-wireless", "lib", "estop_link", "estop_link.c")]
INC = [FRAME, os.path.join(FW, "safety-esp32", "lib", "safety_core"),
       os.path.join(FW, "estop-wireless", "lib", "estop_link")]


def build():
    clang = shutil.which("clang") or r"C:\Program Files\LLVM\bin\clang.exe"
    out_dir = tempfile.mkdtemp()
    win = platform.system() == "Windows"
    lib = os.path.join(out_dir, "fwlogic.dll" if win else "libfwlogic.so")
    cmd = [clang, "-std=c11", "-O1", "-Wall", "-Wextra", "-Werror", "-shared", "-ffreestanding", "-nostdlib"]
    cmd += ["-I" + i for i in INC] + SRC + ["-o", lib]
    if win:
        cmd += ["-fuse-ld=lld", "-Wl,/noentry", "-Wl,/export:frame_crc16"]
        exports = ["frame_encode", "frame_parser_init", "frame_parser_feed", "host_cmd_pack", "host_cmd_unpack",
                   "esp_status_pack", "esp_status_unpack", "esp_hello_pack", "esp_hello_unpack",
                   "safety_default_cfg", "safety_init", "safety_on_hello", "safety_on_cmd", "safety_on_tof",
                   "safety_tick", "safety_take_tof_cal", "safety_status", "tof_filter_init", "tof_zone_valid",
                   "tof_calibrate", "tof_obstacle_min", "tof_floor_ok", "estop_encode", "estop_decode", "estop_rx_init",
                   "estop_rx_on_packet", "estop_rx_tick", "estop_tx_init", "estop_tx_tick",
                   "esp_aux_pack", "esp_aux_unpack", "aux_pair_mv", "aux_batt_pin_mv", "aux_ntc_dc", "aux_led"]
        cmd += ["-Wl,/export:" + e for e in exports]
    else:
        cmd += ["-fPIC"]
    subprocess.run(cmd, check=True)
    return C.CDLL(lib)


L = build()

u8, u16, u32, b = C.c_uint8, C.c_uint16, C.c_uint32, C.c_bool


class HostCmd(C.Structure):
    _fields_ = [("counter", u32), ("mode", u8), ("flags", u8), ("rearm_seq", u8)]


class EspStatus(C.Structure):
    _fields_ = [("state", u8), ("trip_reason", u8), ("faults", u16), ("stop_flags", u8), ("coil", u8),
                ("motor_mv", u16), ("tof_min_mm", u16), ("tof_age_ms", u16), ("uptime_ms", u32)]


class EspAux(C.Structure):
    _fields_ = [("batt_mv", u16), ("temp_dc", C.c_int16 * 2), ("flags", u8), ("tick_gap_max_us", u16), ("diff_max_mv", u16 * 3)]


class Parser(C.Structure):
    _fields_ = [("st", u8), ("type", u8), ("len", u8), ("idx", u8), ("payload", u8 * 32), ("crc_lo", u8),
                ("crc_errors", u32)]


class Cfg(C.Structure):
    _fields_ = [("hb_timeout_ms", u32), ("v_on_min_mv", u16), ("v_off_max_mv", u16), ("t_on_ms", u32),
                ("t_drop_ms", u32), ("t_off_ms", u32), ("v_low_mv", u16),
                ("tof_stop_mm", u16), ("tof_timeout_ms", u32), ("t_chain_ms", u32)]


class Safety(C.Structure):  # opaque, sized generously
    _fields_ = [("raw", u8 * 512)]


class Hb(C.Structure):
    _fields_ = [("pair_id", u8), ("boot_id", u32), ("seq", u32)]


class Rx(C.Structure):
    _fields_ = [("relay", b), ("have_link", b), ("good", u8), ("boot_id", u32), ("last_seq", u32), ("last_ok_ms", u32)]


class Tx(C.Structure):
    _fields_ = [("released", b), ("raw_released", b), ("raw_since_ms", u32)]


class Tof(C.Structure):
    _fields_ = [("base_mm", u16 * 64), ("margin_mm", u16), ("max_range_mm", u16), ("calibrated", b)]


L.frame_crc16.restype = u16
L.frame_encode.restype = C.c_size_t
L.frame_encode.argtypes = [u8, C.c_void_p, u8, C.c_void_p, C.c_size_t]
L.frame_parser_feed.restype = b
L.frame_parser_feed.argtypes = [C.c_void_p, u8]
L.safety_tick.restype = b
L.safety_tick.argtypes = [C.c_void_p, u32, u16, b, b]
L.safety_on_hello.restype = b
L.safety_on_hello.argtypes = [C.c_void_p, u32, u8, u8]
L.safety_on_cmd.argtypes = [C.c_void_p, u32, C.c_void_p]
L.safety_on_tof.argtypes = [C.c_void_p, u32, u16, b, b]
L.safety_init.argtypes = [C.c_void_p, C.c_void_p, u32]
L.safety_status.argtypes = [C.c_void_p, u32, C.c_void_p]
L.safety_take_tof_cal.restype = b
L.tof_obstacle_min.restype = u16
L.tof_calibrate.restype = C.c_int
L.tof_floor_ok.restype = b
L.tof_floor_ok.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p, C.c_int, u8]
L.tof_filter_init.argtypes = [C.c_void_p, u16, u16]
L.estop_rx_tick.restype = b
L.estop_rx_tick.argtypes = [C.c_void_p, u32]
L.estop_rx_on_packet.argtypes = [C.c_void_p, u32, C.c_void_p]
L.estop_tx_tick.restype = C.c_int
L.estop_tx_tick.argtypes = [C.c_void_p, u32, b]
L.estop_tx_init.argtypes = [C.c_void_p, u32]
L.estop_decode.restype = b
L.estop_decode.argtypes = [C.c_void_p, C.c_size_t, u8, C.c_void_p]
L.estop_encode.restype = C.c_size_t
L.esp_aux_pack.restype = u8
L.esp_aux_pack.argtypes = [C.c_void_p, C.c_void_p]
L.esp_aux_unpack.restype = u8
L.esp_aux_unpack.argtypes = [C.c_void_p, u8, C.c_void_p]
L.aux_pair_mv.restype = b
L.aux_pair_mv.argtypes = [u16, u16, u16, u16, C.c_void_p]
L.aux_batt_pin_mv.restype = b
L.aux_batt_pin_mv.argtypes = [u16, u16, C.c_void_p]
L.aux_ntc_dc.restype = b
L.aux_ntc_dc.argtypes = [u16, u16, C.c_void_p]
L.aux_led.restype = b
L.aux_led.argtypes = [b, u8, b, u32]

ST_TRIPPED, ST_ARMING, ST_ARMED, ST_FAULT = range(4)
TRIP = dict(NONE=0, RESET=1, HB=2, HOST_OFF=3, CHAIN=4, ARM_FAIL=5, FAULT=7)
POWER, TOFCAL = 1, 8
PROTO_MAJOR = 2  # safety_frame/frame.h
V_ON = 26000

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("FAIL:", msg)


# ---------------------------------------------------------------- frame
def frame(t, payload):
    buf = (u8 * 64)()
    p = (u8 * len(payload))(*payload)
    n = L.frame_encode(t, p, len(payload), buf, 64)
    return bytes(buf[:n])


def parse(data):
    p = Parser()
    L.frame_parser_init(C.byref(p))
    got = []
    for x in data:
        if L.frame_parser_feed(C.byref(p), x):
            got.append((p.type, bytes(p.payload[:p.len])))
    return got, p.crc_errors


def test_frame():
    check(L.frame_crc16(b"123456789", 9) == 0x29B1, "crc16 CCITT-FALSE check value")
    f = frame(0x02, [1, 2, 3, 4, 5, 6, 7])
    got, err = parse(b"\x00\xa5\xa5" + f + b"\x5a" + f)
    check(got == [(0x02, bytes([1, 2, 3, 4, 5, 6, 7]))] * 2 and err == 0, "parser resyncs on noise")
    bad = bytearray(f)
    bad[5] ^= 0xFF
    got, err = parse(bytes(bad) + f)
    check(got == [(0x02, bytes([1, 2, 3, 4, 5, 6, 7]))] and err == 1, "bad crc dropped, next frame ok")
    got, _ = parse(b"\xa5\x5a\x02\xff" + f)
    check(len(got) == 1, "oversize length rejected")
    c = HostCmd(0xDEADBEEF, 1, 5, 9)
    out = (u8 * 7)()
    check(L.host_cmd_pack(C.byref(c), out) == 7, "host_cmd len")
    c2 = HostCmd()
    L.host_cmd_unpack(out, 7, C.byref(c2))
    check((c2.counter, c2.mode, c2.flags, c2.rearm_seq) == (0xDEADBEEF, 1, 5, 9), "host_cmd roundtrip")
    check(L.host_cmd_unpack(out, 6, C.byref(c2)) == 0, "host_cmd wrong len rejected")
    s = EspStatus(2, 0, 3, 0x11, 1, 25123, 456, 12, 123456)
    o = (u8 * 16)()
    L.esp_status_pack(C.byref(s), o)
    s2 = EspStatus()
    L.esp_status_unpack(o, 16, C.byref(s2))
    check(bytes(s2) == bytes(s), "status roundtrip")


# ---------------------------------------------------------------- safety core
class Rig:
    def __init__(self, **cfg):
        self.c = Cfg()
        L.safety_default_cfg(C.byref(self.c))
        for k, v in cfg.items():
            setattr(self.c, k, v)
        self.s = Safety()
        self.t = 0
        self.mv = 0
        self.chain = True  # coil supply after the e-stops and the relay
        self.counter = 0
        self.flags = 0
        self.rearm = 0
        L.safety_init(C.byref(self.s), C.byref(self.c), 0)

    def hello(self, major=PROTO_MAJOR):
        return L.safety_on_hello(C.byref(self.s), self.t, major, 0)

    def cmd(self, stuck=False):
        if not stuck:
            self.counter += 1
        c = HostCmd(self.counter, 1, self.flags, self.rearm & 0xFF)
        L.safety_on_cmd(C.byref(self.s), self.t, C.byref(c))

    def tick(self, adc_ok=True):
        return L.safety_tick(C.byref(self.s), self.t, self.mv, adc_ok, self.chain)

    def status(self):
        o = EspStatus()
        L.safety_status(C.byref(self.s), self.t, C.byref(o))
        return o

    def run(self, ms, send=True, stuck=False, coil_drives_v=True):
        """Advance ms in 1 ms ticks; host sends every 20 ms; motor voltage follows the coil."""
        coil = None
        for _ in range(ms):
            self.t += 1
            if send and self.t % 20 == 0:
                self.cmd(stuck)
            coil = self.tick()
            if coil_drives_v:
                self.mv = V_ON if coil else 0
        return coil

    def arm(self):
        self.hello()
        self.flags = POWER
        self.run(40)
        self.rearm += 1
        self.run(40)
        return self.status()


def test_boot_never_arms():
    r = Rig()
    r.hello()
    r.flags = POWER
    r.rearm = 7  # host had already counted re-arms before the ESP32 reset
    check(not r.run(200), "boot: coil stays off without an edge")
    st = r.status()
    check(st.state == ST_TRIPPED and st.trip_reason == TRIP["RESET"], "boot: tripped/reset")
    check(st.stop_flags & 0x10, "boot: POWER_OFF flag")


def test_arm_and_heartbeat_loss():
    r = Rig()
    st = r.arm()
    check(st.state == ST_ARMED and st.coil == 1, "arm: armed")
    t0 = r.t
    coil = r.run(150, send=False)
    st = r.status()
    check(not coil and st.trip_reason == TRIP["HB"], "hb loss trips")
    check(r.t - t0 <= 150, "hb loss within timeout window")
    # find the actual cut time
    r2 = Rig()
    r2.arm()
    t0 = r2.t
    while r2.run(1, send=False):
        pass
    check(r2.t - t0 <= r2.c.hb_timeout_ms + 20, f"hb cut after {r2.t - t0} ms")


def test_stuck_counter_trips():
    r = Rig()
    r.arm()
    check(not r.run(200, stuck=True), "stuck counter trips")
    check(r.status().trip_reason == TRIP["HB"], "stuck counter reason")


def test_reconnect_needs_hello_and_new_edge():
    r = Rig()
    r.arm()
    r.run(200, send=False)  # host dies
    r.rearm += 1            # restarted host with a different seq
    check(not r.run(100), "commands without hello are ignored")
    r.hello()
    check(not r.run(100), "first command after hello is only a baseline")
    r.rearm += 1
    check(r.run(60), "new edge after hello re-arms")


def test_chain_open_latches():
    r = Rig()
    r.arm()
    r.run(5, coil_drives_v=False)
    r.mv = 0  # e-stop opens the coil chain in hardware
    check(not r.run(40, coil_drives_v=False), "chain open trips")
    check(r.status().trip_reason == TRIP["CHAIN"], "chain open reason")
    r.mv = V_ON  # releasing the button alone; voltage stays off since coil is off
    r.mv = 0
    check(not r.run(200), "releasing the button does not re-arm")


def test_voltage_glitch_tolerated():
    r = Rig()
    r.arm()
    for _ in range(3):
        r.mv = 0
        r.t += 1
        r.tick()
        r.mv = V_ON
        r.run(5, coil_drives_v=False)
    check(r.status().state == ST_ARMED, "short dips under t_drop do not trip")


def test_chain_sense_latches_before_voltage_drops():
    r = Rig()
    r.arm()
    r.chain = False  # wireless relay opens; the driver capacitors keep the motor voltage up
    r.run(5, coil_drives_v=False)
    st = r.status()
    check(st.state == ST_TRIPPED and st.trip_reason == TRIP["CHAIN"] and not st.coil, "chain sense trips at once")
    check(r.mv == V_ON, "test premise: motor voltage still up")
    r.chain = True  # the link is back 0.2 s later
    check(not r.run(300, coil_drives_v=False), "chain back: the coil stays off without a new re-arm")
    check(r.status().state == ST_TRIPPED, "chain back: still tripped")


def test_chain_noise_tolerated():
    r = Rig()
    r.arm()
    for _ in range(3):
        r.chain = False
        r.t += 1
        r.tick()  # one bad sample, shorter than t_chain_ms
        r.chain = True
        r.run(5, coil_drives_v=False)
    check(r.status().state == ST_ARMED, "single bad chain sample does not trip")


def test_rearm_refused_while_chain_open():
    r = Rig()
    r.hello()
    r.flags = POWER
    r.chain = False  # e-stop still pressed
    r.run(40)
    r.rearm += 1
    check(not r.run(100), "no arm while the chain is open")
    st = r.status()
    check(st.state == ST_TRIPPED and st.trip_reason == TRIP["CHAIN"], "refusal reason is chain open")
    r.chain = True
    check(not r.run(100), "releasing the button after the edge does not arm")
    r.rearm += 1
    check(r.run(60), "a new edge with the chain closed arms")


def test_arm_fail_when_contactor_does_not_close():
    r = Rig()
    r.hello()
    r.flags = POWER
    r.run(40)
    r.rearm += 1
    r.run(400, coil_drives_v=False)  # chain closed but the voltage never rises
    st = r.status()
    check(st.state == ST_TRIPPED and st.trip_reason == TRIP["ARM_FAIL"] and not st.coil, "arm fail")


def test_rearm_refused_conditions():
    r = Rig()
    r.hello()
    r.flags = 0  # no power request
    r.run(40)
    r.rearm += 1
    check(not r.run(40), "no power_req: no arm")
    r.flags = POWER
    r.mv = 9000  # contactor not proven open
    r.rearm += 1
    check(not r.run(40, coil_drives_v=False), "voltage present: no arm")


def test_host_off():
    r = Rig()
    r.arm()
    r.flags = 0
    check(not r.run(40), "power_req cleared trips")
    check(r.status().trip_reason == TRIP["HOST_OFF"], "host off reason")


def test_weld_fault_latches():
    r = Rig(t_off_ms=500)
    r.arm()
    r.flags = 0
    r.run(30)
    r.mv = V_ON  # contactor welded: voltage stays after coil off
    r.run(600, coil_drives_v=False)
    st = r.status()
    check(st.state == ST_FAULT and st.faults & 1, "weld fault latched")
    r.mv = 0
    r.flags = POWER
    r.rearm += 1
    check(not r.run(100), "no re-arm in fault")


def test_adc_fault():
    r = Rig()
    r.arm()
    r.t += 1
    check(not r.tick(adc_ok=False), "adc fault cuts")
    check(r.status().state == ST_FAULT, "adc fault latched")


def test_armed_holds_power():
    r = Rig()
    r.arm()
    r.flags = POWER | 0x06  # unknown flag bits (0x02, 0x04 are not used) change nothing
    check(r.run(5000), "armed: power kept while the host requests it")
    check(r.status().state == ST_ARMED and r.status().trip_reason == TRIP["NONE"], "armed: no trip")


def test_tof_flags_and_cal_edge():
    r = Rig()
    r.hello()
    r.run(40)
    st = r.status()
    check(st.stop_flags & 0x02, "no tof yet: TOF_FAULT")
    L.safety_on_tof(C.byref(r.s), r.t, 300, True, True)
    check(r.status().stop_flags & 0x01, "tof 300 < 400: NEAR")
    L.safety_on_tof(C.byref(r.s), r.t, 0xFFFF, False, True)
    st = r.status()
    check(not (st.stop_flags & 0x01) and st.stop_flags & 0x04, "no obstacle; uncalibrated flag")
    L.safety_on_tof(C.byref(r.s), r.t, 0xFFFF, True, True)
    check(not (r.status().stop_flags & 0x07), "calibrated, floor in view: no tof flag")
    L.safety_on_tof(C.byref(r.s), r.t, 0xFFFF, True, False)
    check(r.status().stop_flags & 0x02, "fresh frame but blind: TOF_FAULT")
    r.run(400)
    check(r.status().stop_flags & 0x02, "stale tof: TOF_FAULT")
    r.flags = TOFCAL
    r.run(40)
    check(L.safety_take_tof_cal(C.byref(r.s)), "tof cal edge seen")
    r.run(40)
    check(not L.safety_take_tof_cal(C.byref(r.s)), "tof cal edge only once")


def test_proto_mismatch():
    r = Rig()
    check(not r.hello(major=PROTO_MAJOR - 1), "major mismatch refused")
    r.flags = POWER
    r.run(40)
    r.rearm += 1
    check(not r.run(100), "no arm without matching hello")


# ---------------------------------------------------------------- tof filter
def test_tof_filter():
    f = Tof()
    L.tof_filter_init(C.byref(f), 80, 2000)
    d = (C.c_int16 * 64)(*([600] * 32 + [0] * 32))
    st = (u8 * 64)(*([5] * 32 + [255] * 32))
    nt = (u8 * 64)(*([1] * 32 + [0] * 32))
    check(L.tof_obstacle_min(C.byref(f), d, st, nt, 64) == 600, "uncalibrated: floor counts")
    check(L.tof_calibrate(C.byref(f), d, st, nt, 64) == 32, "calibrate sees 32 floor zones")
    check(L.tof_obstacle_min(C.byref(f), d, st, nt, 64) == 0xFFFF, "floor rejected")
    d[3] = 450
    check(L.tof_obstacle_min(C.byref(f), d, st, nt, 64) == 450, "hand over the floor detected")
    d[3] = 540
    check(L.tof_obstacle_min(C.byref(f), d, st, nt, 64) == 0xFFFF, "within margin ignored")
    d[40], st[40], nt[40] = 900, 5, 1
    check(L.tof_obstacle_min(C.byref(f), d, st, nt, 64) == 900, "return in an empty zone counts")
    st[40] = 4
    check(L.tof_obstacle_min(C.byref(f), d, st, nt, 64) == 0xFFFF, "invalid status ignored")
    check(L.tof_floor_ok(C.byref(f), d, st, nt, 64, 25), "floor in view")
    for i in range(30):
        st[i], nt[i] = 255, 0  # covered lens: 2 of 32 floor zones left
    check(not L.tof_floor_ok(C.byref(f), d, st, nt, 64, 25), "blind: floor gone and nothing else seen")
    check(L.tof_obstacle_min(C.byref(f), d, st, nt, 64) == 0xFFFF, "blind frame alone reports no obstacle")
    for i in range(30):
        d[i], st[i], nt[i] = 200, 5, 1  # a wall right in front is a return, not blindness
    check(L.tof_floor_ok(C.byref(f), d, st, nt, 64, 25), "obstacle covering the view is not blind")
    g = Tof()
    L.tof_filter_init(C.byref(g), 80, 2000)
    check(L.tof_floor_ok(C.byref(g), d, st, nt, 0, 25), "not calibrated: never blind")


# ---------------------------------------------------------------- wireless e-stop
def pkt(boot, seq, pair=3):
    h = Hb(pair, boot, seq)
    out = (u8 * 12)()
    L.estop_encode(C.byref(h), out)
    return bytes(out)


def rx_feed(r, t, data, pair=3):
    h = Hb()
    buf = (u8 * len(data))(*data)
    if L.estop_decode(buf, len(data), pair, C.byref(h)):
        L.estop_rx_on_packet(C.byref(r), t, C.byref(h))
        return True
    return False


def test_estop_codec():
    check(rx_feed(Rx(), 0, pkt(1, 1)), "decode ok")
    check(not rx_feed(Rx(), 0, pkt(1, 1, pair=4)), "other pair rejected")
    check(not rx_feed(Rx(), 0, pkt(1, 1)[:11]), "short rejected")


def test_estop_rx():
    r = Rx()
    L.estop_rx_init(C.byref(r))
    check(not L.estop_rx_tick(C.byref(r), 0), "boot: relay off")
    t, seq = 0, 0
    closed_at = None
    for _ in range(10):
        t += 20
        seq += 1
        rx_feed(r, t, pkt(9, seq))
        if L.estop_rx_tick(C.byref(r), t) and closed_at is None:
            closed_at = seq
    check(closed_at == 5, f"relay closes after 5 heartbeats (got {closed_at})")
    # transmitter stops (button pressed): relay must open within 200 ms + one tick
    last = t
    while L.estop_rx_tick(C.byref(r), t):
        t += 1
    check(t - last <= 201, f"relay opens {t - last} ms after last heartbeat")
    # replay of old packets must not close it
    for s in range(1, 11):
        t += 20
        rx_feed(r, t, pkt(9, s))
    # have_link was dropped, so the first replay starts a count; seq must still rise
    r2 = Rx()
    L.estop_rx_init(C.byref(r2))
    t = 0
    for s in range(1, 8):
        t += 20
        rx_feed(r2, t, pkt(9, s))
    check(L.estop_rx_tick(C.byref(r2), t), "closed")
    for _ in range(20):
        t += 20
        rx_feed(r2, t, pkt(9, 5))  # repeated old seq
    check(not L.estop_rx_tick(C.byref(r2), t), "duplicates do not keep it closed")
    # transmitter reboot opens the relay
    r3 = Rx()
    L.estop_rx_init(C.byref(r3))
    t = 0
    for s in range(1, 8):
        t += 20
        rx_feed(r3, t, pkt(9, s))
    t += 20
    rx_feed(r3, t, pkt(10, 1))
    check(not L.estop_rx_tick(C.byref(r3), t), "new boot_id opens relay")


def ntc_pin_mv(temp_c):
    r = 10000 * math.exp(3950 * (1 / (temp_c + 273.15) - 1 / 298.15))
    return round(3300 * r / (r + 10000))


def test_aux_frame():
    a = EspAux(25123, (C.c_int16 * 2)(253, -32768), 0x01 | 0x02 | 0x20, 65535, (u16 * 3)(12, 345, 3300))
    o = (u8 * 15)()
    check(L.esp_aux_pack(C.byref(a), o) == 15, "esp_aux len")
    check(bytes(o) == struct.pack("<HhhBH3H", 25123, 253, -32768, 0x23, 65535, 12, 345, 3300), "esp_aux byte layout")
    a2 = EspAux()
    check(L.esp_aux_unpack(o, 15, C.byref(a2)) == 15, "esp_aux unpack")
    check((a2.batt_mv, a2.temp_dc[0], a2.temp_dc[1], a2.flags, a2.tick_gap_max_us, list(a2.diff_max_mv))
          == (25123, 253, -32768, 0x23, 65535, [12, 345, 3300]), "esp_aux roundtrip")
    check(L.esp_aux_unpack(o, 9, C.byref(a2)) == 0 and L.esp_aux_unpack(o, 7, C.byref(a2)) == 0,
          "esp_aux wrong len rejected")
    got, err = parse(frame(0x83, list(o)))
    check(got == [(0x83, bytes(o))] and err == 0, "esp_aux frame parses")


def test_aux_ntc():
    dc = C.c_int16()
    for temp in (-15, 0, 25, 37.5, 60, 85, 110):
        mv = ntc_pin_mv(temp)
        ok = L.aux_ntc_dc(mv, mv, C.byref(dc))
        check(ok and abs(dc.value - temp * 10) <= 7, f"ntc {temp} C reads {dc.value / 10} C")
    check(not L.aux_ntc_dc(3100, 3100, C.byref(dc)) and not L.aux_ntc_dc(3300, 3300, C.byref(dc)),
          "ntc wire off (pin at the pull-up): fault")
    check(not L.aux_ntc_dc(100, 100, C.byref(dc)) and not L.aux_ntc_dc(0, 0, C.byref(dc)), "ntc short: fault")
    check(L.aux_ntc_dc(3050, 3050, C.byref(dc)) and dc.value == -200, "ntc clamps at -20 C")
    check(L.aux_ntc_dc(110, 110, C.byref(dc)) and dc.value == 1200, "ntc clamps at 120 C")
    last = 2000
    for mv in range(101, 3100):
        L.aux_ntc_dc(mv, mv, C.byref(dc))
        check(dc.value <= last, f"ntc monotonic at {mv} mV")
        last = dc.value


def test_aux_samples_checked_one_by_one():
    dc = C.c_int16()
    mv = u16()
    room = ntc_pin_mv(25)
    # The mean of 0 and 3100 mV looks like a normal reading; each sample alone does not.
    check(not L.aux_ntc_dc(0, 3100, C.byref(dc)) and not L.aux_ntc_dc(3100, 0, C.byref(dc)),
          "ntc: short and open samples do not average into a reading")
    check(not L.aux_ntc_dc(room, 3200, C.byref(dc)) and not L.aux_ntc_dc(3200, room, C.byref(dc)),
          "ntc: one sample open is a fault")
    check(not L.aux_ntc_dc(room, 50, C.byref(dc)) and not L.aux_ntc_dc(50, room, C.byref(dc)),
          "ntc: one sample shorted is a fault")
    check(not L.aux_ntc_dc(room, room + 101, C.byref(dc)) and not L.aux_ntc_dc(room + 101, room, C.byref(dc)),
          "ntc: samples more than 100 mV apart are a fault")
    check(L.aux_ntc_dc(room, room + 100, C.byref(dc)) and L.aux_ntc_dc(room + 100, room, C.byref(dc)),
          "ntc: samples 100 mV apart are a reading")

    check(L.aux_batt_pin_mv(2290, 2292, C.byref(mv)) and mv.value == 2291, "battery: mean of two close samples")
    check(not L.aux_batt_pin_mv(2290, 3100, C.byref(mv)) and not L.aux_batt_pin_mv(3200, 2290, C.byref(mv)),
          "battery: one sample above the range is a fault")
    check(not L.aux_batt_pin_mv(2290, 2000, C.byref(mv)) and not L.aux_batt_pin_mv(2000, 2290, C.byref(mv)),
          "battery: samples far apart are a fault")
    check(not L.aux_batt_pin_mv(0, 0, C.byref(mv)) and not L.aux_batt_pin_mv(100, 100, C.byref(mv)),
          "battery: wire off (pin at 0 V) is a fault")
    check(not L.aux_batt_pin_mv(0, 2290, C.byref(mv)), "battery: one sample at 0 V is a fault")
    check(L.aux_batt_pin_mv(101, 101, C.byref(mv)) and L.aux_batt_pin_mv(3099, 3099, C.byref(mv)),
          "battery: just inside the range is a reading")
    check(L.aux_pair_mv(60000, 60050, 0, 65535, C.byref(mv)) and mv.value == 60025, "pair: mean does not overflow")


def test_aux_led():
    def pattern(coil, state, host_ok):
        return [bool(L.aux_led(coil, state, host_ok, t)) for t in range(0, 2000, 50)]
    check(all(pattern(True, ST_ARMED, True)), "led on while armed")
    check(all(pattern(True, ST_ARMING, True)), "led on while arming (the coil is already on)")
    check(all(pattern(True, ST_ARMING, False)), "led follows the coil, whatever the link says")
    slow = pattern(False, ST_TRIPPED, True)
    check(slow[:10] == [True] * 10 and slow[10:20] == [False] * 10, "led slow blink when off and ready")
    fast = pattern(False, ST_FAULT, True)
    check(fast[:8] == [True, True, False, False] * 2, "led fast blink on a latched fault")
    check(pattern(False, ST_TRIPPED, False) == fast, "led fast blink without a host link")
    check(pattern(False, ST_FAULT, False) == fast, "led fast blink on a fault without a host link")
    check(pattern(False, ST_ARMED, True) == slow, "led not solid when the coil is off")


def test_estop_tx():
    x = Tx()
    L.estop_tx_init(C.byref(x), 0)
    acts = [L.estop_tx_tick(C.byref(x), t, True) for t in range(0, 60)]
    check(acts[10] == 0 and acts[55] == 1, "release debounced 50 ms then send")
    check(L.estop_tx_tick(C.byref(x), 61, False) == 0, "press stops sending at once")
    check(L.estop_tx_tick(C.byref(x), 62, True) == 0, "bounce back does not send")
    a = None
    for t in range(63, 700):
        a = L.estop_tx_tick(C.byref(x), t, False)
    check(a == 2, "held pressed: sleep")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests, {len(FAILS)} failures")
    sys.exit(1 if FAILS else 0)
