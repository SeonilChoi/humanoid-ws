# humanoid-ws

이 작업 공간은 이족 휴머노이드 로봇을 제어한다. Claude는 MCP를 통해 로봇에 고수준 명령(예: 이동, 서기, 감정 표현)을 보낸다.

## 대상 플랫폼

- **대상은 새 로봇이다** (이름 미정, DAMIAO 모터 14개). 실물 시험은 새 로봇에서만 한다.
- **ARTI-H1은 시뮬레이션의 대리 모델이다.** 새 로봇 모델이 나오기 전까지 ARTI-H1 모델과 정책으로 시뮬레이션 시험을 한다.
- 지금의 humanoid-controller는 ARTI-H1용이다(Unitree·CubeMars 모터, ARTI-H1 정책). 새 로봇에는 DAMIAO 모터 드라이버와 새로 학습한 정책이 필요하다.

## humanoid-controller

하드웨어(예: 모터, IMU, 조이스틱)를 제어하고, 학습된 ONNX 정책을 실행한다. 명령 중재(모드, 조이스틱 우선)와 정책 전환도 여기서 한다.

## humanoid-mcp

Claude에게 로봇 도구를 제공한다. 1~3단계에서는 명령을 조이스틱 형식으로 바꿔 컨트롤러에 바로 보낸다. 4단계부터는 행동 관리자에 작업을 보낸다.

## 행동 관리자 (4단계부터)

로봇 온보드에서 도는 상태 머신이다. Claude의 작업(예: `go_to`, `express`)을 받아 언제, 어떻게, 해도 되는지를 정하고, 조이스틱 형식 명령으로 바꿔 컨트롤러에 보낸다. 회피 정책과 표현 궤적 생성기도 여기에 있다. 어느 저장소에 둘지는 4단계를 시작할 때 정한다.

## humanoid-sim

Isaac Lab에서 로봇 정책을 학습하고 시뮬레이션을 돌린다. 시뮬레이션 로봇 역할도 하므로, humanoid-mcp를 안전하게 시험할 수 있다. NVIDIA RTX GPU가 있는 PC가 필요하다.

## 구조

- **MCP 클라이언트**: Claude. 지금은 Claude Code나 Claude Desktop을 쓴다. 5단계부터는 Claude API로 만든 자체 클라이언트를 쓴다.
- **MCP 서버**: humanoid-mcp.
- **행동 관리자**: 4단계부터 humanoid-mcp와 컨트롤러 사이에 들어간다.
- **시뮬레이터**: 2단계부터 humanoid-sim이 로봇 역할을 한다.
- **컨트롤러**: humanoid-controller가 명령을 받아 정책을 실행한다.

**핵심 설계**: 로봇에 가는 명령은 조이스틱 명령과 같은 형식이다. 그래서 humanoid-controller의 조이스틱 로직을 그대로 다시 쓸 수 있다. humanoid-sim도 같은 메시지를 쓰므로, 주소만 바꿔서 시뮬레이터와 실제 로봇을 오갈 수 있다.

자세한 구조는 `docs/system-architecture.md`에 있다. 문서를 읽는 순서는 `README.md`에 있다.

## 단계

1. 모의 로봇으로 humanoid-mcp를 만든다. (현재)
2. humanoid-sim으로 humanoid-mcp를 시험한다.
3. humanoid-mcp를 humanoid-controller에 연결한다.
4. 로봇 상태와 안전 검사를 추가한다 (행동 관리자).
5. Claude API와 음성으로 자체 클라이언트를 만든다.
6. 실제 로봇에서 시험한다.

- 단계를 시작하거나 끝내기 전에 `docs/criteria.md`를 읽는다. 단계는 모든 기준을 통과해야만 끝난다.
- 각 단계를 어느 환경(시뮬레이션, 벤치, 실물)에서 시험하는지는 `docs/test-stages.md`에 있다.

## 안전 규칙

- 내가 요청하지 않으면 실제 로봇이나 모터를 움직이는 프로그램을 실행하지 않는다. 모터 벤치도 같다.
- 묻지 않고 다음 파일을 고치지 않는다: 로봇별 설정(`motor.yaml`, `robot.urdf` 등), ONNX 파일, 안전 MCU 펌웨어, 모터 내부 설정(통신 타임아웃 등).
- 실제 조이스틱은 항상 MCP 명령보다 우선한다.
- 비상 정지 중에는 어떤 명령도 로봇을 움직이지 못한다. 이 규칙을 약하게 만드는 변경은 하지 않는다.

## 이름 규칙

- 폴더와 저장소 이름은 `-`를 쓴다 (예: `humanoid-ws`, `humanoid-mcp`).
- 코드는 `_`를 쓴다 (예: Python 패키지 `humanoid_mcp`, C++ 파일 `zmq_joy.cpp`).
- humanoid-controller에서는 기존 코드 스타일을 따른다.

## Git 규칙

- 내가 요청할 때만 커밋하고 push한다.
- main 브랜치에서 작업하지 않는다. 작업마다 새 브랜치를 만든다.
- 커밋 메시지는 영어로 짧고 명확하게 쓴다.
