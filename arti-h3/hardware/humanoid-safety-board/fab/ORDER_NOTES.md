# 주문 메모: humanoid-safety-board (①) REV 1.0

거버 job 파일(`gerbers/*-job.gbrjob`)과 기판 파일의 스택업이 이 표와 같다. 다르면 주문하지 않는다.

| 항목 | 값 |
|---|---|
| 품질 등급 | IPC-6012 Class 2, IPC-A-600 Class 2 |
| 외형 | 68.6 × 53.3 mm |
| 층 | 4층, 완성 두께 1.6 mm ±10% |
| 재질 | FR4, Tg 150 °C 이상 |
| 동박 | 외층 1 oz (35 µm), 내층 0.5 oz (17.5 µm) 이상 |
| 표면 처리 | ENIG (니켈 3~6 µm, 금 0.05 µm 이상) |
| 솔더 마스크 / 실크 | 양면 녹색 / 흰색 |
| 최소 선폭 (기판 실측) | 0.20 mm |
| 최소 간격 (규칙) | 0.15 mm (MCU LQFP-64 0.5 mm 피치 주변), 그 밖 0.2 mm |
| 최소 구멍 (완성) | 비아 0.30 mm, 부품 구멍 0.65 mm |
| 전기 검사 | 100% (플라잉 프로브 또는 픽스처) |
| 임피던스 제어 | 없음 |
| 비아 메움 | **모든 비아를 수지로 메우고 동박으로 덮는다(IPC-4761 Type VII, via-in-pad plated over).** SMD 패드 안 비아 40개와 구멍이 패드 가장자리에 걸치는 비아 10개(U3-49 SWDIO, R4-2 NRST, R19-2 PSTOP_OK 등)가 있어, 일부만 지정하면 빠진다. 메우지 않으면 리플로 때 땜납이 비아로 빠져 접합이 약해진다. 주문처가 못 하면 주문하지 않는다 |
| 조립 | SMT 양면(아랫면에 컨택터 구동, ToF 제어 커넥터, MCU 디커플링). THT: 커넥터 일부 |

## 주문 전 확인

- 모든 비아 메움·덮음(Type VII) 옵션과 추가 비용을 주문처에서 확인한다.
- 제조사 최소 간격 0.15 mm, 최소 선폭(기판 실측 값)을 받는지 확인한다.
- D4~D6이 NUP3105L(32 V)인지 BOM에서 확인한다(NUP2105L 24 V는 7S 버스 단락에서 탄다).
- `drc_report.json` 오류 0, 미배선 0, 회로도 불일치 0. `erc_report.json` 0.
- BOM의 재고와 LCSC 번호. 재고가 적은 부품은 DESIGN_NOTES "부품 조달"을 본다.
- 판 번호가 실크, 거버 job, DESIGN_NOTES에서 같다. 거버를 만든 커밋 해시를 DESIGN_NOTES에 적는다.

## 파일

- `gerbers.zip`: 거버 11층 + 드릴(PTH/NPTH) + 드릴 맵 + job 파일
- `bom.csv`, `humanoid-safety-board-pos.csv`: JLC 조립 형식. 시험점, 장착 구멍, 압입 단자, 퓨즈 홀더는 위치 파일에서 뺐다(손 조립)
- `drc_report.json`, `erc_report.json`, 회로도 PDF
