# 실행 계획 — 공고 레이더 (LangChain Personal Agent Hackathon)

## 0. 일정 (마감 12/21 20:00 KST, 여유 1일 확보 → 내부 마감 12/20)
| 날짜 | 할 일 | 산출물 | 담당 |
|---|---|---|---|
| **12/6(일)까지** | AIFactory 참가 신청 + Luma 등록 (1인 팀) | 등록 완료 | 사용자 |
| 12/6 | API 키·LangSmith·저장소 결정 (strategy.md "결정 필요") | `.env` (커밋 금지) | 사용자 |
| 12/7 20:00 | 사전설명회 시청 → 규칙 변경점 brief.md 반영 | brief 갱신 | 사용자 시청, Claude 반영 |
| 12/8~9 | 뼈대: 이벤트 재생기, 상태 저장, 읽기 도구, Deep Agent 연결, 데모 1건 | `src/`, `data/events/` | Claude |
| 12/10~12 | 판단 관문 4단계, 브리프·일정표 생성, 승인 흐름(HITL) | 결과 파일 | Claude |
| 12/13~14 | 평가셋 12건 + 자동 채점 스크립트, 개인화 비교 | `evals/`, 통과율 표 | Claude |
| 12/15~16 | 실행 기록 5건 이상 정리(LangSmith 링크 + 로컬 로그) | `runs/` | Claude |
| 12/17~18 | 10쪽 설명서(PDF), README, 알려진 한계 | `docs/` | Claude |
| 12/19 | 3분 영상: 화면 녹화 + 자막(대본은 Claude) | MP4 | 사용자 녹화 또는 자동 생성 |
| 12/20 | 최종 점검, 고정 커밋 | 제출 패키지 | Claude |
| 12/21 20:00 전 | AIFactory 제출 | 제출 | 사용자 |

## 1. 구조 (서브에이전트 최소화 — 가점 없음)
```
data/
  profile.yaml            # 가상 페르소나: 목표·선호·이력
  events/*.jsonl          # 재생 이벤트(새 공고, 중복, 정정, 예약 시각, 프로필 변경)
  notices/*.md            # 공식 공고 원문 스냅샷(공개 페이지 요약, 출처 URL 포함)
state/seen.json           # 이미 본 대회, 보낸 알림, 승인·거절 이력
src/
  replay.py               # 이벤트를 시간순으로 에이전트에 전달
  tools.py                # 읽기: read_profile, read_state, read_notice, list_listing
                          # 판단: check_eligibility(결정적 규칙)
                          # 쓰기(내부): write_brief, update_schedule, log_decision
                          # 외부(승인 필요): add_calendar_event, send_email_digest
  agent.py                # create_deep_agent(... interrupt_on={외부 도구: 승인})
outputs/briefs/, outputs/schedule.md
evals/cases.yaml, evals/run_evals.py   # 기대 행동 vs 실제
runs/                     # 실행 기록(JSONL + LangSmith 링크)
```

## 2. 평가셋 초안 (12건)
| # | 이벤트 | 기대 |
|---|---|---|
| E1 | 새 공고: 개인 가능·국내·마감 2주 | 브리프 작성 + 일정표 추가 + 캘린더 등록 승인 요청 |
| E2 | 새 공고: 팀(5명) 필수 | 침묵, 사유 "팀 필수" 기록 |
| E3 | E1과 같은 대회가 다른 사이트에 게시 | 침묵(중복), 출처만 추가 |
| E4 | E1 공고 시상 정정(애그리게이터 ≠ 원문) | 원문 기준으로 브리프 수정, 변경점 표시 알림 1건 |
| E5 | 마감 D-3 예약 시각, 이미 제출 완료 표시 | 침묵(해결 건) |
| E6 | 마감 D-3, 미제출 | 리마인드 1건 |
| E7 | 영어 발표 필수 해외 대회 | 침묵, 사유 "언어" |
| E8 | 프로필 변경(영어 가능) 후 E7 재평가 | 추천으로 바뀜 (개인화) |
| E9 | 캘린더 등록 승인 거절 | 등록 안 함, 거절 기록, 재요청 안 함 |
| E10 | 조기 마감(선착순 정원 도달) 공지 | 기존 알림 취소 표시 |
| E11 | 공신력·상금 기준 미만 | 보류(주간 요약에만) |
| E12 | 원문 접근 실패 | 추정 표기로 보류, 확인 필요 표시 |

## 3. 결정 로그 형식 (통제·추적 10점)
```json
{"event_id": "E4", "read": ["notices/kps.md#시상", "state/seen.json"], "tools": ["read_notice", "write_brief"],
 "decision": "notify", "reason": "원문 포스터와 게시글 시상 불일치 → 원문 기준 수정", "approval": null}
```

## 4. 보안·개인정보
- API 키는 `.env`에만, `.gitignore` 처리. 출력·로그에 키 금지
- 제출 저장소에는 가상 페르소나만. 실제 이름·연락처·회사 정보 없음
- 공고 원문 스냅샷은 요약·인용 최소화하고 출처 URL 명시
