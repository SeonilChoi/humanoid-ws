# humanoid-ws

Workspace for controlling a bipedal humanoid robot. An LLM sends commands to the robot (for example walk, stand, express an emotion) through tool calls.

## Target platform

- The baseline is a bipedal humanoid robot, not tied to one robot. What differs per robot (joint count, motors, sensors, limits, policies) lives in per-robot config and per-robot docs.
- Common docs do not name robots or parts (exception: `docs/roadmap.md` on `main`).
- `main` holds the full roadmap and the common docs (`docs/roadmap.md`, `docs/design.md`, `docs/operations.md`). Each generation branch (`arti-h1`, `arti-h2`, `arti-h3`) holds one `docs/robot.md` with only what that generation must reach (boards and firmware in `docs/boards/`, `hardware/`, `firmware/`), and no common docs.

## Components

| Repository | Role |
|---|---|
| `humanoid-llm-gateway` | Gives the LLM the robot tools, checks the commands it receives and passes them on to the robot |
| `humanoid-behavior` | Onboard state machine. Decides when, how and whether a task may run, and turns it into joystick-format commands for the controller. Also holds the avoidance policy and the expression trajectory generator |
| `humanoid-controller` | Drives the motors, IMUs and joystick and runs the ONNX policies. Arbitrates commands (modes, joystick first) and switches policies |
| `humanoid-interfaces` | Shared message definitions (joystick-format commands, task events, status reports, message versions). Messages are changed only here |
| `humanoid-ui` | Operator web page. Shows the status and sends text commands to the LLM. The operator approves moving tools on the page. No direct driving and no safety functions |
| `humanoid-sim` | Trains policies in Isaac Lab and acts as the simulated robot. Needs an NVIDIA RTX GPU |
| `humanoid-perception` | Onboard perception layer. Estimates the position from the sensors and reports whether the position may be used |

## Architecture

Commands flow LLM → humanoid-llm-gateway → humanoid-behavior → humanoid-controller. LLM moves the robot only through the gateway's tools.

Commands to the robot use the same format as joystick input (continuous values, extensible discrete requests, source), so the controller reuses its joystick logic. humanoid-sim attaches in one of two ways: it replaces the controller and receives the commands the controller would receive, or it keeps the controller and replaces the real motors, receiving the motor commands. Switching between the simulator and the real robot is then only a change of address.

## Steps

1. Build humanoid-llm-gateway against a mock robot. The client is any LLM client that speaks MCP, and the tools are served over MCP. Use task IDs from step 1 on (the task contract in `docs/robot.md`). (current)
2. Test humanoid-llm-gateway with humanoid-sim. Test with each candidate LLM API.
3. Connect humanoid-llm-gateway to humanoid-controller. Commands are turned into joystick format and sent straight to the controller. Test with each candidate LLM API.
4. Add robot status and safety checks. humanoid-behavior sits between humanoid-llm-gateway and the controller. Test with each candidate LLM API.
5. Build our own voice client. The LLM API is a setting; test with each candidate LLM API.
6. Test on the real robot with each LLM API in use.

- Before starting or finishing a step, read the completion criteria in `docs/robot.md`. A step ends only when every criterion passes. The test environments (simulation, bench, real robot) are there too.

## Safety rules

- Do not run any program that moves the real robot or motors unless I ask.
- Do not change these files without asking: per-robot config (`motor.yaml`, `robot.urdf`, ...), ONNX files, the safety MCU firmware, motor internal settings (communication timeout, ...).
- The real joystick always overrides the LLM's commands.
- During an emergency stop no command may move the robot. Make no change that weakens this rule.

## Naming

- Folders and repositories use `-` (for example `humanoid-ws`, `humanoid-llm-gateway`).
- Code uses `_` (for example the Python package `humanoid_llm_gateway`, the C++ file `joy_command_node.cpp`).

## Git

- Commit and push only when I ask.
- The long-lived branches are `main` (roadmap, common docs, common code) and the generation branches `arti-h1`, `arti-h2`, `arti-h3` (what only that generation needs). Submodules use the same names. Never delete a generation branch.
- Do not work directly on these branches. Make a work branch for each task.
- Change common code on `main` and merge it into the generation branches. Docs of this repository (humanoid-ws) are not merged: edit the `main` docs and each generation branch's `docs/robot.md` separately. What only one generation needs goes only on that generation's branch.
- Unless asked otherwise, merge the work branch into the branch it came from (`main` or a generation branch), push, and delete the work branch.
- Write commit messages in short, clear English.
