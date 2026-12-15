# humanoid-ws

이 작업 공간은 이족 휴머노이드 로봇을 제어한다. Claude는 도구 호출로 로봇에 명령(예: 이동, 서기, 감정 표현)을 보낸다. 도구는 LLM 게이트웨이(humanoid-llm-gateway)가 제공하고, 게이트웨이는 받은 명령을 검사해 로봇 쪽으로 넘긴다.

## 대상 플랫폼

- **기준은 이족 보행 휴머노이드 로봇이다.** 시스템은 특정 로봇에 묶이지 않는다.
- 로봇마다 다른 것(관절 수, 모터, 센서, 제한값, 정책)은 로봇별 설정 파일과 로봇별 문서에 둔다. 공통 문서에는 로봇 이름이나 부품 이름을 쓰지 않는다.
- 로봇별 문서는 그 로봇을 쓰기로 했을 때 `docs/robots/`에 만든다.

## humanoid-controller

하드웨어(예: 모터, IMU, 조이스틱)를 제어하고, 학습된 ONNX 정책을 실행한다. 명령 중재(모드, 조이스틱 우선)와 정책 전환도 여기서 한다.

## humanoid-llm-gateway (LLM 게이트웨이)

Claude에게 로봇 도구를 제공하고, 받은 명령을 검사한다. 1~4단계에는 Claude Code와 Claude Desktop이 쓸 수 있도록 MCP 서버로 도구를 제공한다. 5단계의 방식은 `docs/decisions.md` D20에서 정한다. 1~3단계에서는 명령을 조이스틱 형식으로 바꿔 컨트롤러에 바로 보낸다. 4단계부터는 행동 관리자에 작업을 보낸다.

## 행동 관리자 (4단계부터)

로봇 온보드에서 도는 상태 머신이다. Claude의 작업(예: `go_to`, `express`)을 받아 언제, 어떻게, 해도 되는지를 정하고, 조이스틱 형식 명령으로 바꿔 컨트롤러에 보낸다. 회피 정책과 표현 궤적 생성기도 여기에 있다. 어느 저장소에 둘지는 4단계를 시작할 때 정한다.

## humanoid-interfaces

구성 요소들이 함께 쓰는 메시지 정의다(조이스틱 형식 명령, 작업 이벤트, 상태 알림, 메시지 버전). humanoid-llm-gateway, humanoid-controller, humanoid-sim, 행동 관리자가 모두 이 정의를 가져다 쓴다. 메시지를 바꿀 때는 여기만 고친다.

## humanoid-sim

Isaac Lab에서 로봇 정책을 학습하고 시뮬레이션을 돌린다. 시뮬레이션 로봇 역할도 하므로, humanoid-llm-gateway를 안전하게 시험할 수 있다. NVIDIA RTX GPU가 있는 PC가 필요하다.

## 구조

- **클라이언트**: Claude. 1~4단계에는 Claude Code나 Claude Desktop을 MCP 클라이언트로 쓴다. 5단계부터는 Claude API로 만든 자체 클라이언트를 쓴다.
- **LLM 게이트웨이**: humanoid-llm-gateway. Claude와 로봇 사이의 관문이다. Claude에게 로봇 도구를 제공하고(1~4단계는 MCP 서버), 받은 명령을 검사해 로봇 쪽으로 넘긴다.
- **행동 관리자**: 4단계부터 humanoid-llm-gateway와 컨트롤러 사이에 들어간다.
- **시뮬레이터**: 2단계부터 humanoid-sim이 로봇 역할을 한다.
- **컨트롤러**: humanoid-controller가 명령을 받아 정책을 실행한다.

**핵심 설계**: 로봇에 가는 명령은 조이스틱 명령과 같은 형식이다. 그래서 humanoid-controller의 조이스틱 로직을 그대로 다시 쓸 수 있다. humanoid-sim도 같은 메시지를 쓰므로, 주소만 바꿔서 시뮬레이터와 실제 로봇을 오갈 수 있다.

자세한 구조는 `docs/system-architecture.md`에 있다. 문서를 읽는 순서는 `README.md`에 있다.

## 단계

1. 모의 로봇으로 humanoid-llm-gateway를 만든다. (현재)
2. humanoid-sim으로 humanoid-llm-gateway를 시험한다.
3. humanoid-llm-gateway를 humanoid-controller에 연결한다.
4. 로봇 상태와 안전 검사를 추가한다 (행동 관리자).
5. Claude API와 음성으로 자체 클라이언트를 만든다.
6. 실제 로봇에서 시험한다.

- 단계를 시작하거나 끝내기 전에 `docs/criteria.md`를 읽는다. 단계는 모든 기준을 통과해야만 끝난다.
- 각 단계를 어느 환경(시뮬레이션, 벤치, 실물)에서 시험하는지는 `docs/test-stages.md`에 있다.

## 안전 규칙

- 내가 요청하지 않으면 실제 로봇이나 모터를 움직이는 프로그램을 실행하지 않는다. 모터 벤치도 같다.
- 묻지 않고 다음 파일을 고치지 않는다: 로봇별 설정(`motor.yaml`, `robot.urdf` 등), ONNX 파일, 안전 MCU 펌웨어, 모터 내부 설정(통신 타임아웃 등).
- 실제 조이스틱은 항상 Claude의 명령보다 우선한다.
- 비상 정지 중에는 어떤 명령도 로봇을 움직이지 못한다. 이 규칙을 약하게 만드는 변경은 하지 않는다.

## 이름 규칙

- 폴더와 저장소 이름은 `-`를 쓴다 (예: `humanoid-ws`, `humanoid-llm-gateway`).
- 코드는 `_`를 쓴다 (예: Python 패키지 `humanoid_llm_gateway`, C++ 파일 `zmq_joy.cpp`).
- humanoid-controller에서는 기존 코드 스타일을 따른다.

## Git 규칙

- 내가 요청할 때만 커밋하고 push한다.
- main 브랜치에서 작업하지 않는다. 작업마다 새 브랜치를 만든다.
- 별도의 요청이 없으면 main에 push한다. 작업 브랜치를 main에 합쳐 push하고, 작업 브랜치는 지운다.
- 커밋 메시지는 영어로 짧고 명확하게 쓴다.
