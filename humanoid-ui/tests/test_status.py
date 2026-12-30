"""Status view: link state from message age, enum mapping, and the two-commanders warning."""

import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from humanoid_interfaces import ros2

from humanoid_ui.status import CommanderTracker, StatusView, robot_dict

STATIC = Path(__file__).resolve().parents[1] / "src" / "humanoid_ui" / "static"


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def status(**kw):
    base = dict(major=1, minor=0, stamp=0.0, seq=1, mode=0, policy=2, stop_level=0, switching=False, fallen=False,
                pose_settled=True, watchdog_tripped=False, last_command_seq=0, cmd_vx=0.0, cmd_vy=0.0, cmd_wz=0.0,
                meas_vx=0.0, meas_vy=0.0, meas_wz=0.0, battery_soc=-1.0)
    base.update(kw)
    return ros2.RobotStatus(**base)


def test_one_gateway_is_one_commander():
    c = CommanderTracker(window=1.0)
    for n in range(20):
        c.heartbeat(n, 0.1 * n)
    assert c.count(2.0) == 1


def test_two_interleaved_gateways_are_two_commanders():
    c = CommanderTracker(window=1.0)
    for n in range(10):
        c.heartbeat(n, 0.1 * n)
        c.heartbeat(500 + n, 0.1 * n + 0.05)
    assert c.count(1.0) == 2


def test_restarted_gateway_counts_once_after_the_window():
    c = CommanderTracker(window=1.0)
    for n in range(10):
        c.heartbeat(100 + n, 0.1 * n)
    for n in range(10):  # restart: counter back to 0
        c.heartbeat(n, 2.0 + 0.1 * n)
    assert c.count(3.0) == 1


def test_link_state_follows_status_age():
    clk = Clock()
    v = StatusView("zenoh", "tcp/127.0.0.1:7447", stale_after=0.5, commander_window=1.0, clock=clk)
    assert v.snapshot()["link"] == "never"
    v.on_status(status())
    clk.t += 0.3
    assert v.snapshot()["link"] == "ok"
    clk.t += 0.5
    snap = v.snapshot()
    assert snap["link"] == "lost" and abs(snap["age"] - 0.8) < 1e-9
    assert snap["robot"]["policy"] == "stand"  # the last state is kept, but marked by its age


def test_mock_robot_has_no_status_link():
    assert StatusView("mock", None, 0.5, 1.0).snapshot()["link"] == "none"


def test_robot_dict_maps_enums_and_unknown_battery():
    d = robot_dict(status(mode=1, policy=1, stop_level=2, battery_soc=-1.0))
    assert (d["mode"], d["policy"], d["stop_level"], d["battery_soc"]) == ("joystick", "walk", "emergency", None)
    assert robot_dict(status(policy=0, battery_soc=0.42))["policy"] == "none"
    assert robot_dict(status(mode=9))["mode"] == "unknown(9)"


def _status_ns(**kw):
    st = status()
    data = {name: getattr(st, name) for name in st.__dataclass_fields__}
    data.update(kw)
    return SimpleNamespace(**data)


def test_robot_dict_aux_fields_missing_are_none():
    d = robot_dict(status())
    assert d["battery_voltage"] is None
    assert d["battery_temp_1"] is None
    assert d["battery_temp_2"] is None
    assert d["indicator"] is None
    assert d["battery_soc"] is None  # existing unknown battery mapping is unchanged


def test_robot_dict_aux_fields_keep_received_values():
    d = robot_dict(_status_ns(battery_voltage=48.2, battery_temp_1=31.0, battery_temp_2=29.5, indicator="stand"))
    assert d["battery_voltage"] == 48.2
    assert d["battery_temp_1"] == 31.0
    assert d["battery_temp_2"] == 29.5
    assert d["indicator"] == "stand"
    d0 = robot_dict(_status_ns(battery_voltage=0.0, battery_temp_1=0.0, battery_temp_2=0.0, indicator="off"))
    assert (d0["battery_voltage"], d0["battery_temp_1"], d0["battery_temp_2"], d0["indicator"]) == (0.0, 0.0, 0.0, "off")


def test_robot_dict_aux_empty_indicator_is_none():
    assert robot_dict(_status_ns(indicator=""))["indicator"] is None


def test_snapshot_carries_missing_aux_fields():
    clk = Clock()
    v = StatusView("zenoh", "tcp/127.0.0.1:7447", stale_after=0.5, commander_window=1.0, clock=clk)
    v.on_status(status())
    robot = v.snapshot()["robot"]
    assert robot["battery_voltage"] is None
    assert robot["battery_temp_1"] is None
    assert robot["battery_temp_2"] is None
    assert robot["indicator"] is None


def test_status_panel_has_aux_fields_and_missing_label():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    for field_id in ("s-battery-voltage", "s-battery-temp-1", "s-battery-temp-2", "s-indicator"):
        assert f'id="{field_id}">no value</dd>' in html
        assert field_id in js
    assert "no value" in js
    assert "s-battery" in html  # existing battery cell stays


@pytest.mark.skipif(shutil.which("node") is None, reason="node is needed to run the screen helper")
def test_aux_text_shows_value_or_missing_label():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    start = js.index('const NO_VALUE = "no value";')
    end = js.index("function onStatus")
    helper = js[start:end]
    script = helper + """
const cases = [null, undefined, "", 0, 48.2, "stand"];
console.log(JSON.stringify(cases.map((v) => auxText(v))));
"""
    out = subprocess.check_output(["node", "-e", script], text=True, encoding="utf-8")
    assert json.loads(out) == ["no value", "no value", "no value", "0", "48.2", "stand"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is needed to run the screen script")
def test_missing_label_is_visible_before_first_status_only():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    lost_aux = html[html.index('id="lost-aux"'):]
    lost_aux = lost_aux[:lost_aux.index("</dl>")]
    assert html.index('id="lost"') < html.index('id="lost-aux"') < html.index('id="s-link"')
    for label in ("Battery voltage", "Battery temp 1", "Battery temp 2", "Indicator"):
        assert f"<dt>{label}</dt><dd>no value</dd>" in lost_aux

    js = (STATIC / "app.js").read_text(encoding="utf-8")
    robot = robot_dict(_status_ns(battery_voltage=48.2))
    fake_dom = """
const els = {};
const el = () => ({ hidden: true, textContent: "", children: [], addEventListener() {},
  replaceChildren(...c) { this.children = c; this.textContent = c.join(""); } });
const document = { getElementById: (id) => (els[id] ||= el()), createElement: el, createTextNode: (t) => t };
const location = { protocol: "http:", host: "127.0.0.1" };
class WebSocket {}
const setInterval = () => 0;
"""
    script = fake_dom + js + f"\nconst robot = {json.dumps(robot)};\n" + """
const snap = (age, r) => ({ type: "status", server_t: 1000, link: r ? "ok" : "never", age, robot: r,
  commanders: 0, last_switch: null, gateway: null });
const step = (m) => {
  lastMsg = performance.now(); handle(m); checkStale();
  return { lost: !$("lost").hidden, lostAux: !$("lost").hidden && !$("lost-aux").hidden,
    voltage: $("s-battery-voltage").textContent, temp: $("s-battery-temp-1").textContent };
};
console.log(JSON.stringify([step(snap(null, null)), step(snap(0, robot)), step(snap(5, robot)), step(snap(null, null))]));
"""
    out = subprocess.check_output(["node", "-e", script], text=True, encoding="utf-8")
    before, live, stale, restarted = json.loads(out)
    assert before["lost"] and before["lostAux"]
    assert live == {"lost": False, "lostAux": False, "voltage": "48.2", "temp": "no value"}
    assert stale["lost"] and not stale["lostAux"]  # stale data: only "Link lost" and the last update time
    assert restarted["lost"] and not restarted["lostAux"]
