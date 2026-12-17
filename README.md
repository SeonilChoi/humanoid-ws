# humanoid-ws

이족 휴머노이드 로봇을 제어하는 작업 공간이다. Claude는 도구 호출로 로봇에 명령(예: 이동, 서기, 감정 표현)을 보낸다.

| 저장소 | 역할 |
|---|---|
| `humanoid-llm-gateway` | LLM 게이트웨이. Claude에게 로봇 도구를 제공하고, 받은 명령을 검사해 로봇 쪽으로 넘김 |
| `humanoid-behavior` | 행동 관리자. 로봇 온보드의 상태 머신으로, 작업을 받아 조이스틱 형식 명령으로 바꿈 |
| `humanoid-controller` | 모터, IMU, 조이스틱을 제어하고 학습된 정책(ONNX)을 실행 |
| `humanoid-sim` | Isaac Lab에서 정책을 학습하고, 시뮬레이션 로봇 역할을 함 |
| `humanoid-interfaces` | 구성 요소들이 함께 쓰는 메시지 정의 (조이스틱 형식 명령, 이벤트, 상태, 버전) |
| `humanoid-ui` | 운영자 웹 화면. 로봇 상태를 보여 주고, 텍스트 명령을 Claude와 게이트웨이를 거쳐 보냄 |
| `humanoid-journals` | 논문 원고와 계획 (비공개, IEEE LaTeX 양식) |
| `humanoid-people` | 얼굴 인식 등록 인물 목록과 동의 기록 (비공개) |

## 문서 읽는 순서

모든 문서는 `docs/`에 있다. **기준 문서는 [roadmap.md](docs/roadmap.md)다.** `main`에는 로드맵과 로봇에 묶이지 않는 공통 문서만 있고, 세대마다 그 세대에만 필요한 것(로봇 문서, 구매 목록, 보드, 펌웨어)은 브랜치 `arti-h1`, `arti-h2`, `arti-h3`에 있다.

### 1. 처음 보는 사람 (전체 그림)

| 순서 | 문서 | 내용 |
|---|---|---|
| 1 | [roadmap.md](docs/roadmap.md) | 요소별 커리큘럼과 로봇 세대(ARTI-H1 → H2 → H3). 세대마다 요소별로 어디까지 가는지 |
| 2 | [claude.md](docs/claude.md) | 프로젝트 구성, 대상 플랫폼, 단계(1~6), 안전·이름·Git 규칙 |
| 3 | [system-architecture.md](docs/system-architecture.md) | 전체 구조. 문서 첫머리의 목차에 무엇부터 읽을지 적어 두었다 |
| 4 | [test-stages.md](docs/test-stages.md) | 어느 환경에서 어떤 순서로 시험하는지 |
| 5 | [criteria.md](docs/criteria.md) | 단계별 완료 기준 |

### 2. 역할별로 더 볼 문서

| 작업 | 읽을 문서 |
|---|---|
| humanoid-llm-gateway, Claude 도구 | [system-architecture.md](docs/system-architecture.md) 4~5장, [interfaces.md](docs/interfaces.md) I1·I2 |
| 행동 관리자, 상태 머신 (`humanoid-behavior`) | [system-architecture.md](docs/system-architecture.md) 6~10장, [interfaces.md](docs/interfaces.md) I2·I3·I5 |
| 정책 학습 (humanoid-sim) | [system-architecture.md](docs/system-architecture.md) 2장 정책 전환·관절 명령 다듬기, 3장 |
| 컨트롤러 (humanoid-controller) | [system-architecture.md](docs/system-architecture.md) 2장 배치 구조·정지 방법·정책 전환, [interfaces.md](docs/interfaces.md) I3·I4·I7 |
| 안전 계층, 안전 MCU 보드 | [safety-concept.md](docs/safety-concept.md), [system-architecture.md](docs/system-architecture.md) 2장 독립 안전 계층. 안전 MCU 보드는 `arti-h2` 브랜치의 `docs/boards/` |
| 하드웨어 (센서, 모터, 안전 장치) | [hardware.md](docs/hardware.md) (공통 요구사항). 로봇별 문서와 구매 목록은 세대 브랜치의 `docs/robots/` |
| 직접 만드는 보드 | `arti-h2` 브랜치의 `docs/boards/`, `hardware/`, `firmware/` |
| 실물 시험, 전시 운영 | [operations.md](docs/operations.md), [test-stages.md](docs/test-stages.md) R 단계 |
| 얼굴 인식, 등록 인물 | [system-architecture.md](docs/system-architecture.md) 2장 얼굴 인식, `humanoid-people` 저장소 (비공개) |
| 논문 | `humanoid-journals` 저장소 (비공개), `arti-h1` 브랜치의 `docs/robots/arti-h1.md` (실물 플랫폼) |

### 3. 결정 기록

| 문서 | 내용 |
|---|---|
| [decisions.md](docs/decisions.md) | 설계 결정 기록과 미정 항목. 다른 문서가 결정 번호(D01 등)로 근거를 가리킨다 |

## 문서 관계

```mermaid
flowchart TD
    CL[claude.md<br/>프로젝트 규칙과 단계] --> ARCH[system-architecture.md<br/>아키텍처]
    CL --> CR[criteria.md<br/>단계별 기준]
    CL --> TS[test-stages.md<br/>시험 단계]
    ARCH --> SC[safety-concept.md<br/>위험 분석]
    ARCH --> IF[interfaces.md<br/>인터페이스]
    ARCH --> HW[hardware.md<br/>하드웨어 요구사항]
    ARCH --> OP[operations.md<br/>운영 절차]
    TS --> CR
    DEC[decisions.md<br/>결정 기록] -.-> ARCH
    RM[roadmap.md<br/>요소별 로드맵과 세대] --> CL
    RM --> RB[세대 브랜치<br/>arti-h1, arti-h2, arti-h3]
    HW --> RB
    RM --> TS
    TS --> JN[humanoid-journals<br/>논문 원고와 계획, 비공개]
    RB --> JN
    OP --> PP[humanoid-people<br/>등록 인물, 비공개]
```

## 문서 작성 규칙

- 아키텍처 문서는 목표와 원칙을 적는다. 값은 실험으로 정하고 설정 파일이나 `criteria.md`에 둔다.
- 공통 문서에는 로봇 이름, 모터·센서 모델 이름을 쓰지 않는다. 그런 내용은 그 세대 브랜치의 `docs/robots/`에 적는다. 로드맵(`roadmap.md`)만 예외로 세대와 로봇 이름을 쓴다.
- 공통 문서에는 등록 인물의 이름을 쓰지 않는다. 등록 인물은 비공개 저장소 `humanoid-people`에 둔다.
- 정하지 않은 것은 `decisions.md`에 올리고, 결정하면 관련 문서를 함께 고친다.
- 문서는 검토가 끝날 때까지 한국어로 쓴다.
