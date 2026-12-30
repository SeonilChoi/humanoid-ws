# humanoid-perception

휴머노이드 로봇의 **인식 계층**이다. 로봇 온보드에서 돌며, 센서로 로봇이 어디 있는지와 주변에 무엇이 있는지를 만들어 행동 관리자에 넘긴다.

> 🚧 지금 있는 것은 위치 추정의 "위치 모름" 판단과 센서 확인 도구다. 장애물 지도, 사람·물체 인식은 아직 없다.

## 맡는 일

- 위치 추정: 지도 만들기(운영 전 한 번), 지도 위 위치 찾기(운영 중)
- 위치를 써도 되는지 판단 ("위치 모름")
- 국소 장애물 지도, 사람·물체 인식, 소리 방향 (예정)
- 센서 기록과 센서 상태 확인

## 맡지 않는 일

- 로봇을 움직이거나 멈추는 일: 인식 계층은 알리기만 한다. 정지는 humanoid-controller와 안전 MCU가 한다
- 작업을 언제, 어떻게 할지 정하는 일: humanoid-behavior
- 몸통 IMU로 균형 잡기, 정책 실행: humanoid-controller
- 안전 기능: 가까운 거리 정지는 안전 MCU에 직접 연결한 센서가 맡는다

## 원칙

- 다른 구성 요소와는 `humanoid-interfaces`의 메시지(I5)로만 주고받는다. I5 메시지는 아직 없어서, 지금은 로봇 안에서만 쓰는 임시 토픽 둘(`perception/pose_known`, `perception/pose_state`)을 낸다.
- 로봇에 묶이지 않는다. 로봇마다 다른 값(센서 주소, 장착 위치, 토픽 이름, 임계값)은 `config/<로봇>/`에 둔다. 임계값에는 코드 기본값이 없다.
- 센서 드라이버와 위치 추정 프로그램 같은 외부 코드는 이 저장소에 넣지 않는다. 판을 고정해 따로 받아 빌드하고, 별도 프로세스로 돌린다.
- 정보가 없으면 "위치 모름"이다. 판단 노드가 멈춰 결과가 오지 않는 것도 위치 모름으로 본다.
- 센서와 이 저장소의 프로그램은 로봇 움직임을 바꾸지 않는다.

## 브랜치

| 브랜치 | 내용 |
|---|---|
| `main` | 공통 코드, 시험, 예시 설정(`config/example/`) |
| `arti-h1`, `arti-h2`, `arti-h3` | 그 세대의 `config/<로봇>/`, 실행 파일, 받을 외부 프로그램 목록, 시험 절차 |

공통 코드는 `main`에서 고치고 세대 브랜치로 합친다.

## 구성

| 경로 | 내용 |
|---|---|
| `humanoid_perception/localization/judge.py` | "위치 모름" 판단 규칙 (ROS 없이 시험) |
| `humanoid_perception/localization/judge_node.py` | 판단 노드 `pose_judge` |
| `humanoid_perception/timing.py`, `tools/stream_intervals.py` | 센서 토픽의 시간 간격 통계 |
| `humanoid_perception/markers.py`, `tools/marker_sheet.py` | 표시점과 추정 위치 비교 |
| `humanoid_perception/tools/record.py` | 센서 기록 (`ros2 bag record`를 설정대로 실행) |
| `config/example/` | 설정 예시. 로봇 폴더로 복사해 값을 정한다 |
| `docs/markers_template.csv` | 표시점 기록 양식 |
| `launch/pose_judge.launch.py` | 판단 노드 실행 |

## 위치 모름 판단 (`pose_judge`)

위치 찾기 프로그램이 낸 위치를 써도 되는지 정한다. 아래 중 하나라도 해당하면 "위치 모름"이다.

| 이유 | 뜻 |
|---|---|
| `starting` | 아직 정상 입력을 본 적이 없다 |
| `no_cloud` | 점 구름이 정한 시간 동안 오지 않는다 (선 빠짐, 드라이버 멈춤) |
| `few_points` | 점이 너무 적다 (센서 가림) |
| `no_pose` | 위치가 정한 시간 동안 오지 않는다 |
| `bad_value` | 위치나 불확실성 값이 숫자가 아니다 |
| `alignment` | 위치 찾기 프로그램이 정합 실패나 이상을 알렸다 |
| `covariance` | 위치 찾기 프로그램이 낸 불확실성이 한계보다 넓다 |
| `jump` | 위치가 로봇이 낼 수 없는 속도로 움직였다 |
| `recovering` | 입력은 정상이지만 정한 시간이 아직 안 지났다 |

- 불확실성만 보지 않는다. 틀린 위치에 좁은 불확실성이 나올 수 있어서, 정합 결과와 입력 끊김을 함께 본다.
- 결과는 정한 주기로 계속 낸다. 받는 쪽은 결과가 끊기면 위치 모름으로 본다.
- 이 노드는 듣고 알리기만 한다. "위치 모름"을 보호 정지로 잇는 것은 받는 쪽의 일이다.

## 설치와 시험

ROS 2 작업 공간에서 빌드한다.

```
cd ~/ros2_ws/src && ln -s ~/humanoid-perception .
cd ~/ros2_ws && colcon build --packages-select humanoid_perception
source install/setup.bash
```

판단 규칙과 통계는 ROS 없이 시험한다.

```
python3 -m pytest tests
```

## 도구

```
ros2 launch humanoid_perception pose_judge.launch.py robot:=<로봇>
ros2 run humanoid_perception stream_intervals --topic <토픽> --type imu --seconds 30 --limits config/<로봇>/limits.yaml
ros2 run humanoid_perception marker_sheet capture markers.csv --pose-topic <위치 토픽>
ros2 run humanoid_perception marker_sheet check markers.csv --limits config/<로봇>/limits.yaml
ros2 run humanoid_perception record --config config/<로봇>/record.yaml --out <폴더>
```

| 도구 | 하는 일 | 마지막 줄 |
|---|---|---|
| `stream_intervals` | 토픽의 도착 간격, 찍힌 시각 간격, 장치 시계 속도를 잰다 | `USABLE` / `NOT USABLE` |
| `marker_sheet capture` | 표시점마다 Enter를 누르면 추정 위치를 평균해 양식에 적는다 | — |
| `marker_sheet check` | 표시점마다 차이를 내고 한계와 비교한다 | `PASS` / `FAIL` |
| `record` | 설정의 토픽을 기록한다. Ctrl+C로 끝낸다 | — |

- 영상과 녹음은 시험용 기록이다. 사람이 없는 제한 구역에서만 기록하고, 시험 뒤 필요한 것만 남기고 지운다.
- 지도, 기록 파일, 시험 기록은 저장소에 넣지 않는다(`.gitignore`).

## ARTI-H1 (이 브랜치)

| 경로 | 내용 |
|---|---|
| `config/arti_h1/` | LiDAR 주소, 장착 위치, 토픽, 임계값, 외부 프로그램 설정 |
| `launch/arti_h1_sensors.launch.py` | LiDAR와 깊이 카메라 드라이버 |
| `launch/arti_h1_mapping.launch.py` | 지도 만들기 |
| `launch/arti_h1_localization.launch.py` | 지도 위 위치 찾기와 `pose_judge` |
| `docs/external.md` | 받을 외부 프로그램, 고정한 판, 빌드할 때 알 것 |
| `docs/arti_h1_pretests.md` | 로봇 없이 하는 센서 예비 시험 절차 |

- 아직 Jetson에서 빌드하거나 돌려 보지 않았다. 설정값은 첫 값이다.
- 장착 위치(`mount.yaml`)는 모두 0이다. 센서를 새 몸체에 단 뒤 정한다.

## 연결

설계는 [humanoid-ws](https://github.com/SeonilChoi/humanoid-ws)의 `docs/design.md`(5장 I5, 7.2)와 `docs/roadmap.md`(D05, D47)에 있다.
