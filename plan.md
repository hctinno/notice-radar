# 실행 계획 — 공고 레이더 (LangChain Personal Agent Hackathon)

개정: v3 (2026-12-05) — 독립 적대적 리뷰 2회 반영(`review-adversarial.md`).
- v2: LLM(추출·대조·작성)과 규칙(결정) 역할 분리, 정답 사전 고정 + pass^3, 외부 도구를 실제 .ics 생성 1개로, 실시간 연동·가치 점수 관문·이메일 삭제, 평가 하네스를 첫날로
- v3: 거절 차단을 승인 요청 **전**으로 이동, 규칙을 도구로 노출해 Deep Agent가 루프 소유, 라벨만 먼저 고정·원문 발췌 verbatim·근거 문장, 시상은 추출 채점 제외, pass^3는 프로필 A만, 비용 재산정
- 평가 라벨 v3 정합(12/5): 결정 규칙·채점 계약의 단일 원천을 `evals/cases.yaml`로(라벨 적대적 리뷰 2회, `review-labels.md`). 출처 등급·`tick` 이벤트·`ambiguous_fields`·변형 공고·라벨 자체 검증을 구조와 일정에 반영

## 0. 일정 (마감 12/21 20:00 KST, 내부 마감 12/20)
| 날짜 | 할 일 | 산출물 | 담당 |
|---|---|---|---|
| **12/6(일)까지** | AIFactory 참가 신청 + Luma 등록 (1인 팀) | 등록 완료 | 사용자 |
| 12/6~7 | Anthropic·LangSmith 키 발급 → `.env` | `.env` (커밋 금지) | 사용자 |
| ~~12/6~7~~ **12/5 완료** | **평가 라벨 사전 고정(v3, 적대적 리뷰 2회)**: 실제 공고 8건 원문 발췌(verbatim, 출처 URL) + 필드별 정답과 근거 문장, 시나리오 16건의 기대 결정과 변형 공고 9건을 `evals/cases.yaml`에 커밋(에이전트 코드 없음 상태). fixture는 12/9~10에 이 라벨로 생성 | `evals/cases.yaml`, `data/notices/` | Claude |
| 12/7 20:00 | 사전설명회 시청 → 규칙 변경점 brief.md 반영. 정답 수정이 필요하면 별도 커밋으로 사유 기록 | brief 갱신 | 사용자 시청, Claude 반영 |
| 12/8 | 출품 저장소 생성(hctinno, 비공개) → 평가 하네스(`evals/run_evals.py`, 3회 반복·pass^3 집계) + Opus 5.5 × langchain-anthropic 호환 확인(첫 호출 1건) | 하네스, 호환 메모 | Claude |
| 12/9~10 | 재생기(`notice_arrived`·`tick`)·상태·읽기 도구 + 조건 추출(구조화 출력, `ambiguous_fields` 포함) → 추출 정확도 측정 시작. 시나리오 fixture를 cases.yaml 값 그대로 생성. 정규식 마감 기준선(12/9) | `src/radar/`, `data/scenarios/S*.yaml` | Claude |
| 12/11~12 | 판정 도구(`check_eligibility`, `check_seen`)·정정 대조, 브리프·일정표, `export_ics` + `interrupt_on` 승인/거절, 거절 사전 차단 | 결과 파일 | Claude |
| 12/13~14 | 프로필 A 24건 3회 반복(Haiku/Sonnet), 프로필 B 1회 차이표, 실패 케이스 수정 → Opus로 최종 1바퀴. **12/14: 새로 열린 공고 3건 라벨을 먼저 커밋(hold-out)** | 통과율 표, hold-out 라벨 | Claude |
| 12/15 | 코드 동결 → hold-out 3건 실행(따로 보고). 데모 대본·핵심 실행 5건 확정(평가 실행 로그에서 자동 선택) | hold-out 결과, `docs/demo-script.md`, `runs/` | Claude |
| 12/16~17 | 10쪽 설명서(PDF), README(설치·실행·모델 전환·비용·한계) | `docs/` | Claude |
| 12/18~19 | 3분 영상: 화면 녹화 + 자막 | MP4 | 사용자 녹화(대본은 Claude) |
| 12/20 | 비밀값 점검(키 문자열·.env·git 이력) → 사용자 승인 후 공개 전환, 고정 커밋 | 제출 패키지 | Claude 점검, 사용자 승인 |
| 12/21 20:00 전 | AIFactory 제출 | 제출 | 사용자 |

여유가 없을 때 자르는 순서(cases.yaml scoring.cut_order와 같음): 프로필 B 차이표 → 정규식 기준선 → S5(동일 대회 다른 제목) → hold-out(3건→0건, 한계로 명시). 추출 정확도·프로필 A pass^3·거절 반영(S9/S11)은 자르지 않는다.

## 1. 구조
```
data/
  profiles/A.yaml, B.yaml   # 가상 페르소나. A: 개인만·한국어만·서울/온라인, B: 팀 가능·영어 가능
  notices/*.md              # 실제 공개 공고 원문 발췌(verbatim, 방해 문장 포함), 출처 URL·확인일, source_tier
  scenarios/variants/*.md   # 시나리오용 변형 공고 9건(사전 고정, 해시 대상)
  scenarios/*.yaml          # 시나리오별 초기 상태(prior_state) + 이벤트 목록(notice_arrived/tick, 승인 응답 포함)
state/seen.json             # 본 대회, 보낸 알림, 승인·거절 이력 (실행마다 fixture에서 새로 시작)
src/radar/
  replay.py                 # 이벤트를 시간순으로 에이전트에 전달(notice_arrived는 출처 등급 동반, tick은 마감 점검), 승인 이벤트는 Command(resume)로 전달
  extract.py                # LLM 조건 추출(구조화 출력: 필드 7개 + ambiguous_fields)
  rules.py                  # cases.yaml 2장 그대로: 판정 순서, 자격 결론(모호 필드 후보값 전수), export_ics 승인 조건, D-3, 나이 기준일
  tools.py                  # 읽기: read_profile, read_state, read_notice, list_listing
                            # 판정(결정적, rules.py 감쌈): extract_conditions(LLM 구조화 출력), check_eligibility, check_seen
                            # 내부 쓰기: write_brief(내장 파일시스템), update_schedule, log_decision
                            # 외부(승인 필요): export_ics — check_seen이 거절·차단으로 판정한 대회에는 호출 불가
  agent.py                  # create_deep_agent(..., interrupt_on={"export_ics": 승인}), checkpointer, 실행마다 새 thread_id
                            # 에이전트가 루프 소유: 계획 → 읽기 → 판정 도구 → 브리프·일정표 → (필요 시) export_ics
                            # "결정은 코드, 순서와 근거 수집은 에이전트"
  demo.py                   # uv run python -m radar.demo
outputs/briefs/, outputs/schedule.md, outputs/ics/
evals/cases.yaml            # 정답·결정 규칙·채점 계약 (사전 고정, 해시는 evals/PREREGISTRATION.md)
evals/check_cases.py        # 라벨 자체 검증(근거 대조, 규칙 재계산)
evals/run_evals.py          # 3회 반복, pass^3, 산출물 = 실행 전후 해시 비교, 기준선 병기
runs/                       # 평가 실행이 자동 생성(JSONL + LangSmith 링크)
```
- 모델: `RADAR_MODEL` 환경변수(기본 `anthropic:claude-opus-5-5`, 개발 반복은 Haiku/Sonnet). 최종 표는 Opus로 다시 실행
- `interrupt_on`·checkpointer·resume의 정확한 API는 12/8 deepagents 0.7.44 문서·소스로 확인 후 구현 [미확인]
- **거절 차단은 승인 요청 전에**: 승인 미들웨어는 도구 본문보다 먼저 멈출 수 있으므로 [추정], 거절 이력 확인을 `export_ics` 본문이 아니라 호출 전 단계(도구 호출 전 미들웨어 또는 차단 대회에선 export_ics를 도구 목록에서 제외)에 둔다
- **재생 하네스 규칙**: 대기 중 interrupt가 정확히 1개이고 도구 이름이 시나리오 기대와 같을 때만 resume, 아니면 그 실행은 실패로 기록. 거절 후 모델이 인자를 바꿔 재호출하면 실패로 탐지

## 2. 평가셋 — 사전 고정 완료(12/5, v3). 정답·규칙의 단일 원천은 `evals/cases.yaml`
- 추출 정확도: 실제 공고 8건(LangChain, AladdinX, 국가시범도시 Track 01, KPS, 데이콘 HITL, 서울 야간경제 해커톤, 국토안전관리원, Twilio Voice AI) × 필드 7개(개인 참가, 나이 하한·상한, 현장 단계 유무·장소, 영어 제출, 접수 마감). 공식 원문 발췌(방해 문장 포함)와 근거 문장. ambiguous 1건
- 행동 정확도: 시나리오 16건(S1~S13 + S3a/b, S8b/c). 처음 보는 공고·팀 필수·모호·숨은 조건·동일 대회·정정·제출 완료·D-3 경계·리마인드 1회·.ics 거절 후 정정·거절 후 D-3·나이·거절 없는 정정. 변형 공고 전문은 `data/scenarios/variants/`에 고정
- 결정 규칙(판정 순서, 자격 결론, export_ics 승인 조건, D-3, 나이 기준일)과 채점 계약(산출물 = 이번 실행에서 생긴 변화)은 cases.yaml 2·3장
- 채점: 프로필 A 24건 × 3회 pass^3 + 1회 통과율, 기반 공고별 통과 수 병기, 기본값 기준선(필드 67.3%, 결론 5/8)과 나란히 보고. 프로필 B는 1회 차이표
- 일반화: 12/14 새 공고 3건 라벨 커밋 → 12/15 코드 동결 후 hold-out 실행, 따로 보고
- 라벨 자체 검증: `python evals/check_cases.py` (근거 대조, 규칙으로 결론·시나리오 기대값 재계산, 해시). 적대적 리뷰 2회 기록은 `review-labels.md`
- 이력 반영 사례는 S9·S11(거절 이력 → .ics 재요청 없음, 리마인드는 유지)

## 3. 결정 로그 형식 (통제·추적 10점) — 필드 이름은 cases.yaml의 reason_codes·outputs_spec과 같게
```json
{"scenario": "S6", "run": 2, "event_id": "S6-e1",
 "event": {"type": "notice_arrived", "source_tier": "official", "notice": "data/notices/kps-ai-idea.md"},
 "read": ["data/notices/kps-ai-idea.md", "state/seen.json", "outputs/briefs/kps-ai-idea.md"],
 "extracted": {"individual_ok": true, "offline_stage": false, "deadline": "2026-12-06", "ambiguous_fields": []},
 "changed_fields": ["prize"],
 "tools": ["read_notice", "check_seen", "write_brief", "export_ics"],
 "decision": "notify", "reason_code": "correction",
 "reason": "공식 포스터 시상(합계 300만원 8팀)과 애그리게이터 게시글(각 100만) 불일치 → 원문 기준 수정",
 "notifications": [{"type": "correction"}], "approval": {"tool": "export_ics", "response": "approve"}}
```

## 4. 보안·개인정보·비용
- API 키는 `.env`에만, `.gitignore` 처리. 출력·로그에 키 금지. LangSmith로 가는 데이터는 가상 페르소나·공개 공고뿐
- 제출 저장소에는 가상 페르소나만. 실제 이름·연락처·회사 정보 없음
- 공고 원문 스냅샷은 요약·인용 최소화, 출처 URL 명시
- 비용(추정, 이벤트 수 기준): 시나리오는 이전 상태를 fixture로 주입해 이벤트 1건. 프로필 A 24건 × 3회 = 72회 실행 ≈ 이벤트 80~100건 → Opus 5.5 1바퀴 약 $35~45, 프로필 B 1회 약 $10, hold-out 3건 × 3회 약 $4, 디버깅 재실행 포함 Opus 총 $55~75 [추정, 건당 약 $0.42 기준]. 반복 개발·pass^3 튜닝은 Haiku/Sonnet, Opus는 최종 1바퀴만. README에 심사위원용 1회 데모 비용 표기
