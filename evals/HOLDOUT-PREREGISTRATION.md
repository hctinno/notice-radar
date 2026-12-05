# hold-out 라벨 사전 고정 기록

- 무엇: 개발셋 8건과 겹치지 않는 실제 공고 3건(`kwater-ai-safety`, `bdai-vision-hackathon`, `qnx-global-hackathon`)의 추출 정답·자격 결론(프로필 A·B). 일반화 주장은 이 결과로만 한다
- 언제: 2026-12-05 공식 원문 확인·라벨링. 이 공고들에 추출기·에이전트·LLM API를 한 번도 실행하기 전에 고정
- 대상 파일(4개): `evals/holdout.yaml`, `data/holdout/notices/bdai-vision-hackathon.md`, `data/holdout/notices/kwater-ai-safety.md`, `data/holdout/notices/qnx-global-hackathon.md`
- SHA-256(경로 + 내용, 줄바꿈 LF 정규화, 경로순 연결 — `evals/check_cases.py`와 같은 방식): `adc377c85ba30188b1c13c43e36ff37e5803f1d58d2d0f2a20b44ca41ba755c2`
- 검증: 근거 문장 14개 전부 발췌 원문의 부분 문자열(정규화 후), 결론 6개 전부 `radar.rules.conclude()` 재계산과 일치
- 실행 규칙: 코드 동결 전에는 이 공고들로 추출기·에이전트를 실행하지 않고, 프롬프트 개발에 쓰지 않는다. 동결 후 1회 실행해 개발셋과 따로 보고한다
- 변경 규칙: 정답을 바꾸면 별도 커밋으로 사유와 새 해시를 이 파일에 추가한다. 동결 후 실행 결과를 보고 정답을 바꾸지 않는다

## 정정 기록 (2026-12-06, 실행 후)
- `holdout.yaml` 2행 "사람이 라벨링했다"는 잘못된 표현이다. 라벨은 Claude(AI)가 작성했고 사용자 검토 전이다. 해시를 보존하려고 파일은 고치지 않고 여기 기록한다.
- 일정 변경: 원래 계획(`PREREGISTRATION.md` 9행 "12/14 라벨 커밋 → 12/15 동결 후 실행")과 달리, 12/5에 개발을 앞당기면서 코드 동결 태그 `radar-freeze-1`(654349e) → 12/6 00:02 라벨 커밋(efd41fc) → 실행 순서로 진행했다. '동결 후 라벨 고정, 그 뒤 실행'이라는 순서는 지켰다.
