# humanoid-ws

이족 휴머노이드 로봇을 제어하는 작업 공간이다. 구성 요소와 규칙은 [CLAUDE.md](CLAUDE.md)에 있다. 비공개 저장소로 `humanoid-journals`(논문)와 `humanoid-people`(등록 인물과 동의 기록)가 있다.

## 문서 읽는 순서

1. [roadmap.md](docs/roadmap.md): 기준 문서. 요소별 수준과 세대(ARTI-H1 → H2 → H3)
2. [CLAUDE.md](CLAUDE.md): 구성 요소, 단계(1~6), 규칙
3. [system-architecture.md](docs/system-architecture.md): 전체 구조. 첫머리 목차에 읽을 순서가 있다
4. [test-stages.md](docs/test-stages.md): 시험 환경과 순서
5. [criteria.md](docs/criteria.md): 단계별 완료 기준
6. [decisions.md](docs/decisions.md): 결정 기록. 다른 문서가 D01 같은 번호로 가리킨다

## 작업별 문서

| 작업 | 문서 |
|---|---|
| 게이트웨이, Claude 도구 | system-architecture.md 4~5장, [interfaces.md](docs/interfaces.md) I1·I2 |
| 행동 관리자 | system-architecture.md 6~10장, interfaces.md I2·I3·I5 |
| 정책 학습 | system-architecture.md 2장(정책 전환, 관절 명령 다듬기), 3장 |
| 컨트롤러 | system-architecture.md 2장(배치 구조, 정지 방법, 정책 전환), interfaces.md I3·I4·I7 |
| 안전 계층 | [safety-concept.md](docs/safety-concept.md), system-architecture.md 2장 독립 안전 계층 |
| 하드웨어 | system-architecture.md 2장 하드웨어 요구사항 |
| 실물 시험, 전시 운영 | [operations.md](docs/operations.md), test-stages.md R 단계 |
| 얼굴 인식 | system-architecture.md 2장 얼굴 인식 |
| 로봇별 문서, 보드, 펌웨어 | 세대 브랜치의 `docs/robot.md`, `docs/boards/`, `hardware/`, `firmware/` |

## 문서 작성 규칙

- 아키텍처 문서는 목표와 원칙만 적는다. 값은 실험으로 정해 설정 파일이나 `criteria.md`에 둔다.
- 공통 문서에는 등록 인물의 이름을 쓰지 않는다.
- 정하지 않은 것은 `decisions.md`에 올리고, 결정하면 관련 문서를 함께 고친다.
- 문서는 검토가 끝날 때까지 한국어로 쓴다.
