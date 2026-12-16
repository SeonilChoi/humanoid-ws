# ARTI-H1 센서와 배선 구조

ARTI-H1의 센서, 모터, 컴퓨터, 전원이 어디에 있고 어떻게 연결되는지 정리한 것이다. 로봇 개요는 [arti-h1.md](arti-h1.md), 사야 할 부품은 [arti-h1-parts.md](arti-h1-parts.md)에 있다.

출처 표시:
- **[CAD]** SolidWorks 모델 `D:\ARTI-H1\ARTI-H1.SLDASM`
- **[설정]** humanoid-controller 설정: `config/robot/ARTI-H1/motor.yaml`, `sensor.yaml`, `sensor_exp.yaml`, `requirements/udev-rules.sh`
- **[이전 정보]** 사용자가 전에 준 센서 표
- **[추정]** 위 자료로 추정한 것
- **[미확인]** 확인이 필요한 것

관절 정의는 `D:\ARTI-H1\arti_h1.urdf`에 있다. 관절은 12개이고, 다리마다 hip_yaw, hip_roll, hip_pitch, knee, ankle_pitch, ankle_roll이다.

## 1. 좌표와 방향 [CAD]

- 어셈블리 좌표계는 +Y가 위다. 골반 중심은 x≈47, z≈1143 mm이고, 다리는 x≈-23(asm-1)과 x≈117(asm-2)에 좌우 대칭으로 있다.
- **정면은 +Z다(사용자 확인).** 정면은 Xsens MTi가 달린 쪽이고 카메라가 보는 방향이다. 카메라 영상이 곧 로봇이 정면을 볼 때의 화면이다. 골반 중심 z≈1143, MTi z≈1209, 카메라 z≈1257.
- +Y가 위이고 +Z가 정면이므로 **+X가 왼쪽**이다. 그래서 **asm-2(x≈117)가 왼쪽 다리, asm-1(x≈-23)이 오른쪽 다리**다.
- 두 다리는 같은 어셈블리를 수직축으로 180° 돌려 배치했다. 그래서 엉덩이와 발의 iAHRS가 한쪽 다리에서는 앞에, 다른 쪽 다리에서는 뒤에 있다.

| 다리 | 부품 [CAD] |
|---|---|
| 왼쪽 (asm-2) | 엉덩이 GO-M8010 ×2, 엉덩이 iAHRS(뒤쪽, z≈1033), 무릎 GO-M8010, 정강이 iAHRS, 발목 AK45 ×2 + iAHRS, 발 iAHRS(뒤쪽, z≈1102) |
| 오른쪽 (asm-1) | 엉덩이 GO-M8010 ×2, 엉덩이 iAHRS(앞쪽, z≈1253), 무릎 GO-M8010, 정강이 iAHRS, 발목 AK45 ×2 + iAHRS, 발 iAHRS(앞쪽, z≈1184) |

## 2. 센서

| 센서 | 수량 | 위치 [CAD] | 연결 |
|---|---|---|---|
| Xsens MTi-3 (몸통 IMU) | 1 | 골반, 전용 마운트(09 mount, 10 bar ×3, 11 part) | USB, `/dev/Xsens`(vid 2639), 115200, 1 ms. 정책 입력 [설정] |
| iAHRS RB-SDA-v1 (다리 IMU) | 8 (다리당 4) | 엉덩이(IMU_holder), 정강이(03 shin IMU holder), 발목 회전부(03 AK45 IMU holder), 발(08 iAHRS foot mount) | USB-시리얼 CP2102. 시리얼 번호가 모두 0001이라 USB 포트로 이름을 붙인다: iAHRS2=1-1.1, iAHRS0=1-1.2, iAHRS1=1-1.3, iAHRS3=1-1.4. udev에는 4개만 등록되어 있고, `sensor_exp.yaml`은 iAHRS0과 iAHRS1만 쓴다. 정책 입력이 아니다 [설정] |
| Unitree L2 LiDAR | 1 [CAD] | 골반 맨 위(34 lidar top plate) | 전원 12V XT60 AUX, 데이터 RJ45 → Jetson [이전 정보] |
| Orbbec Gemini 335Lg (깊이 카메라) | 1 | 골반 앞쪽 위, 정면을 봄 | **[미확인]** |
| ReSpeaker XVF3800 + 스피커 4Ω 5W | 1 | 골반 뒤쪽(30 respeaker asm) | USB → 허브 [이전 정보] |
| 모터 엔코더 | 12 | 각 관절 | 모터 버스 |

- CAD에 모델 상태가 꺼진(suppressed) iAHRS와 IMU_holder 인스턴스가 따로 있다. 다른 장착 위치 후보로 보인다.
- CAD에 없는 것: ToF, 안전 MCU, 비상정지, Logitech F710 수신기, USB-CAN(CANable), USB-RS485 어댑터.

## 3. 모터와 버스 [CAD + 설정]

| 모터 | 수량 | 관절 | 버스 |
|---|---|---|---|
| Unitree GO-M8010-6 | 8 | 엉덩이 yaw ×2(골반), 엉덩이 roll·pitch ×4(hip asm), 무릎 ×2(shin asm) | RS485, `/dev/Unitree`(FTDI vid 0403 pid 6014), master 0, 주기 8 ms(125 Hz), 기어비 6.33 |
| CubeMars AK45-36 KV80 | 4 | 발목 pitch·roll ×2(foot rotation asm) | CAN, CANable2(SLCAN) → can1, 1 Mbps, master 1, 주기 1 ms, 기어비 36. 온보드 mttcan이 can0을 쓰므로 can1 |

- udev에 `/dev/Dynamixel`(FTDI)도 등록되어 있지만 지금 모델에는 Dynamixel이 없다. 예전 설정으로 보인다.

## 4. 컴퓨터, 허브, 전원 [CAD]

| 부품 | 수량 | 위치와 역할 |
|---|---|---|
| Jetson Orin Nano | 1 | 골반(07 part, 08 mount) |
| SZH-JA027 (퓨즈박스) | 2 | 앞쪽 위(z≈1240), 뒤쪽 아래(z≈1046). 퓨즈박스다(사용자 확인). 다리마다 1개씩 모터 퓨즈박스로 쓴다 |
| StarTech ST7300USBME (USB 허브) | 1 | 배터리 어셈블리 안. 7포트, 최대 5Gbps, 외부 전원 입력 7~48V, DIN 레일·벽 장착 (DigiKey) |
| 배터리 | 1 | 12 battery asm(앞뒤 케이스). 7S4P ([arti-h1.md](arti-h1.md) 전원) |
| Mean Well RSD-60G-12 (DC-DC, 12V 60W, 입력 9~36V) | 1 | 지금은 Jetson 전원. 최종 구성에서는 전원 분배 보드 J5/J6에 연결해 Jetson과 L2 LiDAR를 같이 먹인다 |
| SG-PD-100A-6P (단자대형 전원 분배기) | 2 | 골반 좌우. 퓨즈·스위치 없음. 100A 6극은 모델 이름 기준 [추정], 정격 미확인 |

- **CAD에는 케이블 라우팅이 없다.** 아래 배선은 부품 위치, 설정 파일, [이전 정보]로 추정한 것이다. 전원 배선은 **[미확인]**이다.

## 5. 추정 배선 [추정]

```
지금 (CAD, 전원 배선은 [미확인]):
배터리 ─ SG-PD-100A-6P ×2 ─┬─ 모터 전원
                            ├─ Jetson 전원
                            └─ RSD-60G-12 ─ 12V ─ LiDAR (XT60 AUX)

최종 구성 (2026-12-16 사용자 확정, arti-h1.md 전원):
배터리 + ─ 메인 퓨즈 ─ 배터리 스위치 ─ 분류기 ─ SG-PD + ─┬─ 컨택터 ─┬─ 퓨즈박스 SZH-JA027 (왼쪽 다리) ─ 모터 6개
                                                          │          └─ 퓨즈박스 SZH-JA027 (오른쪽 다리) ─ 모터 6개
                                                          ├─ 전원 분배 보드 J1 + ─┬─ J5 ─ RSD-60G-12 ─ J6 ─ J7 ─┬─ Jetson
                                                          │                       │                             └─ 인라인 퓨즈 ─ L2 LiDAR
                                                          │                       ├─ J2 ─ 안전 MCU 보드
                                                          │                       ├─ J4 ─ StarTech USB 허브 (7~48V 입력)
                                                          │                       └─ J10 ◀─ 분류기 감지 나사 3가닥
                                                          └─ 전원 분배 보드 J9 + ◀─ J8 ◀─ 충전기

배터리 − ─ SG-PD − ─┬─ 퓨즈박스 − ─ 모터 −
                    ├─ 전원 분배 보드 J1 −
                    └─ 전원 분배 보드 J9 −

Jetson ─ USB ─ StarTech USB 허브 ─ Xsens, ReSpeaker, 다리 iAHRS (어느 장치가 어느 포트인지 [미확인])
       ─ USB ─ USB-RS485 (/dev/Unitree) ─ GO-M8010-6 ×8
       ─ USB ─ CANable2 ─ can1 ─ AK45-36 ×4
       ─ RJ45 ─ L2 LiDAR
       ─ USB ─ F710 수신기
```

- udev의 iAHRS 포트 이름(1-1.1~1-1.4)은 허브 하나의 포트 4개다. 8개를 모두 쓰려면 허브 구성에 맞춰 나머지 포트 경로도 등록해야 한다.

## 6. 확인할 것

- [x] 정면 방향(+Z)과 왼쪽·오른쪽 다리(asm-2 왼쪽, asm-1 오른쪽): 사용자 확인
- [ ] 깊이 카메라 연결 방식. 카메라를 바꿀지(검토 중인 후보: ZED X One S Wide ×2)
- [ ] LiDAR 수량(CAD 1대, 이전 정보 2대)
- [x] USB 허브: StarTech ST7300USBME, 7포트(사용자 확인)
- [ ] USB 허브 전원 커넥터와 소비 전력(DigiKey 페이지에 없음)
- [x] 전원 배선: 최종 구성으로 확정(2026-12-16, arti-h1.md 전원)
- [x] SZH-JA027 ×2: 퓨즈박스(사용자 확인). 다리별 모터 퓨즈박스로 쓴다
- [ ] Unitree L2 허용 입력 전압 범위 [미확인]
- [ ] SG-PD-100A-6P 실제 정격(전류, 전압, 전선 굵기)
- [ ] 다리 IMU 8개를 모두 쓸지, udev에 나머지 포트를 등록할지
