# REVIEW — 공고 레이더 데모 영상 (2026-12-06)

## 만든 것
- 175 s(2:55), 1920×1080, 30fps, 무음. 5장면: intro 0–18 · how 18–42 · demo 42–132 · results 132–156 · numbers 156–175.
- 사용자 지정 구성 그대로(no-stops, 스토리 3안 단계 생략). 데모 장면 문장은 `runs/key/demo-opus-auto.txt` 실제 출력에서 그대로 옮김(문장 단위 발췌, 이모지 🔔만 제거). 결과물 장면은 `demo_out/` 실제 파일 발췌, 평가 수치는 `evals/results.md` 그대로.
- intro의 '공고 A~D'는 문제 설명용 예시 카드(실제 대회명 아님). 사용자 프로필은 가상(프로필 A) 표기.

## 측정한 것 / 본 것
- `npx hyperframes check --json`: 오류 0. 남긴 경고 `film_silent` — 무음은 요청 사항(저작권 위험 회피).
- 읽기 정지 구간 `dead_stretch`는 `data-hold="reading"`으로 의도 표시(터미널 카드·파일 카드·마지막 한계 줄).
- `snapshot --review` 3장 + 15개 시점 개별 프레임 확인. 고친 것: 이벤트 5 카드 하단 넘침(여백 축소), 프로필 카드 머리줄 줄바꿈, 일정표 카드 단어 끊김.
- 소리는 없음(측정상 audio_none). 폰 폭(360px) 시트는 열어보지 않음 — 본문 40px라 PC 시청 전제.

## 약한 곳
- 시각적으로 가장 약한 곳: how 장면 도식이 박스+선 위주라 단조롭다. 시간 있으면 근거 문장이 '조건 추출' 칸에서 '결정' 칸으로 이동하는 연결 동작 추가.
- demo는 글자량이 많아 이벤트 3·5 알림 문장이 3~4줄. 한 줄 2.5초 이상은 확보했으나 빠듯하다(이벤트 3 알림 ≈ 8초 노출).
- LangSmith trace 화면 캡처는 없음(비공개 프로젝트) — 텍스트로 trace id 위치만 안내.

## 재현
- 글꼴: Malgun Gothic은 재배포 불가라 `.gitignore`로 제외. 다시 렌더하려면 `C:\Windows\Fonts\malgun.ttf`, `malgunbd.ttf`를 `assets/fonts/`로 복사.
- 렌더: `npx hyperframes render -o "out/공고레이더-데모.mp4" -q delivery`
