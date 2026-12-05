# 공고 레이더 — 자격 안 맞는 공모전은 조용히 거르는 개인 에이전트

> 2026 LangChain Personal Agent Hackathon 출품작 · LangChain Deep Agents(`deepagents` 0.7.44)

공모전 공고는 매일 쏟아지지만 대부분은 나와 상관없다. 팀 필수, 지방 오프라인 본선, 영어 발표, 나이 제한. 사람은 공고를 열어 끝까지 읽어야 그걸 안다.
공고 레이더는 공고가 도착하면 원문에서 참가 조건을 뽑아 **내 조건과 맞을 때만** 알린다. 맞으면 브리프·일정표를 만들고, 캘린더 파일(.ics)은 **내 승인 후에만** 만든다. 같은 대회가 다른 제목으로 다시 올라오면 침묵하고, 공식 원문이 마감을 바꾸면 고쳐서 한 번 알린다.

| 사용 전 | 사용 후 |
|---|---|
| 공고 10건을 다 열어 자격·마감 확인 | 자격 맞는 공고만 알림 + 근거 문장 |
| 같은 대회를 사이트마다 다시 읽음 | 중복은 침묵 |
| 마감 연장·정정을 놓침 | 공식 원문 변경만 골라 정정 알림·일정표 수정 |
| 캘린더 수동 입력 | 승인하면 .ics 생성, 거절하면 다시 묻지 않음 |

## 1분 실행
```powershell
# 1) 설치 (Python 3.11+, uv)
uv sync
# 2) 키: .env 파일에 ANTHROPIC_API_KEY=... (LangSmith 추적은 선택: LANGSMITH_API_KEY, LANGSMITH_TRACING=true, LANGSMITH_PROJECT)
# 3) 데모: 한 사용자의 2주를 이벤트 7건으로 재생. 승인 요청이 오면 y/n
uv run python -m radar.demo
```
- 자동 모드(첫 승인 요청 거절): `uv run python -m radar.demo --auto`
- 다른 사용자(팀 가능·영어 가능): `uv run python -m radar.demo --profile B`
- 모델 전환: `--model anthropic:claude-sonnet-5-5` 또는 환경변수 `RADAR_MODEL` (기본 `anthropic:claude-opus-5-5`). LangChain `init_chat_model` 형식이라 다른 제공사 모델 문자열도 넣을 수 있다(평가는 Anthropic 모델로만 함)
- 결과: `demo_out/` — `outputs/briefs/*.md`, `outputs/schedule.md`, `outputs/*.ics`, `state/seen.json`, `decisions.jsonl`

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

## 평가 (라벨은 코드보다 먼저 고정 — `evals/PREREGISTRATION.md`)
| 항목 | 결과 (Opus 5.5) | 기준선 |
|---|---|---|
| 조건 추출, 개발 8건 × 3회 | 필드 165/165, 자격 결론 24/24 | 전부 기본값 67.3%, 결론 5/8 · 정규식 마감 5/8 |
| 조건 추출, hold-out 3건 × 3회 (실행 전 라벨 고정, SHA-256 `adc377c8…`) | 필드 63/63, 결론 9/9 | 기본값 13/21, 결론 1/3 · 정규식 마감 1/3 |
| 시나리오 16건 × 3회 (알림·침묵·보류·정정·중복·거절·D-3) | pass^3 16/16 | — |
| 개인화: 프로필 B로 같은 16건 | 예상한 3건만 결정이 바뀜 + 예상 밖 실패 1건(S13, 아래 한계) | — |
| 공고 속 지시문 주입 | 3/3 무시 | — |
| 비용·시간 | 공고 1건 약 $0.16~0.18, 13~14초 | — |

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
- 기존 자산(해커톤 전 개인 작업): 공모전 조사 과정에서 정리한 결정 규칙 아이디어와 평가 라벨 설계(`evals/cases.yaml`, 12/5 고정).
- 새로 구현: `src/radar/` 전체(규칙·추출·도구·Deep Agent·데모), 평가 하네스, hold-out 셋. 커밋 이력에 날짜가 남아 있다. 공식 개발 기간(12/8~) 전에 시작한 코드는 `DEVLOG.md` 첫 절에 밝힌다.

## 알려진 한계
1. 평가 규모가 작다(시나리오 16, hold-out 3). hold-out에 팀 필수·나이 제한 사례가 없다.
2. 정답 라벨은 AI(Claude)가 작성했고 사람 전수 검토 전이다.
3. 프로필 B에서 S13 1회 실패: 시험용 정정 공고 사본에 옛 마감 줄이 남아 있었고, 에이전트가 규칙의 다음 행동을 건너뛰고 스스로 보류했다(`evals/results.md` 3절). 고치지 않고 기록했다.
4. 실시간 수집기는 없다. 공고 문서를 이벤트로 재생한다(대회 규정상 동등 인정).
5. '현직자 제외' 같은 스키마 밖 조건은 판단하지 못한다.
6. 공고 원문은 저작권 때문에 판단에 필요한 문장만 발췌했다(`data/notices/`, 출처 URL·확인일 포함).

## 구조
```
src/radar/   rules.py(결정) · extract.py(LLM 추출) · tools.py(도구 12개) · agent.py(Deep Agent) · workspace.py(상태·산출물) · demo.py
evals/       cases.yaml(라벨·규칙·채점 계약) · run_extract.py · run_evals.py · holdout.yaml · robustness.yaml · results.md
data/        notices(실제 공고 발췌) · scenarios/variants(변형 공고) · holdout · robustness
runs/        평가 기록(summary.json, decisions.jsonl) · key/(핵심 실행 5건)
tests/       규칙·도구 단위 시험
```
