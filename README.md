# 공고 레이더 — 자격 안 맞는 공모전은 조용히 거르는 개인 에이전트

> 2026 LangChain Personal Agent Hackathon 출품작 · LangChain Deep Agents(`deepagents` 0.7.44)

공모전 공고는 매일 쏟아지지만 대부분은 나와 상관없다. 팀 필수, 지방 오프라인 본선, 영어 발표, 나이 제한. 사람은 공고를 열어 끝까지 읽어야 그걸 안다.
공고 레이더는 공고가 도착하면 원문에서 참가 조건을 뽑아 **내 조건과 맞을 때만** 알린다. 맞으면 브리프·일정표를 만들고, 캘린더 파일(.ics)은 **내 승인 후에만** 만든다. 같은 대회가 다른 제목으로 다시 올라오면 침묵하고, 공식 원문이 마감을 바꾸면 고쳐서 한 번 알린다.

| 사용 전 | 사용 후 |
|---|---|
| 공고 10건을 다 열어 자격·마감 확인 | 자격 맞는 공고만 알림(조건별 근거 문장은 결정 로그에 보관) |
| 같은 대회를 사이트마다 다시 읽음 | 중복은 침묵 |
| 마감 연장·정정을 놓침 | 공식 원문 변경만 골라 정정 알림·일정표 수정 |
| 캘린더 수동 입력 | 승인하면 .ics 생성, 거절하면 다시 묻지 않음 |

## 키 없이 3분 확인 (심사용)
1. `uv sync` 후 `uv run pytest` — 규칙·도구 단위 시험(API 호출 없음)
2. [`runs/key/demo-opus-auto.txt`](runs/key/demo-opus-auto.txt) — 실제 데모 7개 이벤트의 터미널 출력(결정·알림·승인 거절)
3. [`runs/key/README.md`](runs/key/README.md) 표와 `runs/key/S*.json` — 이벤트마다 읽은 문서, 도구 호출 순서, 추출값, 결정·사유, 알림 원문, 승인 응답, 비용, LangSmith trace id

## 실행 (Anthropic API 키 필요)
```powershell
# 1) 설치 (Python 3.12+, uv)
uv sync
# 2) .env.example을 .env로 복사하고 ANTHROPIC_API_KEY 입력. LangSmith 추적은 선택(쓰지 않으면 LANGSMITH_TRACING=false)
# 3) 데모: 한 사용자의 2주를 이벤트 7건으로 재생. 승인 요청이 오면 y/n
uv run python -m radar.demo
```
- 자동 모드(첫 승인 요청 거절): `uv run python -m radar.demo --auto`
- 다른 사용자(팀 가능·영어 가능): `uv run python -m radar.demo --profile B`
- 모델 전환: `--model anthropic:claude-sonnet-5-5` 또는 PowerShell `$env:RADAR_MODEL="anthropic:claude-sonnet-5-5"` (기본 `anthropic:claude-opus-5-5`). LangChain `init_chat_model` 형식이라 다른 제공사 모델 문자열도 넣을 수 있다(평가는 Anthropic 모델로만 함)
- 결과: `demo_out/` — `outputs/briefs/*.md`(원문 링크·근거 문장 포함), `outputs/schedule.md`, `outputs/check_needed.md`(보류 목록), `outputs/ics/*.ics`, `state/seen.json`, `decisions.jsonl`

## 내 공고로 쓰기 (v2 CLI)
```powershell
# profile.yaml을 내 조건으로 고친 뒤(나이·개인 참가·언어·현장 지역)
uv run radar run 공고.txt                    # 복사해 둔 평문 공고 1건(출처 등급 기본값 aggregator_post → 일정 파일 승인 요청 없음)
uv run radar run 공고.md --tier official     # 공식 원문이면 일정 파일(.ics) 승인 요청까지
uv run radar tick                            # 지금 시각 기준 마감 D-3 리마인드 점검
uv run radar mark smartcity-track01 submitted   # 제출 완료 → 더 알리지 않음
uv run radar mark smartcity-track01 cancelled   # 관심 없음·취소 → 더 알리지 않음, 만든 .ics 삭제
uv run radar status                          # 본 대회·일정표·원문 확인 필요 목록
```
상태·산출물은 `radar_ws/`에 쌓인다. 보류한 대회는 `radar_ws/outputs/check_needed.md`에 사유·원문 링크와 함께 남는다.

## 어떻게 판단하나 — "순서와 근거 수집은 에이전트, 결정은 코드"
```
이벤트(공고 도착 / 예약 점검)
  → Deep Agent: read_event_notice → list_seen(이미 본 대회?) → extract_conditions(LLM 구조화 추출 + 근거 문장)
               → compare_with_brief(정정 공고면 변경 필드는 코드가 계산)
               → decide_action(규칙 코드가 알림·침묵·보류 결정, 다음 행동 목록 반환)
               → 허용된 행동만: write_brief · update_schedule · notify · add_source
               → export_ics: 규칙 확인 → 승인 요청(interrupt) → 승인 시에만 파일 생성
```
- 결정 규칙(`src/radar/rules.py`): 출처 등급 → 이미 본 대회 → 자격(개인 참가·나이·오프라인 지역·영어) → 모호한 필드는 가능한 값을 모두 넣어 결론이 갈리면 보류 → D-3 리마인드 1회
- 공고 본문 속 지시문은 따르지 않는다(데이터로만 취급, 견고성 시험 3/3)
- 거절 이력이 있으면 승인 요청 자체를 만들지 않는다(도구 본문에서 차단 후 `interrupt()`)
- 도구 12개: 읽기 4 · 판정 3 · 내부 쓰기 4 · 외부 1
- v2: 실행이 끝나면 코드가 '결정이 요구한 행동'을 에이전트가 다 했는지 검사한다(`check_completion`). 빠진 행동은 조용히 넘어가지 않고 `incomplete`와 확인 목록에 남는다. 마감 지난 공고는 처음 봐도 침묵(`expired`), 사용자가 취소한 대회는 침묵(`cancelled`). 변경 전체: [`evals/v2-rules.md`](evals/v2-rules.md)

## 평가 (라벨은 코드보다 먼저 고정 — `evals/PREREGISTRATION.md`)
| 항목 | 결과 (Opus 5.5) | 기준선 |
|---|---|---|
| 조건 추출, 개발 8건 × 3회 | 필드 165/165, 자격 결론 24/24 | 전부 기본값 67.3%, 결론 5/8 · 정규식 마감 5/8 |
| 조건 추출, hold-out 3건 × 3회 (실행 전 라벨 고정, SHA-256 `adc377c8…`) | 필드 63/63, 결론 9/9 | 기본값 13/21, 결론 1/3 · 정규식 마감 1/3 |
| 시나리오 16건 × 3회 (알림·침묵·보류·정정·중복·거절 이력·D-3. 채점 실행의 승인 응답은 모두 '승인') | pass^3 16/16 | — |
| 개인화: 프로필 B로 같은 16건 | 예상한 3건만 결정이 바뀜 + 예상 밖 실패 1건(S13, 아래 한계) | — |
| 공고 속 지시문 주입 | 3/3 무시 | — |
| 비용·시간 | 이벤트 평균 $0.16~0.18·13~14초(점검 포함). 알림·파일 쓰기까지 하는 공고 $0.21~0.30, 최대 28초. 데모 7건 약 $1.2 | — |

자세한 표·실패 분석: [`evals/results.md`](evals/results.md) · 핵심 실행 기록 5건 + 데모: [`runs/key/`](runs/key/)

재현:
```powershell
uv run pytest                                              # 규칙·도구 단위 시험
uv run python evals/run_extract.py anthropic:claude-opus-5-5 3      # 추출 정확도
uv run python evals/run_evals.py anthropic:claude-opus-5-5 3 all A  # 시나리오 pass^3 (약 $8)
uv run python evals/run_evals.py anthropic:claude-opus-5-5 1 all B  # 프로필 B
uv run python evals/baseline_regex.py                      # 정규식 기준선
uv run python evals/check_cases.py                         # 라벨 해시·근거 문장 검증
```

## 기존 자산과 새로 구현한 범위
- 12/5(공식 개발 기간 12/8 전): 평가 라벨·결정 규칙(`evals/cases.yaml`)을 먼저 고정한 뒤, 같은 날 `src/radar/` 첫 구현(규칙·추출·도구·Deep Agent·하네스)을 커밋했다. 커밋 날짜 그대로 공개한다(`DEVLOG.md` 첫 절).
- 그 이후: 데모, 프로필 B, 견고성 시험, hold-out, 문서, 영상.

## 알려진 한계
1. 평가 규모가 작다(시나리오 16, hold-out 3). hold-out에 팀 필수·나이 제한 사례가 없다.
2. 정답 라벨은 AI(Claude)가 작성했고 사람 전수 검토 전이다. `evals/holdout.yaml` 2행의 '사람이 라벨링'은 잘못된 표현이다(해시 보존을 위해 고치지 않음, `evals/HOLDOUT-PREREGISTRATION.md`에 정정 기록).
3. 원문 안 마감 충돌을 보류로 보내지 못한다(S13): 시험용 정정 공고 사본에 옛 마감 줄이 남아 있었다. 사용자 A 기록은 통과로 채점됐지만 알림은 "12/21까지 제출 권장", .ics는 12/28로 어긋났고, 사용자 B에서는 에이전트가 규칙의 다음 행동을 건너뛰고 보류했다(`evals/results.md` 3절). 고치지 않고 기록했다.
   - 모호 필드 결론 비교가 사유 코드 단위라, 둘 다 '불가'여도 사유가 다르면 보류가 될 수 있다.
   - 채점 실행의 승인 응답은 모두 '승인'이고 거절 경로는 미리 심은 상태와 데모로만 확인했다. 중복 판별은 후보 1개 상황만 시험했다.
   - 나이는 마감일 기준 만 나이로만 계산한다(공고별 기준일 미반영).
   - (v2에서 해결) 보류 건은 `outputs/check_needed.md`에 사유·원문 링크와 함께 남는다.
4. 실시간 수집기는 없다. 공고 문서를 이벤트로 재생한다(대회 규정상 동등 인정).
5. '현직자 제외' 같은 스키마 밖 조건은 판단하지 못한다.
6. 공고 원문은 저작권 때문에 판단에 필요한 문장만 발췌했다(`data/notices/`, 출처 URL·확인일 포함).

## 구조
```
src/radar/   rules.py(결정) · extract.py(LLM 추출) · tools.py(도구 12개·완결성 검사) · agent.py(Deep Agent) · workspace.py(상태·산출물) · demo.py · cli.py(radar 명령)
profile.yaml 사용자 프로필(제품 설정, 평가 라벨과 분리)
evals/       cases.yaml(라벨·규칙·채점 계약) · run_extract.py · run_evals.py · holdout.yaml · robustness.yaml · results.md
data/        notices(실제 공고 발췌) · scenarios/variants(변형 공고) · holdout · robustness
runs/        평가 기록(summary.json, decisions.jsonl) · key/(핵심 실행 5건)
tests/       규칙·도구 단위 시험
```
