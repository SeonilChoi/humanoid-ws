# 주문 메모: humanoid-power-board-v2 (②) REV 2.0

거버 job 파일(`gerbers/*-job.gbrjob`)과 기판 파일의 스택업이 이 표와 같다. 다르면 주문하지 않는다.

| 항목 | 값 |
|---|---|
| 품질 등급 | IPC-6012 Class 2, IPC-A-600 Class 2 |
| 외형 | 100.0 × 80.0 mm |
| 층 | 4층, 완성 두께 1.6 mm ±10% |
| 재질 | FR4, Tg 150 °C 이상 |
| 동박 | 외층 2 oz (70 µm), 내층 1 oz (35 µm) |
| 표면 처리 | ENIG (니켈 3~6 µm, 금 0.05 µm 이상) |
| 솔더 마스크 / 실크 | 양면 녹색 / 흰색 |
| 최소 선폭 (기판 실측) | 0.20 mm |
| 최소 간격 (규칙) | 0.2 mm (U7, U9 패드 사이, PWR_MID 0.15 mm) |
| 최소 구멍 (완성) | 비아 0.30 mm, 부품 구멍 0.60 mm |
| 전기 검사 | 100% (플라잉 프로브 또는 픽스처) |
| 임피던스 제어 | 없음 |
| 조립 | 윗면·아랫면 SMT. XT60/XT30, Micro-Fit, 전해, 퓨즈 홀더는 THT |

## 주문 전 확인

- 외층 2 oz에서 0.15 mm 간격을 주문처가 받는지 확인한다. 안 되면 외층 1 oz로 주문하고 DESIGN_NOTES §5의 큰 전류 경로를 다시 본다.
- 입력 정격은 33 V(6S, 7S 전용)로 정해졌다(D13 추가). 8S 이상 팩에는 쓰지 않는다.
- C2, C3은 330 µF 63 V 105 °C(C2930503).
- `drc_report.json` 오류 0, 미배선 0, 회로도 불일치 0. `erc_report.json` 0.
- BOM의 재고와 LCSC 번호. 재고가 적은 부품은 DESIGN_NOTES "부품 조달"을 본다.
- 판 번호가 실크, 거버 job, DESIGN_NOTES에서 같다. 거버를 만든 커밋 해시를 DESIGN_NOTES에 적는다.

## 파일

- `gerbers.zip`: 거버 11층 + 드릴(PTH/NPTH) + 드릴 맵 + job 파일
- `bom.csv`, `positions.csv`: JLC 조립 형식. 시험점, 장착 구멍, 압입 단자, 퓨즈 홀더는 위치 파일에서 뺐다(손 조립)
- `drc_report.json`, `erc_report.json`, 회로도 PDF
