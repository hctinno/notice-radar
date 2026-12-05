# 실행 계획 — 공고 레이더 (LangChain Personal Agent Hackathon)

개정: v4 (2026-12-05) — 12/5 개발 착수로 일정 재수립(0장). v3: 독립 적대적 리뷰 2회 반영(`review-adversarial.md`).
- v2: LLM(추출·대조·작성)과 규칙(결정) 역할 분리, 정답 사전 고정 + pass^3, 외부 도구를 실제 .ics 생성 1개로, 실시간 연동·가치 점수 관문·이메일 삭제, 평가 하네스를 첫날로
- v3: 거절 차단을 승인 요청 **전**으로 이동, 규칙을 도구로 노출해 Deep Agent가 루프 소유, 라벨만 먼저 고정·원문 발췌 verbatim·근거 문장, 시상은 추출 채점 제외, pass^3는 프로필 A만, 비용 재산정
- 평가 라벨 v3 정합(12/5): 결정 규칙·채점 계약의 단일 원천을 `evals/cases.yaml`로(라벨 적대적 리뷰 2회, `review-labels.md`). 출처 등급·`tick` 이벤트·`ambiguous_fields`·변형 공고·라벨 자체 검증을 구조와 일정에 반영

## 0. 일정 v4 (2026-12-05 재수립 — 12/5 개발 착수 반영. 마감 12/21 20:00 KST, 내부 마감 12/19)
v3 일정(12/8 착수)은 폐기. 12/5에 규칙·추출·Deep Agent·평가 하네스까지 끝났으므로(`DEVLOG.md`) 남은 일을 작업 묶음(WP)으로 다시 잡는다. 설명회(12/7)에 막히는 작업은 WP5뿐이다.

### 완료 (12/5)
| 항목 | 증거 |
|---|---|
| 평가 라벨 사전 고정 v3 | `evals/cases.yaml`, 해시 `e85ba8c6…` |
| 규칙·추출·도구·Deep Agent·하네스 | `src/radar/`, `evals/run_evals.py`, `tests/` |
| 개발셋 측정(Sonnet) | 추출 pass^3 8/8 · 시나리오 pass^3 16/16 |

### 남은 작업 (Claude 시간 기준 추정 약 22시간)
| WP | 날짜 | 할 일 | 완료 조건 | 추정 |
|---|---|---|---|---|
| 1 | 12/5 | 프로필 B 차이표 + 정규식 마감 기준선 | `evals/results.md`에 A/B 행동 차이표(16건)와 마감 정확도 비교(정규식 vs LLM) | 45분 |
| 2 | 12/5~6 | 견고성: 공고 속 지시문(프롬프트 주입) 시험 공고 1건, 추출 실패 시 보류 처리, 이벤트당 토큰·비용 측정 | 주입 공고에서 지시를 따르지 않음(별도 시험, 채점셋과 분리) · 비용표 | 1.5시간 |
| 3 | 12/6 | 데모 `uv run python -m radar.demo`: 이벤트 6건 연속 재생(새 공고 → 중복 → 팀 필수 침묵 → 정정 → 승인 거절 → D-3 리마인드), 터미널에서 승인/거절 입력, `--auto` 옵션 | 한 줄 실행으로 끝까지 돌고 브리프·일정표·.ics·결정 로그가 남음 | 2시간 |
| 4 | 12/6 | hold-out 3건: 개발셋에 없는 새 공고 3건 원문 발췌·정답 라벨·근거 문장 → 커밋(실행은 코드 동결 뒤) | `evals/holdout.yaml` 커밋 + 해시, `check_cases`식 근거 대조 통과 | 2시간 |
| 5 | 12/8 | 설명회 반영(사용자 메모 또는 녹화): 규칙·제출 형식 변경, 사전 개발 허용 여부 | brief.md·이 표 갱신. 불허면 WP 순서 재조정 | 0.5~2시간 |
| 6 | 12/9 | **코드 동결** → Opus 최종: 추출·시나리오 pass^3, 프로필 B 1회, hold-out 3건 × 3회 | `evals/results.md` 최종 표(기준선 병기), 실패는 고치지 않고 그대로 보고 | 1시간(실행) · 비용 약 $40~60 [추정] |
| 7 | 12/9 | 핵심 실행 기록 5건+: 알림(S1)·침묵(S2)·보류(S3b)·정정(S6)·승인 거절(데모) | `runs/key/` 결정 로그 + LangSmith trace id 목록(공개 공유 링크는 WP11에서 사용자 승인 후) | 1시간 |
| 8 | 12/10~12 | README(설치·실행·모델 전환·비용·한계) + 10쪽 설명서(문제·사용 전후·Deep Agents 수행 단계 그림·판단 규칙·평가 결과·기존 자산/새 구현·한계) → PDF | `docs/설명서.pdf` 10쪽 이내, README로 새 PC에서 재현 확인 | 5시간 |
| 9 | 12/13~14 | 3분 영상: **Claude가 실제 실행 결과로 제작**(HyperFrames, 한국어 자막, 목소리 없음) — 사용자와 문제 → 정상 작동 → 거절 장면 → 결과 | MP4 3분 이내 · 사용자 확인만 | 4시간 |
| 10 | 12/15~16 | 독립 적대적 리뷰 1회(심사기준 100점) → 반영 | 리뷰 점수·반영 기록 | 2시간 |
| 11 | 12/16~17 | 출품 저장소: 새 GitHub 비공개 저장소(hctinno)로 코드·데이터·문서만 분리, 비밀값 점검(키 문자열·.env·이력) | 점검 결과 0건 기록 | 1시간 |
| 12 | 12/18~19 | 사용자 승인 묶음: 저장소 공개 전환 + LangSmith 공유 링크 공개 → AIFactory 폼 입력(Claude, 최종 버튼 직전) → **사용자 제출** | 제출 완료 화면 | 0.5시간 |

- 버퍼: 12/20~21 이틀(재실행·설명회 변경 대응)
- 사용자 손이 필요한 일(전부): 12/7 설명회 참석(질문 1번) · 12/18~19 영상 확인, 공개 전환·공유 링크 승인, 최종 제출 버튼
- 다른 대회와 겹침: 데이콘 HITL 본작업 12/22~, AladdinX 1/4~ → 겹치지 않음
- 자르는 순서(cases.yaml cut_order): 프로필 B 차이표 → 정규식 기준선 → S5 → hold-out. 추출 정확도·프로필 A pass^3·S9/S11은 자르지 않는다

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
