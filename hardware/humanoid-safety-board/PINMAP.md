# 안전 보드 핀 맵

MCU: STM32G474RETx (LQFP64). 이 표는 회로도(`humanoid-safety-board.kicad_sch`)와 같다. 대체 기능(AF) 번호는 CubeMX에서 다시 확인한다(아래 "확인 필요").

## MCU 핀

| 핀 | 포트 | 신호 | 방향 | 기본/비고 |
|---|---|---|---|---|
| 1 | VBAT | +3V3 | 전원 | |
| 2 | PC13 | WDI | 출력 | 외부 워치독 킥. **하강 에지만 인식**하므로 10 ms마다 짧은 Low 펄스. 창 1.85–27.5 ms(대표), 최악 2.22–23.4 ms. 첫 킥은 리셋 해제 뒤 23.4 ms 안 |
| 3 | PC14 | WDT_SET0 | 입력 | 워치독 설정 감시 (정상 0) |
| 4 | PC15 | ESTOP1_CLOSED | 입력 | 무선 E-stop 루프. High = 닫힘(정상). 내부 풀다운 사용. EXTI15. (2026-12-16 PB4에서 옮김) |
| 5 | PF0 | OSC_IN | — | 8 MHz 크리스털 |
| 6 | PF1 | OSC_OUT | — | |
| 7 | PG10 | NRST | 양방향 | 10k 풀업, 100 nF, 리셋 버튼, SWD, 워치독 WDO, 게이트 AND 입력 |
| 8–11 | PC0–PC3 | TOF1–4_LPN | 출력 | ToF LPn (Low = I2C 끔. 부팅 때 센서별 주소 지정에 사용) |
| 12 | PA0 | VBAT_SENSE | ADC | 100k/10k (풀스케일 약 36 V) |
| 13 | PA1 | COILP_SENSE | ADC | 코일+ 전압, 100k/10k |
| 14 | PA2 | COILN_SENSE | ADC | 코일− (MOSFET 드레인) 전압, 100k/10k (상단 1206) |
| 17 | PA3 | MOTOR_SENSE | ADC | 컨택터 모터 측 전압, 100k 1206 / 10k. 상단 저항은 J12 핀 3 바로 옆 |
| 18 | PA4 | LED_HB | 출력 | 녹색, 하트비트 |
| 19 | PA5 | LED_STOP | 출력 | 적색, 정지 상태 |
| 20 | PA6 | BUZZER | 출력 | 피에조 부저, 100 Ω 직렬 (TIM PWM) |
| 21 | PA7 | PUMP_PWM | 출력 | 차지 펌프 PWM, 100k 풀다운. 멈추면 컨택터 꺼짐 |
| 22, 23 | PC4, PC5 | TOF1_INT, TOF2_INT | 입력 | |
| 24–26 | PB0–PB2 | CAN1–3_S | 출력 | 트랜시버 S, 10k 풀업 (High = silent, 기본) |
| 30 | PB10 | LED_CAN1 | 출력 | 황색 |
| 33 | PB11 | LED_CAN2 | 출력 | 황색 |
| 34 | PB12 | CAN2_RX | FDCAN2 | |
| 35 | PB13 | CAN2_TX | FDCAN2 | |
| 36 | PB14 | ESTOP_RB | 입력 | ESTOP_OK 되읽기, R41 100k 직렬. 풀 없음 |
| 37 | PB15 | WDT_SET1 | 입력 | 워치독 설정 감시 (정상 1) |
| 38 | PC6 | EXP_LPN6 | 출력 | 측면 ToF 확장 |
| 39 | PC7 | EXP_INT6 | 입력 | **제동 초퍼 보드 BRAKE_FAULT**(J21-8, 2026-12-17). 내부 풀업을 켠다. 측면 ToF 6은 쓰지 않는다 |
| 40 | PC8 | I2C_SCL | I2C3 | 680 Ω 풀업 (JP3, 기본 연결), 1 MHz |
| 41 | PC9 | I2C_SDA | I2C3 | |
| 42 | PA8 | CAN3_RX | FDCAN3 | |
| 43 | PA9 | UART_TX | USART1 | 메인 컴퓨터로 |
| 44 | PA10 | UART_RX | USART1 | 메인 컴퓨터에서 |
| 45 | PA11 | CAN1_RX | FDCAN1 | |
| 46 | PA12 | CAN1_TX | FDCAN1 | |
| 49 | PA13 | SWDIO | SWD | |
| 50 | PA14 | SWCLK | SWD | |
| 51 | PA15 | CAN3_TX | FDCAN3 | |
| 52, 53 | PC10, PC11 | TOF3_INT, TOF4_INT | 입력 | |
| 54 | PC12 | EXP_LPN5 | 출력 | 측면 ToF 확장 |
| 55 | PD2 | EXP_INT5 | 입력 | 측면 ToF 확장 |
| 56 | PB3 | PSTOP_RB | 입력 | PSTOP_OK 되읽기, R42 100k 직렬. 풀 없음. SWO는 쓰지 않는다 |
| 57 | PB4 | LED_CAN3 | 출력 | 황색. 리셋 직후 내부 풀업으로 희미하게 켜질 수 있음(무해). 안전 신호에 쓰지 않는 핀(DESIGN_NOTES 5a C2) |
| 58 | PB5 | ESTOP2_CLOSED | 입력 | 유선 버튼 접점 2. High = 닫힘(정상). 내부 풀다운 사용. EXTI5는 TOF2_INT와 같이 씀 → 폴링 |
| 59 | PB6 | ESTOP_MCU_OK | 출력 | 100k 풀다운. High = MCU가 정상이라고 판단 |
| 60 | PB7 | PSTOP_MCU_OK | 출력 | 100k 풀다운. High = 보호 정지 없음 |
| 61 | PB8 | BOOT0 | 입력 | 10k 풀다운 |
| 62 | PB9 | PRECHG_EN | 출력 | 프리차지 켜기, R43 470 Ω → J22 핀 1. R44 100k 풀다운. 리셋 중 꺼짐 |
| 15, 31, 47, 63, 27 | VSS, VSSA | GND | | |
| 16, 32, 48, 64, 28, 29 | VDD, VREF+, VDDA | +3V3 | | |

리셋, 전원 투입, 펌웨어 정지 때 모든 출력은 풀업·풀다운 저항이 정한 안전 상태가 된다: CAN 송신 꺼짐(S High), ESTOP_OK와 PSTOP_OK는 High(정지 요청), 차지 펌프 정지(컨택터 꺼짐), 프리차지 꺼짐(PRECHG_EN Low).

## 커넥터

| 참조 | 이름 | 형식 | 위치 | 핀 |
|---|---|---|---|---|
| J1 | BATT_IN | Molex Micro-Fit 3.0, 2핀, 수평 | 왼쪽 가장자리 | 1 VBAT_IN, 2 GND. ② J2(SAFETY_BOARD_PWR, F2 1 A)에서. GND 선은 컨택터 코일 귀환도 나르므로 AWG20 이상 |
| J12 | CONTACTOR | Micro-Fit 3.0, 3핀, 수평 | 왼쪽 가장자리 | 1 COIL_POS (유선 버튼 접점 1을 거친 코일+, EV200 빨강), 2 COIL_NEG (코일−, EV200 검정, 보드가 끊음), 3 MOTOR_V (컨택터 모터 측). 코일 전류는 2번(COIL_NEG) → Q5만 지나며 그 경로는 0.5 mm. 1번은 감지용(LED, 분압)이라 전류가 작다. 투입 3.8 A·130 ms. 보드 밖 코일 전원에 T2A 지연형 퓨즈 |
| J9 | ESTOP1_WIRELESS | JST GH 2핀 | 왼쪽 가장자리 | 1 SRC (+5V, 470 Ω), 2 RET. NC 루프. 무선 수신기(Panasonic @seguro wes)의 **접점 2**만 잇는다. 접점 1은 보드 밖에서 코일에 직렬. 수신기 전원은 ② 보드 12 V 분기(J16) |
| J10 | ESTOP2_WIRED | JST GH 2핀 | 왼쪽 가장자리 | 1 SRC, 2 RET. 유선 2NC 버튼의 접점 2 |
| J11 | MAIN_COMPUTER | JST GH 6핀 | 왼쪽 가장자리 | 1 GND, 2 UART_TX(보드→), 3 UART_RX(→보드), 4 ESTOP_OK, 5 PSTOP_OK, 6 GND |
| J3, J4 | CAN1_A/B | JST GH 4핀 | 위 가장자리 | 1 CANH, 2 CANL, 3 GND, 4 GND (두 커넥터는 통과 연결) |
| J5, J6 | CAN2_A/B | JST GH 4핀 | 위 가장자리 | 같음 |
| J7, J8 | CAN3_A/B | JST GH 4핀 | 오른쪽 가장자리 | 같음 |
| J13–J16 | TOF1_FL, TOF2_FR, TOF3_RL, TOF4_RR | JST SH 4핀 (Qwiic) | 아래 가장자리, 윗면 | 1 GND, 2 +3V3, 3 SDA, 4 SCL. **ToF 센서 전원은 이 보드의 +3V3에서 받지 않는다**(2026-12-17): 하네스에서 핀 2는 잇지 않고, 센서 전원은 따로 둔 3.3 V 강압 모듈에서 받는다(DESIGN_NOTES 4c장) |
| J17–J20 | TOF1–4_CTL | JST SH 2핀 | 아래 가장자리, **아랫면** (J13–J16 바로 아래) | 1 LPn, 2 INT |
| J21 | TOF_EXP | 1×8 1.27 mm 헤더 | 오른쪽 안쪽 | GND, +3V3, SDA, SCL, LPN5, INT5, LPN6, INT6. **핀 8 = 제동 초퍼 보드 J12-2 BRAKE_FAULT, 핀 1 = 제동 초퍼 보드 J12-3 GND**(2026-12-17). **변환 하네스가 필요하다:** 제동 초퍼 보드 쪽은 JST GH 3핀(잠금 있음), 이 쪽은 1.27 mm 헤더(잠금 없음). 헤더 쪽 하우징을 접착제나 케이블 타이로 고정하고, 선이 빠지면 High = 고장(안전 쪽)이다 |
| J2 | SWD | 2×5 1.27 mm (ARM 10핀) | 오른쪽 안쪽 | 표준 Cortex 디버그 배치. 핀 6(SWO)은 무연결(PB3을 되읽기에 씀). JTAG가 아닌 SWD로만 쓴다 |
| J22 | PRECHARGE | JST GH 2핀, 수평 | **아랫면** 오른쪽 가장자리 (J8 아래) | 1 PRECHG_OUT (3.3 V, 470 Ω, 높음 = 프리차지 켬), 2 GND. 메인 입력 보드 프리차지 스위치(포토커플러 입력)로. **메인 입력 보드의 스위치 전원은 유선 비상정지 접점 1 뒤(COIL_POS 쪽)에서 받는다** — 버튼을 누르면 하드웨어로 끊긴다 |

기본안(2026-12-16): 다영역 ToF(VL53L7CX급) 앞 1개는 J13+J17, 뒤 1개는 J15+J19에 연결한다. J14+J18, J16+J20은 예비(센서를 더 달 때)다. 센서 모듈의 I2C_RST 핀은 모듈 쪽에서 Low로 묶는다(보드에 없음).

ESTOP_OK와 PSTOP_OK는 오픈 드레인이다. 풀업은 메인 컴퓨터 쪽에 둔다(3.3 V 쪽 권장, 10k 정도). Low = 정상, High 또는 보드 전원 없음 = 정지 요청. 보드는 두 선을 100k를 거쳐 PB14/PB3으로 되읽어 출력 트랜지스터 단락을 검출한다.

테스트 패드 TP1–TP24(아랫면)는 DESIGN_NOTES 2b장 표에 있다.

## 점퍼와 스위치

| 참조 | 기본 | 기능 |
|---|---|---|
| SW2 (아랫면) | 모두 끔 | CAN1/2/3 120 Ω 종단 |
| JP3 | 연결됨 | I2C 풀업 사용 |
| JP1, JP2 | 열림 | **개발 전용.** 둘 다 납땜하면 외부 워치독이 꺼진다. JP1이 납땜되면 Q6(BSS138)이 코일 MOSFET 게이트를 GND에 묶어 하드웨어로 컨택터를 막는다. MCU는 PC14/PB15로 이 상태를 읽어 메인 컴퓨터에 보고한다 |
