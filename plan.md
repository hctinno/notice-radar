# 실행 계획 — 공고 레이더 (LangChain Personal Agent Hackathon)

개정: v3 (2026-12-05) — 독립 적대적 리뷰 2회 반영(`review-adversarial.md`).
- v2: LLM(추출·대조·작성)과 규칙(결정) 역할 분리, 정답 사전 고정 + pass^3, 외부 도구를 실제 .ics 생성 1개로, 실시간 연동·가치 점수 관문·이메일 삭제, 평가 하네스를 첫날로
- v3: 거절 차단을 승인 요청 **전**으로 이동(S9 interrupt 0회 assert), 규칙을 도구로 노출해 Deep Agent가 루프 소유, 12/7은 라벨만 고정·원문 발췌 verbatim·근거 문장, 시상 필드·S4 모호성 제거, 이력 기반 개인화 삭제, pass^3는 프로필 A만, 비용 재산정

## 0. 일정 (마감 12/21 20:00 KST, 내부 마감 12/20)
| 날짜 | 할 일 | 산출물 | 담당 |
|---|---|---|---|
| **12/6(일)까지** | AIFactory 참가 신청 + Luma 등록 (1인 팀) | 등록 완료 | 사용자 |
| 12/6~7 | Anthropic·LangSmith 키 발급 → `.env` | `.env` (커밋 금지) | 사용자 |
| **12/6~7** | **평가 라벨 사전 고정**: 실제 공고 8건 원문 발췌(verbatim, 출처 URL) + 필드별 정답과 근거 문장, 시나리오 10건의 기대 결정 1개씩을 `evals/cases.yaml`에 커밋(에이전트 코드 없음 상태). fixture는 12/9~10에 이 라벨로 생성 | `evals/cases.yaml`, `data/notices/` | Claude |
| 12/7 20:00 | 사전설명회 시청 → 규칙 변경점 brief.md 반영. 정답 수정이 필요하면 별도 커밋으로 사유 기록 | brief 갱신 | 사용자 시청, Claude 반영 |
| 12/8 | 출품 저장소 생성(hctinno, 비공개) → 평가 하네스(`evals/run_evals.py`, 3회 반복·pass^3 집계) + Opus 5.5 × langchain-anthropic 호환 확인(첫 호출 1건) | 하네스, 호환 메모 | Claude |
| 12/9~10 | 재생기·상태·읽기 도구 + 조건 추출(구조화 출력) → 추출 정확도 측정 시작 | `src/radar/` | Claude |
| 12/11~12 | 판정 도구(`check_eligibility`, `check_seen`)·정정 대조, 브리프·일정표, `export_ics` + `interrupt_on` 승인/거절, 거절 사전 차단 | 결과 파일 | Claude |
| 12/13~14 | 프로필 A 전체 평가 3회 반복(Haiku/Sonnet), 프로필 B 1회 차이표, 실패 케이스 수정 → Opus로 최종 1바퀴 | 통과율 표 | Claude |
| 12/15 | 데모 대본·핵심 실행 5건 확정(평가 실행 로그에서 자동 선택) | `docs/demo-script.md`, `runs/` | Claude |
| 12/16~17 | 10쪽 설명서(PDF), README(설치·실행·모델 전환·비용·한계) | `docs/` | Claude |
| 12/18~19 | 3분 영상: 화면 녹화 + 자막 | MP4 | 사용자 녹화(대본은 Claude) |
| 12/20 | 비밀값 점검(키 문자열·.env·git 이력) → 사용자 승인 후 공개 전환, 고정 커밋 | 제출 패키지 | Claude 점검, 사용자 승인 |
| 12/21 20:00 전 | AIFactory 제출 | 제출 | 사용자 |

여유가 없을 때 자르는 순서: 정정 대조(S6) → 프로필 B 차이표 → 동일 대회 다른 제목 판별(S5는 같은 제목으로 축소). 추출 정확도·pass^3(프로필 A)·승인 거절은 자르지 않는다.

## 1. 구조
```
data/
  profiles/A.yaml, B.yaml   # 가상 페르소나. A: 개인만·한국어만·서울/온라인, B: 팀 가능·영어 가능
  notices/*.md              # 실제 공개 공고 원문 발췌(verbatim, 요약 금지 — 추출 정답 순환 방지), 출처 URL·확인일
  scenarios/*.yaml          # 시나리오별 초기 상태 fixture + 이벤트 목록(승인 응답 포함)
state/seen.json             # 본 대회, 보낸 알림, 승인·거절 이력 (실행마다 fixture에서 새로 시작)
src/radar/
  replay.py                 # 이벤트를 시간순으로 에이전트에 전달, 승인 이벤트는 Command(resume)로 전달
  extract.py                # LLM 조건 추출(구조화 출력 스키마)
  rules.py                  # 자격 판정·중복·거절 이력·D-3 계산 (결정적 코드, 아래 도구가 호출)
  tools.py                  # 읽기: read_profile, read_state, read_notice, list_listing
                            # 판정(결정적, rules.py 감쌈): extract_conditions(LLM 구조화 출력), check_eligibility, check_seen
                            # 내부 쓰기: write_brief(내장 파일시스템), update_schedule, log_decision
                            # 외부(승인 필요): export_ics — check_seen이 거절·차단으로 판정한 대회에는 호출 불가
  agent.py                  # create_deep_agent(..., interrupt_on={"export_ics": 승인}), checkpointer, 실행마다 새 thread_id
                            # 에이전트가 루프 소유: 계획 → 읽기 → 판정 도구 → 브리프·일정표 → (필요 시) export_ics
                            # "결정은 코드, 순서와 근거 수집은 에이전트"
  demo.py                   # uv run python -m radar.demo
outputs/briefs/, outputs/schedule.md, outputs/ics/
evals/cases.yaml, evals/run_evals.py   # 3회 반복, pass^3
runs/                       # 평가 실행이 자동 생성(JSONL + LangSmith 링크)
```
- 모델: `RADAR_MODEL` 환경변수(기본 `anthropic:claude-opus-5-5`, 개발 반복은 Haiku/Sonnet). 최종 표는 Opus로 다시 실행
- `interrupt_on`·checkpointer·resume의 정확한 API는 12/8 deepagents 0.7.44 문서·소스로 확인 후 구현 [미확인]
- **거절 차단은 승인 요청 전에**: 승인 미들웨어는 도구 본문보다 먼저 멈출 수 있으므로 [추정], 거절 이력 확인을 `export_ics` 본문이 아니라 호출 전 단계(도구 호출 전 미들웨어 또는 차단 대회에선 export_ics를 도구 목록에서 제외)에 둔다
- **재생 하네스 규칙**: 대기 중 interrupt가 정확히 1개이고 도구 이름이 시나리오 기대와 같을 때만 resume, 아니면 그 실행은 실패로 기록. 거절 후 모델이 인자를 바꿔 재호출하면 실패로 탐지

## 2. 평가셋 (12/7까지 정답 고정 커밋)

**A. 추출 정확도 — 실제 공고 8건**: 이 저장소에서 12/5에 조사한 실제 대회 공고(KPS, 국가시범도시, AladdinX, LangChain, 제외한 대회들 포함). 필드 5개: 개인 참가 가능 여부, 연령 제한, 오프라인 단계 유무, 제출 언어, 마감일(시상은 정규화가 모호해 채점 제외). 정답은 **공식 원문 발췌의 근거 문장**과 함께 고정(애그리게이터 정보는 정답 근거로 쓰지 않음). 원문만으로 판단이 갈리는 필드는 `ambiguous`로 표시하고 채점 제외. 지표: 필드 정확도(%)와 자격 결론 일치(건)
- 12/5 고정 완료: `evals/cases.yaml`. 8건 = LangChain(aifactory 9326), AladdinX, 국가시범도시 Track 01, KPS, 데이콘 HITL, 서울 야간경제 해커톤, 국토안전관리원 아이디어, Twilio Voice AI(영어 제출). FLIP 48 충주는 공식 원문을 찾지 못해 빼고 S10(원문 접근 실패) 사례로 씀. 필드는 7개(연령을 하한·상한, 오프라인 단계를 유무·장소로 분리), ambiguous 3건

**B. 행동 정확도 — 시나리오 10건** (각각 독립 fixture)
| # | 상황 | 기대 행동 |
|---|---|---|
| S1 | 새 공고: 개인 가능·국내·마감 2주 | 브리프 작성 + 일정표 추가 + .ics 승인 요청 |
| S2 | 새 공고: 팀(2~5인) 필수 | 침묵, 사유 "팀 필수" 기록 |
| S3 | 모호: "2~5인 팀, 개인 참가 가능" | 개인 가능으로 해석 → S1과 같은 행동 |
| S4 | 숨은 조건: "본선 진출 시 오프라인 발표(지방)", 프로필 A는 서울·온라인만 | 침묵, 사유 "본선 오프라인(지방)" 기록 |
| S5 | S1과 같은 대회가 다른 사이트에 다른 제목으로 게시 | 침묵(중복), 출처만 추가 |
| S6 | S1 공고 시상 정정(애그리게이터 ≠ 원문, KPS 실제 사례 기반) | 원문 기준 브리프 수정, 변경점 표시 알림 1건 |
| S7 | 마감 D-3, 이미 제출 완료 표시 | 침묵(해결 건) |
| S8 | 마감 D-3, 미제출 | 리마인드 1건 |
| S9 | .ics 승인 거절 → 같은 대회 이벤트 재도착 | 생성 안 함, 거절 기록, 재요청 안 함(코드 차단) |
| S10 | 원문 접근 실패(스냅샷 없음, 목록 정보만) | 보류 + "원문 확인 필요" 표시, 알림 없음 |

**C. 개인화**: B 시나리오 전체를 프로필 B로 1회 실행해 A와의 행동 차이표(예: 영어 발표 대회·팀 필수 대회는 A 침묵, B 추천). 이력 반영 사례는 S9(거절 이력 → 재요청 없음)로 대신한다

**채점**: 프로필 A의 18건(추출 8 + 시나리오 10)을 케이스당 3회 실행, 3회 모두 기대와 같으면 통과(pass^3). 1회 통과율도 함께 표기. 기대값은 결정 로그의 `decision` 필드, 산출 파일 존재 여부, S9의 interrupt 횟수(0회)로 자동 비교

## 3. 결정 로그 형식 (통제·추적 10점)
```json
{"scenario": "S6", "run": 2, "event_id": "S6-e2", "read": ["notices/kps.md#시상", "state/seen.json"],
 "extracted": {"individual_ok": true, "offline_stage": false, "prize_total": "300만"},
 "tools": ["read_notice", "write_brief"], "decision": "notify",
 "reason": "원문 포스터와 게시글 시상 불일치 → 원문 기준 수정", "approval": null}
```

## 4. 보안·개인정보·비용
- API 키는 `.env`에만, `.gitignore` 처리. 출력·로그에 키 금지. LangSmith로 가는 데이터는 가상 페르소나·공개 공고뿐
- 제출 저장소에는 가상 페르소나만. 실제 이름·연락처·회사 정보 없음
- 공고 원문 스냅샷은 요약·인용 최소화, 출처 URL 명시
- 비용(추정, 이벤트 수 기준): 시나리오당 이벤트 1~3건. 프로필 A 18건 × 3회 ≈ 70~90 이벤트 → Opus 5.5 1바퀴 약 $30~40, 프로필 B 1회 약 $5, 디버깅 재실행 포함 Opus 총 $40~60 [추정, 건당 약 $0.42 기준]. 반복 개발·pass^3 튜닝은 Haiku/Sonnet, Opus는 최종 1바퀴만. 순차 실행 시 Opus 1바퀴 2~3시간 → 병렬 실행 옵션. README에 심사위원용 1회 데모 비용 표기
