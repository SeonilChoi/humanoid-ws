# ARTI-H1 펌웨어

| 폴더 | 보드 | 하는 일 |
|---|---|---|
| `safety-esp32/` | ESP32-S3-DevKitC-1 (USB 허브) | 컨트롤러 생존 신호 감시, 코일 MOSFET, 모터 쪽 전압 되읽기, 해제 래치, 앞 ToF |
| `estop-wireless/` | XIAO ESP32-C3 두 개 | 무선 비상정지 송신기(`tx`)와 수신기(`rx`) |
| `test/` | PC | 판단 로직 시험(`test_logic.py`), 벤치 호스트(`bench_host.py`) |

판단은 모두 `lib/`의 순수 C 모듈(libc 없음)에 있고, `src/`는 핀과 바이트만 옮긴다. 그래서 판단 로직은 PC에서 그대로 시험한다. **하드웨어 쪽(`src/`)은 컴파일까지만 확인했다.** 보드에 올려 돌려 본 적은 없고, 실물 확인은 B2에서 한다([robot.md 8.1장](../docs/robot.md)).

## 시험

```
python firmware/test/test_logic.py
```

clang(LLVM)만 있으면 된다. 프레임 부호화, 안전 상태 머신(부팅, 생존 신호 끊김, 카운터 멈춤, 재연결, 체인 열림, 투입 실패, 용착, ADC 고장, 프로토콜 버전), ToF 바닥 거르기, 무선 링크(닫힘 조건, 0.2초 끊김, 재전송, 송신기 재부팅, 버튼 디바운스와 잠들기)를 본다.

## 벤치 호스트

컨트롤러 없이 S3를 시험한다(ROS, 모터 필요 없음). hello와 생존 신호를 컨트롤러처럼 보내고 상태를 보여 준다. 키로 해제, 전원 요청 끔, 카운터 멈춤, 전송 멈춤, ToF 보정을 한다. 절차는 [robot.md 8.1장](../docs/robot.md).

```
pip install pyserial
python firmware/test/bench_host.py /dev/esp32_safety
```

## 빌드와 올리기

PlatformIO로 한다. 플랫폼은 `platformio.ini`에서 pioarduino `55.03.313`(Arduino core 3.3.13, ESP-IDF 5.5)으로, 앞 ToF 라이브러리는 STM32duino VL53L7CX `1.0.3`으로 고정한다. `stable` 주소는 core 4.x를 주므로 쓰지 않는다. 판을 올리면 세 대상(`tx`, `rx`, `safety`)을 다시 컴파일해 본다.

```
cd firmware/estop-wireless
copy include\estop_secrets.example.h include\estop_secrets.h
pio run -e rx -t upload
pio run -e tx -t upload
```

```
cd firmware/safety-esp32
pio run -t upload
```

- 짝 맞추기: 두 C3를 한 번씩 올리면 시리얼 모니터에 MAC이 나온다. `estop_secrets.h`에 페어 번호(로봇마다 다르게), 두 MAC, 무작위 16바이트 키 두 개를 넣고 다시 올린다. 이 파일은 커밋하지 않는다.
- S3는 DevKitC의 UART USB 포트를 쓴다. 포트를 열면 보드가 리셋될 수 있는데, 리셋하면 코일이 꺼진 채 시작하므로 안전 쪽이다.

## 배선

| 보드 | 핀 | 연결 |
|---|---|---|
| 송신기 C3 | D1 (GPIO3) | 비상정지 NC(단자 1, 3) → GND. D1 → 3V3에 100 kΩ 풀업 |
| 수신기 C3 | D2 (GPIO4) | 릴레이 모듈 IN(점퍼 High 트리거). D2 → GND에 10 kΩ 풀다운. 5V는 MP1584에서 |
| S3 | GPIO5 | MOSFET 모듈 신호(모듈 게이트 풀다운) |
| S3 | GPIO1 | 모터 쪽 전압, 100 kΩ / 10 kΩ 분압 |
| S3 | GPIO2 | 코일 + (비상정지와 릴레이 뒤), 100 kΩ / 22 kΩ 분압 |
| S3 | GPIO8, 9 | 앞 ToF I2C (SDA, SCL), 3V3, GND |

XIAO ESP32-C3는 따라온 외부 안테나를 꼭 단다.

## 컨트롤러 ↔ S3 프레임

460800 bps, 8N1. 프레임: `A5 5A | 종류 | 길이 | 내용 | CRC16`(CRC-16/CCITT-FALSE, 종류·길이·내용, 리틀 엔디언). 정의는 `humanoid-interfaces` 서브모듈(`arti-h1`)의 [`safety_frame/frame.h`](../humanoid-interfaces/safety_frame/frame.h) 하나이고, 펌웨어(`platformio.ini`의 `lib_deps`)와 컨트롤러(`humanoid_interfaces::safety_frame`)가 같은 파일을 쓴다. 그래서 펌웨어를 빌드하거나 시험하려면 `git submodule update --init humanoid-interfaces`가 필요하다. 호환되지 않게 바꾸면 `PROTO_MAJOR`를 올린다.

| 종류 | 방향 | 주기 | 내용 |
|---|---|---|---|
| `0x01` HOST_HELLO | → | 1초 | 프로토콜 주·부 버전 |
| `0x02` HOST_CMD | → | 50 Hz | 카운터(제어 루프가 돌 때만 증가), 모드, 플래그(전원 요청, ToF 보정), 해제 순번 |
| `0x81` ESP_HELLO | ← | hello마다 | 프로토콜 버전, 펌웨어 버전, git 해시, 리셋 원인 |
| `0x82` ESP_STATUS | ← | 50 Hz | 상태, 차단 사유, 래치된 고장, 정지 요청 플래그, 코일, 모터 쪽 전압, ToF 최소 거리와 나이, 가동 시간 |

규칙:
- 투입은 해제 순번이 바뀐 순간 한 번만 본다. 연결 뒤 첫 순번은 기준값일 뿐이라, ESP32가 리셋되거나 컨트롤러가 다시 시작해도 스스로 투입되지 않는다.
- 투입 조건: 주 버전이 같은 hello, 카운터가 시간 초과(100 ms) 안에 바뀜, 전원 요청, 래치된 고장 없음, 모터 쪽 전압이 꺼짐 문턱 아래.
- 투입 뒤 0.3초 안에 모터 쪽 전압이 오르지 않으면 '투입 실패'. 투입 중 전압이 20 ms 넘게 떨어지면 '체인 열림'(유선·무선 비상정지).
- 생존 신호가 끊기면 연결 상태를 지운다. 컨트롤러는 hello부터 다시 보낸다.
- 용착(코일을 끈 뒤 전압이 안 내려감)과 ADC 고장은 ESP32를 리셋해야 풀린다.
- 앞 ToF는 45° 아래를 봐서 바닥이 보인다. 빈 평지에 선 채 ToF 보정을 한 번 하면 영역마다 바닥 거리를 플래시에 저장하고, 그보다 80 mm 넘게 가까운 것만 장애물로 본다.

## 한계

- ESP32는 안전 인증 MCU가 아니다. MOSFET 단락이나 출력이 켜진 채 멈추는 고장은 버튼만 막는다(하드웨어 직렬).
- 무선 링크는 ESP-NOW 암호화와 순번으로 위조·재전송을 막지만 인증품이 아니다.
- 송신기 배터리 전압은 재지 않는다. 배터리가 다 되면 송신이 멈춰 로봇이 멈춘다.
- 시간값(생존 신호 시간 초과, `t_off_ms`, 전압 문턱)은 출발값이다. B2에서 재서 정한다([robot.md 8.1장](../docs/robot.md)).
