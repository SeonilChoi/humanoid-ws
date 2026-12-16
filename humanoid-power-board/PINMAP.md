# humanoid-power-board 커넥터 핀 배치

기준 문서: `docs/pcb-power-board-circuit.md`. 외형은 Uno R3(68.58 × 53.34 mm), 장착 구멍 4개는 안전 MCU 보드와 같은 위치다.

## 전원 커넥터

| 참조 | 이름 | 부품 | 핀 | 정격 | 위치 |
|---|---|---|---|---|---|
| J1 | BATT_IN | XT30PW-M (수) | 1 +, 2 − (GND = P-). 퓨즈 F1 15A | 15A급, 합계 최대 약 12.4A | 왼쪽 위 |
| J8 | CHARGE_IN | XT30PW-M (수) | 1 +, 2 − | 10A | 왼쪽 가운데 |
| J9 | CHARGE_OUT | XT30PW-M (수) | 1 + (버스바 P+로), 2 − | 10A | 아래 왼쪽 |
| J5 | DCDC_IN | Micro-Fit 3.0 2핀 | 1 VBAT_P(퓨즈 7A 뒤), 2 GND | 8.5A | 왼쪽 아래 |
| J6 | DCDC_OUT_12V | Micro-Fit 3.0 2핀 | 1 모듈 12V 출력, 2 GND | 8.5A | 오른쪽 위 |
| J7 | COMPUTER_12V | Micro-Fit 3.0 2핀 | 1 V12(퓨즈 5A, TVS 뒤), 2 GND | 5A 부하 | 오른쪽 아래 |
| J2 | SAFETY_BOARD_PWR | Micro-Fit 3.0 2핀 | 1 VBAT_P(퓨즈 1A), 2 GND | 1A | 아래 가운데. 안전 MCU 보드 J1과 같은 커넥터 |
| J3 | SENSOR_PWR1 | Micro-Fit 3.0 2핀 | 1 VBAT_P(퓨즈 F3 7A 지연형), 2 GND | 5A 연속(커넥터 8.5A) | 아래 오른쪽. ARTI-H1: 12V 센서용 기존 DC-DC 입력 |
| J4 | SENSOR_PWR2 | Micro-Fit 3.0 2핀 | 1 VBAT_P(퓨즈 2A), 2 GND | 2A | 위 오른쪽 |

- 강압 모듈(12V)은 사용자가 따로 구해 보드 밖에 고정한다. J5 → 모듈 입력, 모듈 출력 → J6. 선택 기준은 DESIGN_NOTES §2.
- XT30 세 개가 모두 수 커넥터이므로 하네스 쪽 극성과 암수를 확인한다. 충전 입구는 역전압 보호가 있어 반대로 꽂혀도 상하지 않는다.

## 신호 커넥터

| 참조 | 이름 | 부품 | 핀 |
|---|---|---|---|
| J10 | SHUNT_SENSE | JST GH 3핀 | 1 SH_P(션트 배터리 쪽 감지), 2 SH_N(션트 부하 쪽 감지), 3 VBUS_S(배터리 전압 감지) |
| J11 | COMPUTER_SIG | JST GH 8핀 | 1 GND, 2 SDA, 3 SCL, 4 ALERT_MAIN, 5 ALERT_CHG, 6 CHG_OFF, 7 CHG_DET_N, 8 GND |
| J12 | NTC1 | JST GH 2핀 | 1 NTC, 2 GND |
| J13 | NTC2 | JST GH 2핀 | 1 NTC, 2 GND |

- J10의 세 선은 꼬아서 가져오고, 션트 쪽 끝에 인라인 퓨즈(예: 0.5A)를 둔다. 보드 입구에 10 Ω + 100 nF 필터, VBUS_S에 1 kΩ이 있다.
- 신호 전압은 3.3V다. I2C 풀업 2.2 kΩ(보드 위). 온보드 컴퓨터 쪽 풀업이 있으면 하나만 남긴다.

## I2C 주소 (온보드 컴퓨터 버스)

| 주소 | 부품 | 내용 |
|---|---|---|
| 0x40 | U4 INA228 | 메인 션트: 전류, 버스 전압, 전하 적산. ALERT → ALERT_MAIN |
| 0x41 | U5 INA228 | 충전 전류(보드 위 5 mΩ): ALERT → ALERT_CHG |
| 0x48 | U6 ADS1115 | AIN0 NTC1, AIN1 NTC2, AIN2 V12_MON(100k/22k), AIN3 CHG_MON(100k/8.2k) |
| 0x49 | U7 TMP102 | 보드 온도 |

## 제어 신호

| 신호 | 방향 | 동작 |
|---|---|---|
| CHG_OFF | 컴퓨터 → 보드 | High(3.3V)면 충전 끔. 떠 있거나 Low면 충전 켬(100 kΩ 풀다운). 컴퓨터가 꺼지면 켬으로 돌아온다 |
| CHG_DET_N | 보드 → 컴퓨터 | 오픈 드레인, Low = 충전대 연결됨(충전 입구 전압 있음). 10 kΩ 풀업(3.3V) |
| ALERT_MAIN, ALERT_CHG | 보드 → 컴퓨터 | INA228 경보, 오픈 드레인, Low 활성, 10 kΩ 풀업 |

## LED

| 참조 | 색 | 뜻 |
|---|---|---|
| D3 | 녹색 | 12V 출력 있음 |
| D4 | 녹색 | 3.3V 있음 |
| D7 | 노랑 | 충전 입구 전압 있음 |
