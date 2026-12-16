# ARTI-H1

실물 시험과 논문 실험에 쓰는 로봇이다 ([decisions.md](../decisions.md) D18, 2026-12-11 결정). 시뮬레이션 시험(S1)의 기존 모델도 이 로봇이다 (D02).

공통 요구사항은 [hardware.md](../hardware.md)에 있다. 사야 할 부품은 [arti-h1-parts.md](arti-h1-parts.md)에 있다. 이 문서는 ARTI-H1에만 해당하는 것을 적는다. 값은 이 문서에 옮겨 적지 않고 설정 파일을 가리킨다.

## 역할

| 용도 | 내용 |
|---|---|
| S1 시뮬레이션 | 학습된 보행·서기 정책이 이미 있는 기존 모델 |
| R1~R6 실물 시험 | 실물 로봇 |
| 논문 | 실물 검증 플랫폼 (계획은 humanoid-journals 저장소) |

## 구성

| 항목 | 내용 | 설정 파일 (humanoid-controller) |
|---|---|---|
| 관절 | 다리 12관절 (한쪽에 고관절 3, 무릎 1, 발목 2) | `config/robot/ARTI-H1/robot.urdf` |
| 모터 | Unitree 모터(RS-485)와 CubeMars 모터(CAN) | `config/robot/ARTI-H1/motor.yaml` |
| IMU | Xsens MTi | `config/robot/ARTI-H1/sensor.yaml` |
| 조이스틱 | 게임패드 | `config/robot/ARTI-H1/joy.yaml`, `joy_f710.yaml` |
| 정책 | 보행(WALK)과 서기(STAND) ONNX 정책 | `config/robot/ARTI-H1/robot_olaf.yaml` (`model_file`, `olaf.stand_model_file`) |
| 명령 제한값 | 보행·서기 명령 범위 | `config/robot/ARTI-H1/robot_olaf.yaml` (`olaf.walk_command_range`, `olaf.stand_command_range`) |

- 시험 코드와 humanoid-llm-gateway는 제한값을 위 설정 파일에서 읽는다. 숫자를 직접 쓰지 않는다 ([criteria.md](../criteria.md) 일반 규칙).
- 정책 학습 환경은 humanoid-sim에 있다.

## 전원

| 항목 | 내용 |
|---|---|
| 배터리 | 삼성 50S(21700) 셀, 7S4P. 만충 약 29.4V, 방전 하한 약 17.5V, 약 20Ah |
| BMS | 통신 없는 BMS. 잔량, 온도, 장애를 읽을 수 없다 |
| 잔량 | 배터리 감시 장치(전류 적산)가 필요하다. BMS가 예고 없이 끊는 경우에 대비한다([system-architecture.md](../system-architecture.md) 2장 하드웨어 운영) |
| 안전 MCU 보드 | 공통 보드를 그대로 쓴다. 문턱 값만 7S로 설정 |

## 공통 설계와 다른 점

공통 아키텍처는 [system-architecture.md](../system-architecture.md)와 [safety-concept.md](../safety-concept.md)를 따른다. ARTI-H1에서 아직 갖추지 못한 것은 다음과 같다.

- [ ] **독립 안전 계층**: 안전 MCU, ToF, 무선 비상 정지, 접촉기. ARTI-H1에 그대로 붙일지, 대체 수단으로 시험할지 정해야 한다 (D19).
- [ ] **팔과 머리**: 없음. 표현(`express`)은 몸통 자세로만 할 수 있다.
- [ ] **LiDAR와 카메라**: 회피, 위치 추정, 자동 충전에 필요하다. 붙일지 정해야 한다.

## 실물 시험 전 최소 안전 장치

논문 실험을 포함한 모든 실물 시험 전에 확인한다. [test-stages.md](../test-stages.md)의 R 단계 공통 요구조건에 더한다.

- [ ] 하네스나 갠트리
- [ ] 물리 비상 정지 (누르면 모터 전원이 끊긴다)
- [ ] 조이스틱 우선 (조이스틱 입력이 Claude의 명령보다 우선한다)
- [ ] 게이트웨이 워치독 (humanoid-llm-gateway가 멈추면 0 명령)
