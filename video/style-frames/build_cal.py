# 달력안 스토리보드(L-cal.html) 생성. 문장은 runs/key/demo-opus-auto.txt · demo-decisions.jsonl에서 그대로 옮김.
import pathlib

DAYS = [(11, d) for d in range(16, 31)] + [(12, d) for d in range(1, 21)]  # 11/16(월) ~ 12/20(일), 5주
EV = {  # 날짜: (상태, 칸 라벨)
    (11, 20): ("quiet", "침묵 · 팀 필수"),
    (11, 28): ("hold", "보류 · 원문 필요"),
    (11, 30): ("speak", "알림 · 참가 가능"),
    (12, 1): ("quiet", "침묵 · 중복"),
    (12, 2): ("speak", "정정 · 마감 변경"),
    (12, 16): ("speak", "D-3 · 리마인드"),
    (12, 17): ("quiet", "침묵 · 이미 알림"),
}
ORDER = list(EV)


def cal(upto=None, sel=None, dl=None, ghost=None, big=False, zone=None, empty=False):
    """upto: 이 날짜까지 공개, sel: 선택된 날, dl: 마감 칸, ghost: 옛 마감 칸, zone: D-3 구간"""
    cls = "cal big" if big else "cal"
    h = [f'<div class="{cls}">'] + [f'<div class="h">{w}</div>' for w in "월화수목금토일"]
    shown = [] if empty else (ORDER if upto is None else ORDER[: ORDER.index(upto) + 1])
    for m, d in DAYS:
        c, t = ["day"], ""
        if (m, d) in shown:
            st, lab = EV[(m, d)]
            c += ["ev", st]
            t = f'<span class="t">{lab}</span>'
        if sel == (m, d):
            c.append("sel")
        if dl == (m, d):
            c.append("dl"); t += '<span class="t dlt">마감 18:00</span>' if (m, d) not in shown else ""
        if ghost == (m, d):
            c.append("ghost"); t += '<span class="t dlt">옛 마감</span>'
        if zone and (m, d) in zone:
            c.append("zone")
        mon = '<span class="mon">' + ("11월" if m == 11 else "12월") + "</span>" if (m, d) in ((11, 16), (12, 1)) else ""
        h.append(f'<div class="{" ".join(c)}"><span class="n">{d}</span>{mon}{t}</div>')
    h.append("</div>")
    return "".join(h)


def panel(date, verdict, body, vcls=""):
    return f'<div class="panel"><div class="pd">{date}</div><div class="pv {vcls}">{verdict}</div>{body}</div>'


S = []
# 1 훅: 한 달 결과부터
S.append(('<div class="hook">4주 동안 7번 확인하고, 3번 말했다.</div>'
          + cal(dl=(12, 18), big=True)
          + '<div class="foot">공고 레이더 · 가상 사용자 A의 한 달 (데모 실행 기록)</div>'))
# 2 소개 + 사용자
S.append('<div class="intro"><div class="ti">공고 레이더</div><div class="le">공모전 공고를 대신 읽고,<br>꼭 필요할 때만 말하는 에이전트.</div>'
         '<div class="user"><div class="uh">가상 사용자 A</div><div class="ur"><span>생활</span><span>평일 근무 직장인</span></div><div class="ur"><span>참가 방식</span><span>혼자(1인)만</span></div>'
         '<div class="ur"><span>언어</span><span>한국어</span></div><div class="ur"><span>현장</span><span>서울, 온라인</span></div></div></div>'
         '<div class="right-cal">' + cal(empty=True) + '</div>')
# 3 11/20
S.append(cal(upto=(11, 20), sel=(11, 20)) + panel("11월 20일 금요일 · 공식 공고",
    "침묵", '<div class="doc">2026 서울 야간경제 활성화 해커톤<p>참가 대상은 … 대학생과 직장인 등 누구나 참여할 수 있다. <mark>개발자 1명 이상을 포함한 5명 내외의 팀을 구성해 신청하면 된다.</mark></p></div>'
    '<div class="why">혼자 나갈 수 없는 대회 → 알림 0건, 파일 0개</div>'))
# 4 11/28
S.append(cal(upto=(11, 28), sel=(11, 28)) + panel("11월 28일 토요일 · 목록 사이트",
    "보류", '<div class="doc">목록에 보이는 전부<p class="mono">FLIP 48 충주 해커톤 | 접수중</p></div>'
    '<div class="quote">“목록 사이트에 제목과 \'접수중\' 표시만 있어서 원문으로 참가 조건을 확인할 수 없습니다.”<small>에이전트 답변 (실제 출력)</small></div>', "hold"))
# 5 11/30
S.append(cal(upto=(11, 30), sel=(11, 30), dl=(12, 14)) + panel("11월 30일 월요일 · 공식 공고",
    "알림", '<div class="noti"><b>공고 레이더</b>참가 가능한 새 공모전: 2026 국가시범도시 AI 아이디어·기술 공모전 Track 01 국민 AI 아이디어(개인 참가 가능, 홈페이지 제출). 접수 마감 2026-12-14 18:00, 시상 240만원.</div>'
    '<div class="ask">캘린더 파일(.ics)로 내보낼까요?<div class="btns"><span class="off">승인</span><span class="on">거절</span></div></div>'
    '<div class="quote">“캘린더 일정 파일(.ics)은 승인을 거절하셔서 만들지 않았고, 다시 요청하지 않겠습니다.”<small>에이전트 답변 (실제 출력) · 데모의 승인 답은 자동 응답</small></div>', "speak"))
# 6 12/1
S.append(cal(upto=(12, 1), sel=(12, 1), dl=(12, 14)) + panel("12월 1일 화요일 · 모음 사이트 게시글",
    "침묵", '<div class="doc">국토부 시범도시 AI 공모전(국민 아이디어 부문)<p>접수 기간: 2026.11.16 ~ 2026.12.14 18:00 · 상금: 아이디어 부문 총 240만원</p></div>'
    '<div class="why">11월 30일에 본 대회와 같음, 새 정보 없음 → 출처만 추가</div>'))
# 7 12/2
S.append(cal(upto=(12, 2), sel=(12, 2), dl=(12, 18), ghost=(12, 14)) + panel("12월 2일 수요일 · 공식 공고 변경",
    "정정", '<div class="big2"><s>12/14 18:00</s> → 12/18 18:00</div>'
    '<div class="noti"><b>공고 레이더</b>[정정] 국가시범도시 AI 공모전 Track 01 국민 AI 아이디어: 공식 공고 기준 접수 마감이 12/14 18:00 → 12/18 18:00으로 바뀌었습니다. (시상 240만원 변동 없음)</div>'
    '<div class="why">브리프·일정표도 고침. 캘린더는 거절 이력이 있어 다시 묻지 않음</div>', "speak"))
# 8 12/16
S.append(cal(upto=(12, 16), sel=(12, 16), dl=(12, 18), zone=[(12, 16), (12, 17), (12, 18)]) + panel("12월 16일 수요일 · 예약 점검",
    "리마인드", '<div class="noti"><b>공고 레이더</b>[마감 임박] \'국민 AI 아이디어\' 접수 마감이 2026-12-18(금) 18:00입니다(약 2일 남음). 아직 제출 전으로 기록되어 있습니다. 개인 참가 가능, 아이디어 제안서 홈페이지 제출입니다.</div>'
    '<div class="why">마감 72시간 이내 · 미제출 · 리마인드 미발송 → 1회</div>', "speak"))
# 9 12/17
S.append(cal(upto=(12, 17), sel=(12, 17), dl=(12, 18)) + panel("12월 17일 목요일 · 예약 점검",
    "침묵", '<div class="quote">“이번 점검에서는 아무것도 하지 않았습니다.”<small>에이전트 답변 (실제 출력)</small></div>'
    '<div class="why">리마인드는 이미 보냄 → 같은 말을 두 번 하지 않음</div>'))
# 10 구조
S.append('<div class="say">읽는 건 에이전트, 정하는 건 코드.</div>'
         '<div class="flow"><div class="fx"><small>LangChain Deep Agents</small><b>원문 읽기</b><span>공고·이전 기록을 읽고<br>근거 문장과 조건을 뽑음</span></div><div class="fa">→</div>'
         '<div class="fx"><small>rules.py</small><b>결정</b><span>알림 · 침묵 · 보류 · 정정<br>같은 입력이면 같은 결과</span></div><div class="fa">→</div>'
         '<div class="fx"><small>승인 게이트</small><b>밖으로 나가는 일</b><span>캘린더 파일(.ics)은<br>사용자 승인 뒤에만</span></div></div>')
# 11 수치
S.append('<div class="nh">평가 — Opus 5.5<small>라벨은 코드·실행 전에 고정 · evals/results.md</small></div>'
         '<div class="st" style="left:200px"><b>165/165</b><span>조건 추출 필드 정확도<br>개발 8건 × 3회</span></div>'
         '<div class="st" style="left:820px"><b>63/63</b><span>hold-out 3건 × 3회<br>라벨 실행 전 고정</span></div>'
         '<div class="st" style="left:1340px"><b>16/16</b><span>시나리오 pass^3<br>16건을 3회 모두 통과</span></div>'
         '<div class="nf">공고 속 지시문 주입 3/3 따르지 않음 · 이벤트 평균 $0.16~0.18, 약 13~14초<br>한계: 프로필 B 시나리오 S13에서 예상 밖 실패 1건 — 고치지 않고 기록</div>')
# 12 엔딩
S.append('<div class="hook" style="top:70px">말을 아끼는 비서, 공고 레이더.</div>' + cal(dl=(12, 18), big=True)
         + '<div class="foot">11/28·12/1·12/2 공고는 시험용 변형 공고입니다 · LangChain Personal Agent Hackathon 출품작</div>')

BG = ["w", "w", "w", "g", "w", "g", "w", "g", "w", "g", "k", "w"]
css = pathlib.Path(__file__).with_name("L-cal.css").read_text(encoding="utf-8")
body = "".join(f'<section id="f{i+1}" class="{BG[i]}">{s}</section>' for i, s in enumerate(S))
out = f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>'
pathlib.Path(__file__).with_name("L-cal.html").write_text(out, encoding="utf-8")
print(len(S))
