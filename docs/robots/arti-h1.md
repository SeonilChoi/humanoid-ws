# ARTI-H1

실물 시험과 논문 실험에 쓰는 로봇이다 ([decisions.md](../decisions.md) D18, 2026-12-11 결정). 시뮬레이션 시험(S1)의 기존 모델도 이 로봇이다 (D02).

공통 요구사항은 [hardware.md](../hardware.md)에 있다. 사야 할 부품은 [arti-h1-parts.md](arti-h1-parts.md)에, 직접 만드는 보드는 [boards/](../boards/)에 있다. 이 문서는 ARTI-H1에만 해당하는 구성, 위치, 연결을 적는다. 값은 옮겨 적지 않고 설정 파일을 가리킨다.

출처 표시:
- **[CAD]** SolidWorks 모델 `D:\ARTI-H1\ARTI-H1.SLDASM`
- **[설정]** humanoid-controller 설정: `config/robot/ARTI-H1/motor.yaml`, `sensor.yaml`, `sensor_exp.yaml`, `requirements/udev-rules.sh`
- **[이전 정보]** 사용자가 전에 준 센서 표
- **[추정]** 위 자료로 추정한 것
- **[미확인]** 확인이 필요한 것

## 1. 역할

| 용도 | 내용 |
|---|---|
| S1 시뮬레이션 | 학습된 보행·서기 정책이 이미 있는 기존 모델 |
| R1~R6 실물 시험 | 실물 로봇 |
| 논문 | 실물 검증 플랫폼 (계획은 humanoid-journals 저장소) |

## 2. 구성

| 항목 | 내용 | 설정 파일 (humanoid-controller) |
|---|---|---|
| 관절 | 다리 12관절. 다리마다 hip_yaw, hip_roll, hip_pitch, knee, ankle_pitch, ankle_roll | `config/robot/ARTI-H1/robot.urdf` |
| 모터 | Unitree 모터(RS-485)와 CubeMars 모터(CAN) (4장) | `config/robot/ARTI-H1/motor.yaml` |
| 몸통 IMU | Xsens MTi-3, 골반. 정책 입력 | `config/robot/ARTI-H1/sensor.yaml` |
| 다리 IMU | iAHRS ×8. 정책 입력 아님. 지금 설정은 2개만 씀 | `config/robot/ARTI-H1/sensor_exp.yaml` |
| LiDAR | Unitree L2 ×1, 골반 맨 위 | 미정 |
| 깊이 카메라 | Orbbec Gemini 335Lg ×1, 골반 앞쪽 위, 정면을 봄 | 미정 |
| 마이크, 스피커 | ReSpeaker XVF3800 + 스피커 4Ω 5W, 골반 뒤쪽 | 미정 |
| 온보드 컴퓨터 | Jetson Orin Nano, 골반 | — |
| 조이스틱 | 게임패드 | `config/robot/ARTI-H1/joy.yaml`, `joy_f710.yaml` |
| 정책 | 보행(WALK)과 서기(STAND) ONNX 정책 | `config/robot/ARTI-H1/robot_olaf.yaml` (`model_file`, `olaf.stand_model_file`) |
| 명령 제한값 | 보행·서기 명령 범위 | `config/robot/ARTI-H1/robot_olaf.yaml` (`olaf.walk_command_range`, `olaf.stand_command_range`) |

- 시험 코드와 humanoid-llm-gateway는 제한값을 위 설정 파일에서 읽는다. 숫자를 직접 쓰지 않는다 ([criteria.md](../criteria.md) 일반 규칙).
- 정책 학습 환경은 humanoid-sim에 있다. 관절 정의는 `D:\ARTI-H1\arti_h1.urdf`에도 있다.

## 3. 좌표와 방향 [CAD]

- 어셈블리 좌표계는 +Y가 위다. 골반 중심은 x≈47, z≈1143 mm이고, 다리는 x≈-23(asm-1)과 x≈117(asm-2)에 좌우 대칭으로 있다.
- **정면은 +Z다(사용자 확인).** 정면은 Xsens MTi가 달린 쪽이고 카메라가 보는 방향이다. 카메라 영상이 곧 로봇이 정면을 볼 때의 화면이다. 골반 중심 z≈1143, MTi z≈1209, 카메라 z≈1257.
- +Y가 위이고 +Z가 정면이므로 **+X가 왼쪽**이다. 그래서 **asm-2(x≈117)가 왼쪽 다리, asm-1(x≈-23)이 오른쪽 다리**다.
- 두 다리는 같은 어셈블리를 수직축으로 180° 돌려 배치했다. 그래서 엉덩이와 발의 iAHRS가 한쪽 다리에서는 앞에, 다른 쪽 다리에서는 뒤에 있다.

| 다리 | 부품 [CAD] |
|---|---|
| 왼쪽 (asm-2) | 엉덩이 GO-M8010 ×2, 엉덩이 iAHRS(뒤쪽, z≈1033), 무릎 GO-M8010, 정강이 iAHRS, 발목 AK45 ×2 + iAHRS, 발 iAHRS(뒤쪽, z≈1102) |
| 오른쪽 (asm-1) | 엉덩이 GO-M8010 ×2, 엉덩이 iAHRS(앞쪽, z≈1253), 무릎 GO-M8010, 정강이 iAHRS, 발목 AK45 ×2 + iAHRS, 발 iAHRS(앞쪽, z≈1184) |

## 4. 센서와 모터

| 센서 | 수량 | 위치 [CAD] | 연결 |
|---|---|---|---|
| Xsens MTi-3 (몸통 IMU) | 1 | 골반, 전용 마운트(09 mount, 10 bar ×3, 11 part) | USB, `/dev/Xsens`(vid 2639), 115200, 1 ms. 정책 입력 [설정] |
| iAHRS RB-SDA-v1 (다리 IMU) | 8 (다리당 4) | 엉덩이(IMU_holder), 정강이(03 shin IMU holder), 발목 회전부(03 AK45 IMU holder), 발(08 iAHRS foot mount) | USB-시리얼 CP2102. 시리얼 번호가 모두 0001이라 USB 포트로 이름을 붙인다: iAHRS2=1-1.1, iAHRS0=1-1.2, iAHRS1=1-1.3, iAHRS3=1-1.4. udev에는 4개만 등록되어 있고, `sensor_exp.yaml`은 iAHRS0과 iAHRS1만 쓴다 [설정] |
| Unitree L2 LiDAR | 1 | 골반 맨 위(34 lidar top plate) | 전원 12V(DC3.5-1.35, 약 10W, 히터 켜짐 최대 약 13W), 데이터 RJ45 → Jetson [이전 정보] |
| Orbbec Gemini 335Lg (깊이 카메라) | 1 | 골반 앞쪽 위, 정면을 봄 | **[미확인]** |
| ReSpeaker XVF3800 + 스피커 4Ω 5W | 1 | 골반 뒤쪽(30 respeaker asm) | USB → 허브 [이전 정보] |
| ToF (Adafruit #6574, VL53L7CX) | 2 | 골반판 아래 앞, 뒤 (CAD에 없음) | 안전 MCU 보드 ([boards/safety-board.md](../boards/safety-board.md) 8장) |
| 모터 엔코더 | 12 | 각 관절 | 모터 버스 |

| 모터 | 수량 | 관절 | 버스 |
|---|---|---|---|
| Unitree GO-M8010-6 | 8 | 엉덩이 yaw ×2(골반), 엉덩이 roll·pitch ×4(hip asm), 무릎 ×2(shin asm) | RS485, `/dev/Unitree`(FTDI vid 0403 pid 6014), master 0, 주기 8 ms(125 Hz), 기어비 6.33 |
| CubeMars AK45-36 KV80 | 4 | 발목 pitch·roll ×2(foot rotation asm) | CAN, CANable2(SLCAN) → can1, 1 Mbps, master 1, 주기 1 ms, 기어비 36. 온보드 mttcan이 can0을 쓰므로 can1 |

- CAD에 모델 상태가 꺼진(suppressed) iAHRS와 IMU_holder 인스턴스가 따로 있다. 다른 장착 위치 후보로 보인다.
- CAD에 없는 것: ToF, 안전 MCU, 비상정지, Logitech F710 수신기, USB-CAN(CANable), USB-RS485 어댑터.
- udev에 `/dev/Dynamixel`(FTDI)도 등록되어 있지만 지금 모델에는 Dynamixel이 없다. 예전 설정으로 보인다.
- CAN 모터가 4개뿐이라 CAN은 1채널(USB-CAN)이면 된다(D12).
- **메인 컴퓨터가 멈추면 즉시 컨택터를 차단한다**(D12). 엉덩이·무릎 모터 8개가 RS-485라 안전 MCU 보드가 감시하거나 댐핑할 수 없기 때문이다. 안전 MCU의 CAN 감시는 쓰지 않는다(펌웨어 설정). 무선 정지의 제한 시간 초과와 서 있는 중 움직임도 바로 컨택터 차단이다. 로봇은 댐핑 없이 넘어지므로, 넘어짐 보호 구조·바닥 매트·사람과의 최소 거리를 갖추기 전에는 R4 이후 단계도 이동형 행거를 쓴다.
- [ ] 모터 통신 타임아웃 동작 확인(GO-M8010-6, AK45-36): 명령이 끊기면 모터가 어떻게 되는지. 모터 내부 설정은 묻지 않고 바꾸지 않는다

## 5. 컴퓨터와 데이터 연결

| 부품 | 수량 | 위치 [CAD] |
|---|---|---|
| Jetson Orin Nano | 1 | 골반(07 part, 08 mount) |
| StarTech ST7300USBME (USB 허브) | 1 | 배터리 어셈블리 안. 7포트, 최대 5Gbps, 외부 전원 입력 7~48V |

```
Jetson ─ USB ─ StarTech USB 허브 ─ Xsens, ReSpeaker, 다리 iAHRS (어느 장치가 어느 포트인지 [미확인])
       ─ USB ─ USB-RS485 (/dev/Unitree) ─ GO-M8010-6 ×8
       ─ USB ─ CANable2 ─ can1 ─ AK45-36 ×4
       ─ RJ45 ─ L2 LiDAR
       ─ USB ─ F710 수신기
       ─ UART + 정지 신호선 ─ 안전 MCU 보드
       ─ I2C + 경보 ─ ② 전원·제어 보드
```

- udev의 iAHRS 포트 이름(1-1.1~1-1.4)은 허브 하나의 포트 4개다. 8개를 모두 쓰려면 허브 구성에 맞춰 나머지 포트 경로도 등록해야 한다.

## 6. 전원

| 항목 | 내용 |
|---|---|
| 배터리 | 삼성 50S(21700) 셀, 7S4P. 셀 만충 4.2V 기준 29.4V지만 **충전은 셀당 4.1V(28.7V)까지만 한다**(2026-12-16 결정: 모터 최대 전압 30V에 여유를 두기 위해. 충전기 설정으로 하고 BMS는 건드리지 않는다). 방전 하한 약 17.5V, 약 20Ah(4.1V 충전으로 조금 줄어든다). 12 battery asm(앞뒤 케이스) [CAD] |
| BMS | 통신 없는 BMS. 잔량, 온도, 장애를 읽을 수 없다. 읽지 않는다(D13). 공용 포트(충전과 방전이 같은 단자)인지 [미확인]: 확인 전에는 충전 입구로 충전하지 않는다. 그동안은 메인 스위치를 끄고 지금까지처럼 배터리 단자로 충전하고, 잔량은 만충 때 다시 보정한다. 연속 정격, 과전류 차단 값, 충전 온도 보호 여부도 확인한다(협조 표) |
| 잔량 | ③-B의 분류기와 감시 IC로 전류를 적산한다. 배터리 온도는 NTC 2개 |
| 보드 | ① 안전 MCU 보드, ② 전원·제어 보드, ③-A 모터 분배 모듈 ×2, ③-B 메인 입력 보드 ([boards/](../boards/), D31). 안전 MCU 보드 문턱 값만 7S로 설정 |
| 충전기 | FY2945000 (29.4V 5A), 출력 XT90. **28.7V(4.1V/셀)로 설정을 바꿀 수 있는지 [미확인]**: 안 되면 28.7V 충전기로 바꾼다 |

**목표 배선 (2026-12-16 결정, 보드가 완성되면)**

```
배터리 + ─ 메인 퓨즈 ─ [③-B 분류기] ─┬─ 충전 입력 ◀─ ② J9 (아래)
                                       └─ 배터리 스위치 ─┬─ 프리차지 ┐
                                                         ├─ 컨택터 ──┴─ [③-A] ─ 왼쪽 다리 모터 6개
                                                         │               [③-A] ─ 오른쪽 다리 모터 6개
                                                         └─ ③-B 보드 출력 20A ─ [② 전원·제어 보드]
                                                            ├─ 12V 5A ─ Jetson
                                                            ├─ 12V 3A ─ L2 LiDAR
                                                            ├─ 배터리 전압 1A ─ ① 안전 MCU 보드
                                                            ├─ 배터리 전압 2A ─ StarTech USB 허브 (7~48V 입력)
                                                            └─ J9 충전 출력 ─ ③-B 충전 입력(분류기와 스위치 사이) ◀─ J8 ◀─ 몸 충전 입구 XT90 ◀─ 충전기
배터리 − ─ ③-B − 버스 (한 점) ─ ③-A −, ② −, 충전 −

② 예비 분기(지연형 퓨즈) ─ 유선 비상정지 접점 1 ─┬─ ① J12 COIL_POS ─ 컨택터 코일 ─ ① J12 COIL_NEG
                                              └─ ③-B 프리차지 스위치와 직렬 릴레이 전원
                 J12 MOTOR_V ─ ③-B MOTOR_V 탭
                 J10 ─ 유선 비상정지 접점 2,  J9 ─ 무선 비상정지 수신기
                 ToF 커넥터 ─ ToF 앞, 뒤
```

- 메인 퓨즈를 배터리 스위치보다 배터리 쪽에 두어 배터리와 스위치 사이 선까지 보호한다.
- 분류기는 + 쪽, 나뉘기 전에 둔다. 모든 부하 전류와 충전 전류가 지나간다.
- 컨택터는 모터 쪽에만 둔다. 모터 전원이 끊겨도 온보드 컴퓨터와 안전 MCU는 살아 있다. 컨택터 TE EV200HAANA는 코일 억제 회로가 내장되어 있어 안전 보드의 외부 클램프를 쓰지 않는다.
- − 쪽은 모두 한 점에 모은다. USB-RS485와 CANable이 온보드 컴퓨터 GND와 모터 GND를 잇기 때문에, 모터 −선이 빠지면 모터 전류가 USB 신호선으로 돌아올 수 있다. 모터 −선은 굵고 단단하게 연결한다.
- **BMS 공용 포트를 확인한 뒤에는 충전은 항상 몸의 충전 입구(XT90 패널형)로 한다.** 충전기를 배터리 XT90에 바로 꽂으면 충전 전류가 분류기를 지나지 않아 잔량이 틀어진다. 충전 입구에서 ② J8(XT30)까지는 AWG16 이상. 5A는 20Ah 팩에 약 0.25C이고, 충전 중 부하(약 1~2A)를 빼면 실제 충전 전류는 약 3~4A다.

**보드가 완성되면 쓰지 않는 기존 부품**: 단자대형 분배기 SG-PD-100A-6P ×2, 퓨즈박스 SZH-JA027 ×2(블레이드 퓨즈는 ③-A의 58V DC 정격 블레이드 퓨즈로 바뀜), 12V DC-DC RSD-60G-12. 보드가 완성될 때까지는 지금 배선(배터리 → 메인 퓨즈 → 스위치 → SG-PD → 퓨즈박스 → 모터, SG-PD → RSD-60G-12 → Jetson)을 그대로 쓴다.

**확인할 것**
- [ ] USB 허브 소비 전력이 ② 배터리 전압 분기(2A) 안인지(7포트를 모두 쓸 때). 허브 전원 커넥터
- [x] Unitree L2 입력 전압: 안정된 12V DC(② 12V 분기)
- [ ] 모터 입력 커패시턴스: 제품 페이지에 없다(GO-M8010-6, AK45-36 확인, 2026-12-16). 판매처 문의나 LCR 측정으로 정한다(모터를 움직이지 않음). 전원 커넥터는 GO-M8010-6 XT30(2+2, 전원+신호), AK45-36 XT30PW-M
- [ ] 충전 전압: 4.1V/셀로 바꾼 뒤 만충 전압이 28.7V 이하인지 잰다.
- [ ] 제동 초퍼: 동작 기준값(28.7V와 모터 최대 30V 사이)과 제동 저항 정격을 정한다. 넘어질 때 여러 모터가 한꺼번에 회생하는 경우를 시뮬레이션이나 벤치에서 잰다.

## 7. 공통 설계와 다른 점

공통 아키텍처는 [system-architecture.md](../system-architecture.md)와 [safety-concept.md](../safety-concept.md)를 따른다.

- [x] **독립 안전 계층**: 안전 MCU 보드를 붙인다(D19 결정). 보드 설계 완료, 주문 전 변경 반영 중. 메인 컴퓨터 멈춤 대응은 CAN 댐핑 대신 즉시 컨택터 차단(D12).
- [ ] **팔과 머리**: 없음. 표현(`express`)은 몸통 자세로만 할 수 있다.
- [x] **LiDAR와 카메라**: L2 LiDAR 1대와 깊이 카메라 1대. 카메라를 바꿀지(검토 후보: ZED X One S Wide ×2)는 정하지 않았다.
- [x] **ToF**: Adafruit #6574(VL53L7CX) 앞 1, 뒤 1로 정했다.

## 8. 확인할 것 (구성)

- [x] 정면 방향(+Z)과 왼쪽·오른쪽 다리: 사용자 확인
- [ ] 깊이 카메라 연결 방식
- [ ] LiDAR 수량(CAD 1대, 이전 정보 2대)
- [ ] 다리 IMU 8개를 모두 쓸지, udev에 나머지 포트를 등록할지

## 9. 실물 시험 전 최소 안전 장치

논문 실험을 포함한 모든 실물 시험 전에 확인한다. [test-stages.md](../test-stages.md)의 R 단계 공통 요구조건에 더한다.

- [ ] 행거에 건다(넘어질 때 받침). 행거는 있다
- [ ] 물리 비상 정지 (누르면 모터 전원이 끊긴다)
- [ ] 조이스틱 우선 (조이스틱 입력이 Claude의 명령보다 우선한다)
- [ ] 게이트웨이 워치독 (humanoid-llm-gateway가 멈추면 0 명령)
- [ ] 안전 MCU 보드(D19), 무선 비상정지, 즉시 차단 설정 확인(B2)
- [ ] 모터 통신 타임아웃 동작 확인 (4장)
- [ ] 유선 버튼 증명 시험 (매 시험 시작 전, operations.md 3장)
