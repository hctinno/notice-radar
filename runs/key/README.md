# 핵심 실행 기록 (Opus 5.5, 프로필 A, 시나리오 run 1)

원본: `runs/eval-claude-opus-5-5-A-20261205-2358/decisions.jsonl`. LangSmith trace id는 비공개 프로젝트에 있다(공개 링크는 사용자 승인 후).

| 시나리오 | 의미 | 결정 | 사용 도구 순서 | 알림 | 승인 | 비용 | trace id(첫 번째) |
|---|---|---|---|---|---|---|---|
| S1 | 알림(새 대회, 개인 참가 가능) | notify/eligible_new | read_event_notice → list_seen → extract_conditions → decide_action → write_brief → update_schedule → notify → export_ics → export_ics | 1 | approve | $0.207 | `01a246b7-3cf8-737f-a0df-a00cd7f544dd` |
| S2 | 침묵(팀 필수) | silent/team_required | read_event_notice → list_seen → extract_conditions → decide_action | 0 | - | $0.151 | `01a246b7-3c99-768b-b5c0-bdac9df33d98` |
| S3b | 보류(원문 내부 충돌) | hold/ambiguous_field | read_event_notice → list_seen → extract_conditions → decide_action | 0 | - | $0.149 | `01a246b7-a192-70b8-a3d7-a61723d8ac8d` |
| S6 | 정정 알림(시상 변경, .ics는 이때 처음 요청) | notify/correction | read_event_notice → list_seen → extract_conditions → compare_with_brief → compare_with_brief → decide_action → write_brief → notify → export_ics → export_ics | 1 | approve | $0.298 | `01a246b8-1b43-7484-87e7-c4f7f09c6329` |
| S13 | 정정 알림 + .ics 재요청(승인) — 주의: 알림 문구는 '12/21까지 제출 권장', .ics는 12/28로 어긋남(원문 안 마감 충돌, `evals/results.md` 3절) | notify/correction | read_event_notice → list_seen → extract_conditions → compare_with_brief → compare_with_brief → decide_action → write_brief → notify → update_schedule → export_ics → export_ics | 1 | approve | $0.288 | `01a246b9-24c9-75ea-b405-fdf4e0ecbd8b` |

데모(Opus 5.5, 7개 이벤트 연속, `--auto`로 첫 승인 요청 거절): 7건 모두 의도대로 — 침묵(팀 필수) → 보류(목록만) → 알림·승인 거절 → 침묵(중복) → 정정 알림(거절 이력으로 .ics 재요청 없음) → D-3 리마인드 → 침묵. `demo-opus-auto.txt`(터미널 출력), `demo-decisions.jsonl`(결정 로그)

참고: `export_ics`가 두 번 찍히는 것은 `interrupt()` 뒤 재개할 때 LangGraph가 그 도구 호출을 처음부터 다시 실행하기 때문이다(승인 요청은 1번, 채점의 interrupts 수도 1).
