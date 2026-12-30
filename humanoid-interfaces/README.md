# humanoid-interfaces

Shared message definitions for the humanoid stack. The LLM gateway (`humanoid-llm-gateway`), the controller (`humanoid-controller`), the simulator (`humanoid-sim`) and the behavior manager (`humanoid-behavior`) all use these definitions.

- Joystick-format commands (walk velocity, stand posture, policy request, source, validity)
- Task events (start, end with result), status notifications, scene summary
- Message version check on connect (`version.py`)
- The single emotion list (`emotions.py`)

Stages 1–2 use the Python (pydantic) definitions in `src/humanoid_interfaces`. ROS 2 message definitions are added in stage 3 and tested to match.

The list of interfaces and what they mean is in `humanoid-ws/docs/interfaces.md`.

```
uv venv && uv pip install -e .[test] && uv run pytest
```

## ROS 2 messages (stage 2 on)

`ros2/humanoid_interfaces/msg/` holds the ROS 2 package (JoyCommand, Heartbeat, RobotStatus, PolicySwitched, Speech).
`src/humanoid_interfaces/ros2.py` mirrors them as CDR structs (pycdr2), so the gateway can send the same bytes
over Zenoh without a ROS 2 install; on the robot the Zenoh-ROS 2 bridge maps `humanoid/<topic>` to
`/humanoid/<topic>`. `tests/test_ros2.py` checks that the structs match the .msg files.

## ARTI-H1 only (branch `arti-h1`)

- `safety_frame/`: the serial frame codec between the controller and the ARTI-H1 ESP32 safety board (pure C, no
  libc, no ROS). It is the only copy. The firmware (`humanoid-ws` `arti-h1`, `firmware/safety-esp32`) takes it with
  PlatformIO `lib_deps = symlink://../../humanoid-interfaces/safety_frame`; the controller links
  `humanoid_interfaces::safety_frame` (installed by the ROS 2 package) and includes `"safety_frame/frame.h"`.
  Bump `PROTO_MAJOR` on any incompatible change.
- `SafetyStatus.msg`: the safety board as the controller's `safety_link` node sees it (`safety_link/status`). Robot
  internal, so it has no CDR mirror in `ros2.py`.
