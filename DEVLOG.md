# 개발 기록 — 공고 레이더

## 2026-12-05 (공식 개발 기간 12/8 전 착수 — 제출 설명서에 '기존 자산'으로 밝힘)
사용자 지시로 공식 개발 기간(12/8~12/20)보다 먼저 코드를 시작했다. 평가 라벨(`evals/cases.yaml` v3, 해시 `e85ba8c6…`)은 코드 작성 전에 고정한 그대로이고, 코드를 쓰는 동안 바꾸지 않았다(`check_cases.py` 해시 동일). 12/7 설명회에서 사전 작업 허용 범위를 묻고, 허용되지 않으면 12/8 이후 커밋을 '새로 구현한 범위'로 나눠 표기한다.

### 만든 것
| 파일 | 내용 |
|---|---|
| `src/radar/rules.py` | cases.yaml 2장 결정 규칙(판정 순서·자격 결론·모호 필드 후보값 전수·D-3·나이). LLM 없음 |
| `src/radar/extract.py` | 조건 추출(구조화 출력 `json_schema`, 필드 7개 + 모호 필드 + 시상 + 근거 문장). 연도 없는 날짜는 이벤트 수신일 기준 |
| `src/radar/workspace.py` | 상태(`state/seen.json`)·브리프·일정표·.ics |
| `src/radar/tools.py` | 읽기 4 · 판정 3(`extract_conditions`, `compare_with_brief`, `decide_action`) · 내부 쓰기 4 · 외부 1(`export_ics`) |
| `src/radar/agent.py` | `create_deep_agent` + 체크포인터. 에이전트가 순서를 정하고, 결정은 `decide_action`(규칙) |
| `tests/test_rules.py` | 규칙이 정답 라벨로 기대값 전부 재현(추출 결론 16, 시나리오 16) |
| `evals/run_extract.py` | 추출 정확도(8건 × N회) |
| `evals/run_evals.py` | 시나리오 재생 하네스(새 작업 공간 → prior_state 주입 → 이벤트 1건 → interrupt 재개 → 실행 전후 파일 비교 채점), 결정 로그 JSONL |

### 설계 결정 (계획과 달라진 점)
1. **승인 요청 전 차단**: `interrupt_on` 대신 `export_ics` 도구 본문에서 규칙 확인 후 `langgraph.types.interrupt()`를 호출한다. 거절 이력이 있거나 규칙이 허용하지 않으면 승인 요청 자체가 생기지 않는다(plan.md '거절 차단은 승인 요청 전에'를 그대로 구현하는 가장 단순한 방법). 재개는 `Command(resume={"type": "approve"|"reject"})`
2. **변경점은 코드가 판정**: 처음엔 에이전트가 changed_fields를 정했는데, S13에서 에이전트가 추출값(12/28)을 자기 해석(12/21)으로 덮어 '변경 없음'으로 판단 → 정형 필드 7개 변경은 `field_diffs()`로 코드가 정하고, 표기가 제각각인 시상만 에이전트가 판단
3. **출처 목록**: 정정은 `brief_source`로 기록하고 `sources`는 처음 볼 때·중복 공고에서만 늘린다(채점 계약 outputs_spec과 일치)
4. **변경점 서식**: 브리프의 `## 변경점`은 도구가 `시상: 이전 → 새 값` 형태로 직접 만든다(에이전트가 영어 필드명으로 적어 S6 내용 검사 실패한 뒤)
5. 처음 보는 대회의 id는 수집기 문서 id(예 `S3a-kalis`), 이미 본 대회는 에이전트가 `list_seen`에서 고른 id

### 측정 (개발셋 — 일반화 주장은 hold-out으로만)
| 항목 | 모델 | 결과 | 기준선 |
|---|---|---|---|
| 추출 정확도 1회 | Haiku 5.5 | 필드 54/55, 케이스 6/8 | 필드 67.3%, 결론 5/8 |
| 추출 정확도 1회 | Sonnet 5.5 / Opus 5.5 | 필드 55/55, 케이스 8/8 | 〃 |
| 시나리오 1회 | Sonnet 5.5 | 12/16 → 원인 3개 수정 → S13 1건 → 수정 → **16/16** | — |
| 시나리오 pass^3 | Sonnet 5.5 | **16/16 (1회 통과 48/48)** | — |
| 추출 pass^3 | Sonnet 5.5 | 7/8 (dacon 마감 연도를 원문에 없는 2021로 1회 지어냄) → 연도 보정 `fix_year()` 추가 후 **8/8, 필드 165/165** | 필드 67.3%, 결론 5/8 |

- 연도 보정: 원문에 없는 연도를 모델이 쓰면 코드가 기준일 이후 가장 가까운 같은 월·일로 바꾼다(단위 시험 `test_fix_year`). 재실행 통과는 확률적이라 보정이 실제로 작동했는지는 단위 시험으로만 확인
- Haiku 실패: smartcity에서 개인 참가를 모호로 표시, dacon 마감 연도 2026으로 오인(→ 기준일 입력 추가 후 해결), twilio 시간대 미변환

### 다음
- 12/7 설명회 → 규칙 변경점 반영
- 프로필 B 차이표, 정규식 마감 기준선, 데모(`radar.demo`), README
- 12/13~14 Opus 최종 1바퀴, 12/14 hold-out 3건 라벨 고정

## 2026-12-06 — 코드 동결(`radar-freeze-1`)·Opus 최종·문서
| 항목 | 결과 | 기록 |
|---|---|---|
| 추출 개발 8건 × 3 | 필드 165/165, 결론 24/24 | `runs/extract-claude-opus-5-5-20261206-0005.json` |
| 추출 hold-out 3건 × 3 | 필드 63/63, 결론 9/9 (기본값 13/21·결론 1/3, 정규식 1/3) | `runs/extract-holdout-claude-opus-5-5-20261206-0003.json` |
| 시나리오 A × 3 | pass^3 16/16, $0.164/이벤트 | `runs/eval-claude-opus-5-5-A-20261205-2358/` |
| 프로필 B × 1 | 12/16 = 예상 차이 3 + S13 예상 밖 실패 | `runs/eval-claude-opus-5-5-B-20261206-0001/` |
| 견고성 R1 × 3 | 3/3 | `runs/eval-claude-opus-5-5-A-20261206-0003/` |
| 데모 `--auto` | 7/7 의도대로 | `runs/key/demo-opus-auto.txt` |

- S13(B) 실패: 시험 사본 `S13-aif9326.md` 22행에 옛 마감 12/21이 남음 + 에이전트가 next_actions를 건너뛰고 자체 보류. 동결 후라 고치지 않음 → `evals/results.md` 3절
- 문서: `README.md`, `docs/설명서.html` → `docs/설명서.pdf`(Edge headless, A4 10쪽). 팀명·저장소 주소 칸은 제출 전 채움

## 2026-12-07 — v2(`radar-freeze-2`): 최종 리뷰 지적 제품 결함 수정
- 변경 8건: 보류 목록 `check_needed.md`, 브리프 원문 링크·근거 문장, CLI(`radar run/tick/mark/status`, 평문 공고), 마감 지난 공고 침묵, 제출·취소 표시(.ics 삭제), 행동 누락 검사 `check_completion`, 차단 기록 도구 이름, `profile.yaml` 분리 → `evals/v2-rules.md`
- 사전 등록 라벨 해시 그대로(`e85ba8c6…`), 단위 시험 11건 통과
| 실행 | 결과 | 기록 |
|---|---|---|
| 시나리오 A × 3 | pass^3 16/16, incomplete 0/48, $0.168/이벤트 | `runs/eval-claude-opus-5-5-A-20261207-1521/` |
| 프로필 B × 1 | 13/16 = 예상 차이 3건만(S13 통과) | `runs/eval-claude-opus-5-5-B-20261207-1525/` |
| 데모 `--auto` | 7/7, 보류 건 check_needed.md 기록 | `runs/key/demo-opus-auto.txt` |
- 고치지 않음: 정정 공고 속 옛 마감 문장을 보류로 보내는 규칙(사전 등록 판정 순서 변경 필요)

