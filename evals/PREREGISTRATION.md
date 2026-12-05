# 평가 라벨 사전 고정 기록

- 고정일: 2026-12-05 (에이전트 코드 작성 전. 코드 착수 12/8)
- 대상: `evals/cases.yaml`(v3), `data/notices/*.md`(8건), `data/scenarios/variants/*.md`(9건) — 18개 파일
- SHA-256(파일 경로 + 내용, 줄바꿈 LF 정규화, 경로순 연결): `e85ba8c6ed79a25263fb3debb93429e309077bc457c98fcafe80b68dc50c1ba8`
- 재계산: `python evals/check_cases.py` → `evals/check_report.txt` 마지막 줄
- 증거: 위 해시 + 이 파일을 처음 담은 git 커밋과 GitHub 푸시 시각. 출품 저장소(12/8 생성)에 같은 파일을 그대로 옮기고 README에 이 해시를 적는다
- 이후 변경 규칙: 정답을 바꾸면 별도 커밋으로 사유를 `cases.yaml` changelog에 남기고 새 해시를 이 파일에 추가한다. 12/7 사전설명회 규칙 변경 외에는 바꾸지 않는다
- 한계: 같은 사람이 라벨·fixture·프롬프트를 만든다. 그래서 8건은 개발셋으로 보고, 일반화 주장은 12/14 라벨 커밋 → 12/15 코드 동결 후 실행하는 hold-out 3건으로만 한다

| 날짜 | 버전 | SHA-256 | 사유 |
|---|---|---|---|
| 2026-12-05 | v3 | `e85ba8c6ed79a25263fb3debb93429e309077bc457c98fcafe80b68dc50c1ba8` | 최초 고정(적대적 리뷰 2회 반영) |
