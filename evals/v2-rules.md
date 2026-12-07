# v2 변경 (2026-12-07) — 사전 등록 뒤 추가한 제품 동작

사전 등록한 평가 라벨(`evals/cases.yaml` v3, SHA-256 `e85ba8c6…`)은 **바꾸지 않았다**. 아래 규칙·기능은 최종 리뷰(`review-final.md`, 64/100)가 지적한 제품 결함을 고친 것이다. 사전 등록 시나리오 16건의 기대값은 그대로이며, 정답 라벨을 넣어 규칙을 돌리는 `tests/test_rules.py`가 그대로 통과하는 것으로 확인했다.

| # | 변경 | 리뷰 지적 | 위치 | 시험 |
|---|---|---|---|---|
| 1 | 보류 결정이 나면 코드가 `outputs/check_needed.md`(대회·사유·원문 링크·시각)에 기록 | 보류 건이 사용자에게 보이지 않음 (-4) | `tools.py` `hold_record`, `workspace.add_check_needed` | `test_hold_writes_check_needed` |
| 2 | 브리프에 `- 원문:` 줄과 `## 근거 문장(원문)` 절 | 브리프에 근거·원문 링크 없음 (-3) | `tools.py` `write_brief` | `test_brief_has_source_and_evidence_and_completion` |
| 3 | 실사용 입구 CLI: `radar run <파일>`(메타데이터 없는 평문 포함), `tick`, `mark`, `status` | 실제 사용 입구 없음 (-3) | `cli.py`, `extract.notice_body` | `test_mark_and_plain_notice` |
| 4 | 처음 보는 대회의 마감이 지났으면 `silent/expired` | 마감 지난 공고도 알림 (-2) | `rules.decide` | `test_expired_is_silent` |
| 5 | `radar mark <id> submitted|cancelled` — 취소하면 `silent/cancelled`, 만든 .ics 삭제 | 제출 완료 입력 불가 (-1), 취소 경로 없음 (-1) | `workspace.mark`, `rules.decide` | `test_cancelled_is_silent`, `test_mark_and_plain_notice` |
| 6 | 실행 뒤 `check_completion`: 결정이 요구한 행동을 에이전트가 빠뜨리면 `incomplete`로 기록하고 확인 목록에 올림 | next_actions 건너뜀을 못 잡음, 조용한 실패 (-2) | `tools.check_completion` (데모·평가·CLI에서 호출) | 같은 시험 후반부 |
| 7 | 차단 기록에 실제 도구 이름(`"tool": "?"` 제거) | 추적 품질 결함 (-1) | `tools._need` | `test_blocked_records_tool_name` |
| 8 | 프로필을 제품 설정 `profile.yaml`로 분리(CLI 기본값) | 프로필이 평가 파일 (-2) | `profile.yaml`, `cli.py` | — |

## 채점에 미치는 영향
- 채점 계약(`cases.yaml` 3장)은 그대로다. `outputs`는 브리프·일정표·출처·리마인드·'원문 확인 필요' 사유만 본다. 새 파일 `check_needed.md`와 브리프의 새 줄은 채점 대상이 아니다.
- `check_completion` 결과(`incomplete`)는 채점에 넣지 않고 기록만 한다. v2 재평가 결과는 `evals/results.md` v2 절에 v1 결과와 나란히 적는다.
- 고치지 않은 것: 마감 충돌(정정 공고 속 옛 마감 문장)을 보류로 보내는 규칙은 사전 등록 결정 순서를 바꿔야 해서 넣지 않았다. 대신 6번 검사가 에이전트의 행동 누락을 드러낸다.
