# humanoid-power-board-v2 커넥터 핀 배치

외형 100 × 75 mm. 장착 구멍 MH1~MH4는 Uno R3 위치(왼쪽 아래 모서리 기준)로 안전 MCU 보드와 같은 받침대에 맞는다. MH5, MH6은 오른쪽 위·아래 모서리 M3.

## 전원 커넥터

| 참조 | 이름 | 부품 | 핀 | 정격 | 위치 |
|---|---|---|---|---|---|
| J1 | BATT_IN | **XT60PW-M** (수, LCSC C98732) | 1 +, 2 − (GND = P-). 퓨즈 F1 15A | 30A급. 위쪽 ③-B 출력 퓨즈 20A보다 크다. 입력선 AWG14 이상 | 왼쪽 위. 플러그 쪽이 보드 가장자리 밖으로 약 3.3 mm 나온다 |
| J8 | CHARGE_IN | XT30PW-M (수) | 1 +, 2 − | 10A | 왼쪽 가운데 |
| J9 | CHARGE_OUT | XT30PW-M (수) | 1 + (③-B 충전 입력으로: 분류기와 배터리 스위치 사이, D36), 2 − | 10A | 아래 왼쪽. **배터리 스위치를 꺼도 배터리 전압이 걸린다**(실크 경고 "J9 = BATTERY V LIVE WITH SWITCH OFF") |
| J2 | SAFETY_BOARD_PWR | Micro-Fit 3.0 2핀 | 1 VBAT_P(F2 1A), 2 GND | 1A | 아래 가운데. 안전 MCU 보드 J1과 같은 커넥터 |
| J3 | SENSOR_PWR1 | Micro-Fit 3.0 2핀 | 1 VBAT_P(**F3 5A 지연형**), 2 GND | 5A 연속 | 아래 가운데 오른쪽. **컨택터 코일 전원**: 유선 비상정지 접점 1 → 안전 보드 J12 핀 1. 코일 선에는 안전 보드 쪽 T2A 지연형 퓨즈를 그대로 둔다(안전 보드 코일 배선 0.5 mm 기준) |
| J4 | SENSOR_PWR2 | Micro-Fit 3.0 2핀 | 1 VBAT_P(F4 2A), 2 GND | 2A | 위 오른쪽. ARTI-H1 USB 허브 |
| J7 | COMPUTER_12V | Micro-Fit 3.0 2핀 | 1 V12_PC(F6 5A, TVS D10), 2 GND | 5A | 오른쪽 가장자리 1번째(위) |
| J14 | LIDAR_12V | Micro-Fit 3.0 2핀 | 1 V12_LIDAR(F8 3A, D11), 2 GND | 3A | 오른쪽 2번째 |
| J15 | CAPTURE_12V | Micro-Fit 3.0 2핀 | 1 V12_CAP(F9 2A, D12), 2 GND | 2A | 오른쪽 3번째 |
| J16 | SPARE_12V | Micro-Fit 3.0 2핀 | 1 V12_AUX(F10 2A, D13), 2 GND | 2A | 오른쪽 4번째(아래) |

- 12V 출력 네 개의 합은 강압 정격 8A를 넘지 않게 쓴다(DESIGN_NOTES §5).
- J1(XT60), J8, J9(XT30)가 모두 수 커넥터이므로 하네스 쪽 극성과 암수를 확인한다. XT30, XT60은 잠금이 없으므로 하네스를 고정한다.

## 신호 커넥터

| 참조 | 이름 | 부품 | 핀 |
|---|---|---|---|
| J11 | COMPUTER_SIG | JST GH 8핀 | 1 GND, 2 SDA, 3 SCL, 4 ALERT_MAIN, 5 ALERT_CHG, 6 CHG_OFF, 7 CHG_DET_N, 8 GND |
| J17 | I2C_EXT | JST GH 4핀 | 1 3.3V, 2 SDA, 3 SCL, 4 GND. ③-B(메인 분류기 INA228) 연결 |
| J12 | NTC1 | JST GH 2핀 | 1 NTC, 2 GND |
| J13 | NTC2 | JST GH 2핀 | 1 NTC, 2 GND. **충전 온도 하드웨어 차단용, 반드시 연결.** 빠지거나 끊기면 충전이 꺼진다. 풀업은 VT(충전기 쪽 3.3 V, 충전기가 꽂혔을 때만 있음) |
| J10 | SHUNT_SENSE | JST GH 3핀 | **DNP.** 1 SH_P, 2 SH_N, 3 VBUS_S. 메인 분류기를 이 보드에서 다시 잴 때만 U4, R14~R16, C10과 함께 실장 |

- 신호 전압 3.3V. I2C 풀업 2.2 kΩ(보드 위). 컴퓨터나 ③-B 쪽에 풀업이 있으면 하나만 남긴다.
- J17 케이블이 30 cm를 넘으면 I2C 버퍼가 필요하다(③ 계획에서 정한다).

## I2C 주소

| 주소 | 부품 | 내용 |
|---|---|---|
| 0x40 | (③-B INA228) | 메인 분류기. 이 보드의 U4(0x40)는 DNP라 주소가 겹치지 않는다. ALERT은 ③-B 쪽에서 정한다 |
| 0x41 | U5 INA228 | 충전 전류(보드 위 5 mΩ). ALERT → ALERT_CHG |
| 0x48 | U6 ADS1115 | AIN0 NTC1, AIN1 NTC2, AIN2 V12_MON(100k/22k), AIN3 CHG_MON(100k/8.2k) |
| 0x49 | U7 TMP102 | 보드 온도 |

## 제어 신호

| 신호 | 방향 | 동작 |
|---|---|---|
| CHG_OFF | 컴퓨터 → 보드 | High(3.3V)면 충전 끔. 떠 있거나 Low면 충전 켬(100 kΩ 풀다운) |
| CHG_DET_N | 보드 → 컴퓨터 | 오픈 드레인, Low = 충전대 연결됨. 10 kΩ 풀업 |
| ALERT_MAIN, ALERT_CHG | 보드 → 컴퓨터 | 오픈 드레인, Low 활성, 10 kΩ 풀업. ALERT_MAIN은 U4가 DNP라 이 보드에서는 쓰이지 않는다 |

## LED

| 참조 | 색 | 뜻 |
|---|---|---|
| D3 | 녹색 | 12V(강압 출력) 있음 |
| D4 | 녹색 | 3.3V 있음 |
| D7 | 노랑 | 충전 입구 전압 있음 |
| D14~D17 | 녹색 | 12V 출력 J7, J14, J15, J16 각각 전압 있음(퓨즈 정상) |
