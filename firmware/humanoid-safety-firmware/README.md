# humanoid-safety-firmware

안전 보드(`hardware/humanoid-safety-board`, STM32G474RE) 펌웨어. **지금은 BRAKE_FAULT 감시 모듈만 있다**(2026-12-17, 사용자 승인). 안전 루프 본체(비상정지, 워치독, 프리차지, 컨택터, UART)는 아직 없다.

## BRAKE_FAULT 감시

| 파일 | 내용 |
|---|---|
| `src/brake_fault.h/.c` | 상태 기계. 하드웨어 접근이 없어 PC에서 시험할 수 있다 |
| `src/brake_fault_stm32.h/.c` | PC7을 입력 + 내부 풀업으로 두고 읽는다(CMSIS 레지스터) |
| `test/test_brake_fault.c` | PC 시험. `make test` |

신호: ③-C 제동 초퍼 보드 J12-2 → 안전 보드 J21-8 → PC7. 정상 Low, 고장 High(평균 듀티 초과, 제동 저항 과열, 초퍼 전원 없음, 선 끊김).

| 상태 | 뜻 | 컨택터 닫기 | 프리차지 시작 | 보호 정지 요청 |
|---|---|---|---|---|
| IDLE | 컨택터 열림. 선이 High여도 무시(초퍼 전원 없음) | 안 됨 | 됨 | 없음 |
| CHECKING | 프리차지가 90 %에 닿음. 50 ms 안에 Low를 기다림 | 안 됨 | 안 됨 | 없음 |
| ARMED | 확인 통과. MOTOR_V ≥ VBAT의 90 %일 때 High가 20 ms 넘게 이어지면 FAULT | 됨 | 안 됨 | 없음 |
| FAULT | 잠김. `bf_user_reset()`으로만 풀림 | 안 됨 | 안 됨 | **있음** |

안전 루프에 붙이는 법(루프 본체를 만들 때):

1. 시작할 때 `bf_hw_init()`, `bf_init()`.
2. 1 ms마다 `bf_update()`에 PC7 값, MOTOR_V(PA3), VBAT(PA0)를 mV로 넣는다.
3. 프리차지에서 MOTOR_V가 VBAT의 90 %에 닿으면 `bf_precharge_reached()`. 컨택터는 `bf_contactor_close_allowed()`가 참일 때만 닫는다.
4. 컨택터를 열거나 프리차지를 그만둘 때마다 `bf_contactor_opened()`.
5. `bf_pstop_requested()`가 참이면 컨택터를 열고 PSTOP_OK를 High로 두고 메인 컴퓨터에 사유(`reason`)를 보고한다.
6. 사용자 해제 조작 때 `bf_user_reset()`.

이 모듈은 정지 요청만 더한다. 컨택터를 스스로 켜지 않는다. `bf_contactor_close_allowed()`와 `bf_precharge_allowed()`는 다른 모든 조건(비상정지, 워치독, 프리차지 제한 시간 등)과 AND로만 쓴다. 비상정지 경로는 바꾸지 않는다.

## 시험

C 라이브러리가 있는 컴파일러(gcc, clang + MinGW, Linux 등):

```
make test
```

Windows에서 LLVM clang만 있을 때(`winget install LLVM.LLVM`, C 라이브러리 없음). 결과는 종료 코드로 본다: 0 = 모두 통과, 아니면 처음 실패한 검사의 줄 번호.

```
mkdir build
clang -std=c99 -Wall -Wextra -Werror -O2 -ffreestanding -DBF_TEST_FREESTANDING -Isrc -nostdlib -fuse-ld=lld -Wl,-entry:main,-subsystem:console src/brake_fault.c test/test_brake_fault.c -o build/test_bf.exe
build\test_bf.exe & echo %ERRORLEVEL%
```

기록(2026-12-17, Windows, clang 23.1.7): 시험 11개 통과(종료 코드 0). 시험이 고장을 잡는지 보려고 일부러 틀린 코드 5가지(20 ms 경계, 50 ms 확인 없음, 컨택터 열기로 고장 풀림, 버스 꺼짐 무시 안 함, 확인 전 닫기 허용)로 돌려 모두 실패로 잡혔다.

PC 시험은 상태 기계만 본다. PC7 입력과 풀업(`brake_fault_stm32.c`)은 보드가 나온 뒤 실제 MCU에서 확인한다.
