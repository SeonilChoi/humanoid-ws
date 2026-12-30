# humanoid-ws

이족 휴머노이드 로봇을 제어하는 작업 공간이다. 구성 요소와 규칙은 [AGENTS.md](AGENTS.md)에 있다.

## 폴더

| 폴더 | 내용 |
|---|---|
| `docs/` | 로드맵과 공통 문서 |
| `humanoid-*/` | 공통 코드 (구성 요소마다 폴더 하나) |
| `arti-h1/`, `arti-h2/`, `arti-h3/` | 그 세대의 문서, 보드, 펌웨어, 컨트롤러 |

별도 저장소는 셋이다: `humanoid-sim`(학습과 시뮬레이션), 비공개 `humanoid-journals`(논문)와 `humanoid-people`(등록 인물과 동의 기록). 필요한 PC에서만 이 폴더 안에 받는다.

## 문서 읽는 순서

1. [roadmap.md](docs/roadmap.md): 기준 문서. 요소별 수준, 세대(ARTI-H1 → H2 → H3), 결정 기록(D01~)
2. [AGENTS.md](AGENTS.md): 구성 요소, 단계(1~6), 규칙
3. [design.md](docs/design.md): 구조, 메시지(I1~I8), 안전 기능, 행동 관리자 상태 머신
4. [operations.md](docs/operations.md): 시험 환경, 단계별 완료 기준, 운영 절차

## 작업별 문서

| 작업 | 문서 |
|---|---|
| 게이트웨이, LLM 도구 | design.md 5장(I1·I2), 6장 |
| 행동 관리자 | design.md 5장(I2·I3·I5), 7장 |
| 인식 계층 (위치 추정) | design.md 5장(I5), 7.2 |
| 정책 학습 | design.md 2장(정책 전환), 7.3 |
| 컨트롤러 | design.md 2장, 4.1, 5장(I3·I4·I7) |
| 안전 계층 | design.md 4장 |
| 하드웨어 | design.md 8장 |
| 실물 시험, 전시 운영 | operations.md 2장(R 단계), 4장 |
| 얼굴 인식, 개인정보 | design.md 9장 |
| 로봇별 문서, 보드, 펌웨어 | 세대 폴더의 `docs/robot.md`, `docs/boards/`, `hardware/`, `firmware/` |

## 문서 작성 규칙

- 설계 문서는 목표와 원칙만 적는다. 값은 실험으로 정해 설정 파일이나 `operations.md`에 둔다.
- 공통 문서에는 등록 인물의 이름을 쓰지 않는다.
- 정하지 않은 것은 `roadmap.md` 결정 기록에 올리고, 결정하면 관련 문서를 함께 고친다.
- 문서는 검토가 끝날 때까지 한국어로 쓴다.
