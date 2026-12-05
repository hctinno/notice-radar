# 달력안 영상 장면 생성기 → compositions/c-*.html
# 화면 문장은 runs/key/demo-opus-auto.txt · demo-decisions.jsonl · evals/results.md에서 그대로 옮긴다.
import pathlib

ROOT = pathlib.Path(__file__).parent
COMP = ROOT / "compositions"

FONT = ('@font-face{font-family:"Pretendard";src:url("assets/fonts/Pretendard-Regular.otf");font-weight:400}'
        '@font-face{font-family:"Pretendard";src:url("assets/fonts/Pretendard-Bold.otf");font-weight:700}')
BASE = (FONT + '#root{position:absolute;inset:0;font-family:"Pretendard",sans-serif;color:#1D1D1F;'
        'letter-spacing:-.01em;word-break:keep-all;font-variant-numeric:tabular-nums}'
        '*{box-sizing:border-box;margin:0;padding:0}')
INK, SUB, FAINT, BLUE, G = "#1D1D1F", "#6E6E73", "#86868B", "#0071E3", "#F5F5F7"

DAYS = [(11, d) for d in range(16, 31)] + [(12, d) for d in range(1, 21)]
EV = [((11, 20), "quiet", "침묵 · 팀 필수"), ((11, 28), "hold", "보류 · 원문 필요"),
      ((11, 30), "speak", "알림 · 참가 가능"), ((12, 1), "quiet", "침묵 · 중복"),
      ((12, 2), "speak", "정정 · 마감 변경"), ((12, 16), "speak", "D-3 · 리마인드"),
      ((12, 17), "quiet", "침묵 · 이미 알림")]


def key(md):
    return f"{md[0]:02d}{md[1]:02d}"


def grid(p, x0, y0, cw, ch, gap, fs_n, fs_t, cellbg, filled_all=False):
    """달력 칸 HTML. p=id 접두사. 반환 (html, 좌표함수)"""
    pos = {md: (x0 + (i % 7) * (cw + gap), y0 + (i // 7) * (ch + gap)) for i, md in enumerate(DAYS)}
    h = []
    for c, w in enumerate("월화수목금토일"):
        h.append(f'<div class="{p}h" style="left:{x0 + c * (cw + gap) + 12}px;top:{y0 - 40}px">{w}</div>')
    for md in DAYS:
        x, y = pos[md]
        mon = f'<span class="{p}mon">{md[0]}월</span>' if md in ((11, 16), (12, 1)) else ""
        ign = ' data-layout-ignore' if md in [e[0] for e in EV] else ''
        h.append(f'<div class="{p}cell"{ign} style="left:{x}px;top:{y}px;width:{cw}px;height:{ch}px;background:{cellbg}">'
                 f'<span class="{p}n">{md[1]}</span>{mon}</div>')
    for md, st, lab in EV:
        x, y = pos[md]
        mon = f'<span class="{p}mon">{md[0]}월</span>' if md in ((11, 16), (12, 1)) else ""
        h.append(f'<div id="{p}f{key(md)}" data-layout-allow-overlap class="{p}fill {st}" style="left:{x}px;top:{y}px;width:{cw}px;height:{ch}px;background:{cellbg}">'
                 f'<span class="{p}n b">{md[1]}</span>{mon}<span class="{p}t">{lab}</span></div>')
    css = (f'.{p}h{{position:absolute;font-size:{fs_t + 2}px;color:{SUB}}}'
           f'.{p}cell,.{p}fill{{position:absolute;border-radius:18px;padding:12px 14px}}'
           f'.{p}n{{font-size:{fs_n}px;color:{FAINT}}}.{p}n.b{{color:{INK};font-weight:700}}'
           f'.{p}mon{{font-size:{fs_t}px;color:{SUB};margin-left:6px}}'
           f'.{p}t{{position:absolute;left:14px;right:10px;bottom:12px;font-size:{fs_t}px;line-height:1.3;color:{SUB}}}'
           f'.{p}fill.quiet .{p}t::before{{content:"";display:inline-block;width:10px;height:10px;border-radius:50%;background:#8E8E93;margin-right:7px;vertical-align:1px}}'
           f'.{p}fill.hold{{box-shadow:inset 0 0 0 2px #C7C7CC}}'
           f'.{p}fill.speak{{background:{BLUE}!important}}.{p}fill.speak .{p}n,.{p}fill.speak .{p}t,.{p}fill.speak .{p}mon{{color:#fff}}'
           f'.{p}fill.speak .{p}t{{font-weight:700}}')
    return "".join(h), css, pos


def ring(id_, x, y, w, h, label, extra=""):
    return (f'<div id="{id_}" data-layout-allow-overlap style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:18px;'
            f'box-shadow:inset 0 0 0 3px {INK};{extra}"><span style="position:absolute;left:14px;bottom:12px;font-size:18px;'
            f'font-weight:700;color:{INK}">{label}</span></div>')


def comp(cid, css, body, js, dur_note=""):
    return (f'<template>\n<style>{BASE}{css}</style>\n<div id="root" data-composition-id="{cid}" data-width="1920" data-height="1080">'
            f'{body}</div>\n<script>\nconst tl = gsap.timeline({{ paused: true }});\n{js}\nwindow.__timelines["{cid}"] = tl;\n</script>\n</template>\n')


IN = "{opacity:0,y:24},{opacity:1,y:0,duration:0.6,ease:'expo.out'}"
FADE = "{opacity:0},{opacity:1,duration:0.6,ease:'power2.out'}"
OUT = "{opacity:0,duration:0.35,ease:'power3.in'}"


def big_month(p, filled):
    html, css, pos = grid(p, 150, 300, 222, 128, 10, 26, 21, G)
    dl = ring(f"{p}dl", *pos[(12, 18)], 222, 128, "접수 마감 18:00")
    return html + dl, css, pos


# ── 1 훅 (12초): 빈 달력 → 7칸이 차례로 차오름
html, css, pos = big_month("k", False)
body = (f'<div id="k-ttl" data-hold style="position:absolute;left:150px;top:110px;font-size:64px;font-weight:700;letter-spacing:-.03em">4주 동안 7번 확인하고, 3번 말했다.</div>'
        + html + f'<div id="k-ft" style="position:absolute;left:150px;top:1000px;font-size:28px;color:{SUB}">공고 레이더 · 가상 사용자 A의 한 달 (데모 실행 기록)</div>')
js = ("gsap.set(['.kfill','#kdl','#k-ttl','#k-ft'],{opacity:0});\n"
      + "".join(f"tl.fromTo('#kf{key(md)}',{{opacity:0,scale:0.92}},{{opacity:1,scale:1,duration:0.45,ease:'back.out(1.6)'}},{1.4 + i * 0.85:.2f});\n" for i, (md, _, _) in enumerate(EV))
      + f"tl.fromTo('#kdl',{FADE},7.9);\ntl.fromTo('#k-ttl',{IN},0.3);\ntl.fromTo('#k-ft',{FADE},9.4);\n")
(COMP / "c-hook.html").write_text(comp("c-hook", css, body, js), encoding="utf-8")

# ── 2 소개 (12초)
html, css, pos = grid("i", 1000, 250, 104, 112, 8, 20, 15, G)
body = (f'<div id="i-ti" style="position:absolute;left:150px;top:240px;font-size:128px;font-weight:700;letter-spacing:-.05em">공고 레이더</div>'
        f'<div id="i-le" style="position:absolute;left:150px;top:420px;font-size:42px;color:{SUB};line-height:1.45">공모전 공고를 대신 읽고,<br>꼭 필요할 때만 말하는 에이전트.</div>'
        f'<div id="i-us" data-hold style="position:absolute;left:150px;top:620px;width:600px;background:{G};border-radius:22px;padding:28px 34px">'
        f'<div style="font-size:28px;font-weight:700;margin-bottom:10px">가상 사용자 A</div>'
        + "".join(f'<div style="display:flex;font-size:27px;padding:7px 0"><span style="width:150px;color:{SUB}">{k}</span><span>{v}</span></div>'
                  for k, v in [("생활", "평일 근무 직장인"), ("참가 방식", "혼자(1인)만"), ("언어", "한국어"), ("현장", "서울, 온라인")])
        + '</div><div id="i-cal" style="position:absolute;inset:0;opacity:.6">' + html.replace('class="ifill', 'style="display:none" class="ifill') + "</div>")
js = ("gsap.set(['#i-ti','#i-le','#i-us','#i-cal'],{opacity:0});\n"
      f"tl.fromTo('#i-cal',{{opacity:0}},{{opacity:0.6,duration:0.8}},0.2);\ntl.fromTo('#i-ti',{IN},0.5);\ntl.fromTo('#i-le',{IN},1.3);\ntl.fromTo('#i-us',{IN},3.0);\n")
(COMP / "c-intro.html").write_text(comp("c-intro", css, body, js), encoding="utf-8")

# ── 3 하루씩 (106초): 달력 하나가 계속 이어진다
CW, CH = 122, 148
html, css, pos = grid("d", 110, 200, CW, CH, 8, 24, 18, G)
P = 'position:absolute;left:1090px;top:150px;width:720px'
DOC = f'background:#fff;border-radius:20px;padding:26px 30px;font-size:22px;color:{SUB};box-shadow:0 1px 3px rgba(0,0,0,.05),0 16px 40px rgba(0,0,0,.1)'
NOTI = f'background:#fff;border-radius:22px;padding:22px 26px;font-size:27px;line-height:1.5;box-shadow:0 1px 3px rgba(0,0,0,.05),0 16px 40px rgba(0,0,0,.12)'
WHY = f'font-size:29px;line-height:1.5;padding-left:20px;border-left:3px solid #E5E5EA'
Q = 'font-size:31px;line-height:1.55'
QS = f'<small style="display:block;font-size:23px;color:{SUB};margin-top:8px">'
NB = f'<b style="display:block;font-size:22px;color:{SUB};margin-bottom:4px">공고 레이더</b>'


def pan(n, date, verdict, vcol, parts):
    """parts: [(id, html, top)]"""
    s = (f'<div id="p{n}" data-hold style="{P}"><div style="font-size:30px;color:{SUB}">{date}</div>'
         f'<div style="font-size:104px;font-weight:700;letter-spacing:-.045em;line-height:1.05;margin-top:8px;color:{vcol}">{verdict}</div>')
    for pid, inner, top in parts:
        s += f'<div id="{pid}" style="position:absolute;left:0;top:{top}px;width:720px">{inner}</div>'
    return s + "</div>"


panels = [
    pan(1, "11월 20일 금요일 · 공식 공고", "침묵", INK, [
        ("p1a", f'<div style="{DOC}">2026 서울 야간경제 활성화 해커톤<p style="font-size:28px;line-height:1.6;color:#8E8E93;margin-top:10px">참가 대상은 … 대학생과 직장인 등 누구나 참여할 수 있다. '
                f'<span style="color:{INK};background:linear-gradient(transparent 52%,#CFE3FA 52%)">개발자 1명 이상을 포함한 5명 내외의 팀을 구성해 신청하면 된다.</span></p></div>', 190),
        ("p1b", f'<div style="{WHY}">혼자 나갈 수 없는 대회 → 알림 0건, 파일 0개</div>', 470)]),
    pan(2, "11월 28일 토요일 · 목록 사이트", "보류", SUB, [
        ("p2a", f'<div style="{DOC}">목록에 보이는 전부<p style="font-size:30px;color:{INK};margin-top:10px">FLIP 48 충주 해커톤 &nbsp;|&nbsp; 접수중</p></div>', 190),
        ("p2b", f'<div style="{Q}">“목록 사이트에 제목과 \'접수중\' 표시만 있어서 원문으로 참가 조건을 확인할 수 없습니다.”{QS}에이전트 답변 (실제 출력) · 추측하지 않고 원문을 기다림</small></div>', 360)]),
    pan(3, "11월 30일 월요일 · 공식 공고", "알림", BLUE, [
        ("p3a", f'<div style="{NOTI}">{NB}참가 가능한 새 공모전: 2026 국가시범도시 AI 아이디어·기술 공모전 Track 01 국민 AI 아이디어(개인 참가 가능, 홈페이지 제출). 접수 마감 2026-12-14 18:00, 시상 240만원.</div>', 190),
        ("p3b", f'<div style="background:{G};border-radius:20px;padding:20px 24px;font-size:26px;font-weight:700">캘린더 파일(.ics)로 내보낼까요?'
                f'<div style="display:flex;gap:12px;margin-top:14px"><span style="flex:1;text-align:center;padding:14px 0;border-radius:14px;font-size:24px;background:#fff;color:#C7C7CC">승인</span>'
                f'<span style="flex:1;position:relative;text-align:center;padding:14px 0;border-radius:14px;font-size:24px;background:#fff;color:{BLUE}">거절'
                f'<span id="p3press" style="position:absolute;inset:0;border-radius:14px;background:{INK};color:#fff;padding:14px 0">거절</span></span></div></div>', 450),
        ("p3c", f'<div style="{Q}">“캘린더 일정 파일(.ics)은 승인을 거절하셔서 만들지 않았고, 다시 요청하지 않겠습니다.”{QS}에이전트 답변 (실제 출력) · 데모의 승인 답은 자동 응답</small></div>', 640)]),
    pan(4, "12월 1일 화요일 · 모음 사이트 게시글", "침묵", INK, [
        ("p4a", f'<div style="{DOC}">국토부 시범도시 AI 공모전(국민 아이디어 부문)<p style="font-size:27px;line-height:1.6;color:#8E8E93;margin-top:10px">접수 기간: 2026.11.16 ~ 2026.12.14 18:00 · 상금: 아이디어 부문 총 240만원</p></div>', 190),
        ("p4b", f'<div style="{WHY}">11월 30일에 본 대회와 같음, 새 정보 없음 → 출처만 추가</div>', 400)]),
    pan(5, "12월 2일 수요일 · 공식 공고 변경", "정정", BLUE, [
        ("p5a", f'<div style="font-size:54px;font-weight:700;letter-spacing:-.03em"><span id="p5old" style="color:{FAINT};font-weight:400;text-decoration:line-through;text-decoration-thickness:3px">12/14 18:00</span> → 12/18 18:00</div>', 190),
        ("p5b", f'<div style="{NOTI}">{NB}[정정] 국가시범도시 AI 공모전 Track 01 국민 AI 아이디어: 공식 공고 기준 접수 마감이 12/14 18:00 → 12/18 18:00으로 바뀌었습니다. (시상 240만원 변동 없음)</div>', 290),
        ("p5c", f'<div style="{WHY}">브리프·일정표도 고침. 캘린더는 거절 이력이 있어 다시 묻지 않음</div>', 560)]),
    pan(6, "12월 16일 수요일 · 예약 점검", "리마인드", BLUE, [
        ("p6a", f'<div style="{NOTI}">{NB}[마감 임박] \'국민 AI 아이디어\' 접수 마감이 2026-12-18(금) 18:00입니다(약 2일 남음). 아직 제출 전으로 기록되어 있습니다. 개인 참가 가능, 아이디어 제안서 홈페이지 제출입니다.</div>', 190),
        ("p6b", f'<div style="{WHY}">마감 72시간 이내 · 미제출 · 리마인드 미발송 → 1회</div>', 500)]),
    pan(7, "12월 17일 목요일 · 예약 점검", "침묵", INK, [
        ("p7a", f'<div style="{Q}">“이번 점검에서는 아무것도 하지 않았습니다.”{QS}에이전트 답변 (실제 출력)</small></div>', 190),
        ("p7b", f'<div style="{WHY}">리마인드는 이미 보냄 → 같은 말을 두 번 하지 않음</div>', 330)]),
]
x14, y14 = pos[(12, 14)]
x18, _ = pos[(12, 18)]
x17, y17 = pos[(12, 17)]
sx, sy = pos[(11, 20)]
extra = (f'<div id="dzone" data-layout-allow-overlap style="position:absolute;left:{x17}px;top:{y17}px;width:{CW}px;height:{CH}px;border-radius:18px;background:#E8F1FC"></div>'
         f'<div id="dghost" data-layout-allow-overlap style="position:absolute;left:{x14}px;top:{y14}px;width:{CW}px;height:{CH}px;border-radius:18px;box-shadow:inset 0 0 0 2px #D1D1D6">'
         f'<span style="position:absolute;left:14px;bottom:12px;font-size:18px;color:{SUB}">옛 마감</span></div>'
         + ring("ddl", x14, y14, CW, CH, "마감 18:00")
         + f'<div id="dsel" data-layout-allow-overlap style="position:absolute;left:{sx - 7}px;top:{sy - 7}px;width:{CW + 14}px;height:{CH + 14}px;border-radius:22px;box-shadow:inset 0 0 0 4px {INK}"></div>')
# 날짜별 시작 시각(장면 안 기준)
T = [0, 14, 28, 48, 60, 77, 91]
body = html.replace('<div id="dzone"', '') + extra + "".join(panels)
# dzone을 칸 위·채움 아래에 두기 위해 순서: grid(cell→fill) 뒤에 zone. 17일 채움은 zone 이후 그려야 하므로 z-index로 정리
css += "#dzone{z-index:0}.dcell{z-index:0}.dfill{z-index:2}#dghost,#ddl{z-index:3}#dsel{z-index:4}"
js = "gsap.set(['.dfill','#dzone','#dghost','#ddl','#dsel','#p1','#p2','#p3','#p4','#p5','#p6','#p7'],{opacity:0});\n"
js += "gsap.set(['#p1a','#p1b','#p2a','#p2b','#p3a','#p3b','#p3c','#p3press','#p4a','#p4b','#p5a','#p5b','#p5c','#p6a','#p6b','#p7a','#p7b'],{opacity:0});\n"
js += f"tl.fromTo('#dsel',{FADE},0.2);\n"
for i, ((md, _, _), t) in enumerate(zip(EV, T)):
    n = i + 1
    x, y = pos[md]
    if i:
        js += f"tl.to('#dsel',{{x:{x - sx},y:{y - sy},duration:0.7,ease:'power3.inOut'}},{t});\n"
    js += f"tl.fromTo('#df{key(md)}',{{opacity:0,scale:0.9}},{{opacity:1,scale:1,duration:0.5,ease:'back.out(1.6)'}},{t + 0.8});\n"
    js += f"tl.fromTo('#p{n}',{IN},{t + 1.0});\n"
    end = (T[i + 1] if i + 1 < len(T) else None)
    if end is not None:
        js += f"tl.to('#p{n}',{OUT},{end - 0.5});\n"
steps = {1: [("p1a", 2.0), ("p1b", 4.5)], 2: [("p2a", 2.0), ("p2b", 4.5)],
         3: [("p3a", 1.8), ("p3b", 6.0), ("p3c", 10.5)], 4: [("p4a", 2.0), ("p4b", 4.5)],
         5: [("p5a", 1.8), ("p5b", 5.0), ("p5c", 9.0)], 6: [("p6a", 1.8), ("p6b", 6.5)], 7: [("p7a", 1.8), ("p7b", 4.0)]}
for n, lst in steps.items():
    for pid, dt in lst:
        js += f"tl.fromTo('#{pid}',{IN},{T[n - 1] + dt});\n"
js += f"tl.fromTo('#ddl',{FADE},{T[2] + 3.5});\n"                                   # 11/30: 마감 12/14 표시
js += f"tl.fromTo('#p3press',{{opacity:0}},{{opacity:1,duration:0.2}},{T[2] + 8.5});\n"  # 거절 누름
js += f"tl.fromTo('#dghost',{FADE},{T[4] + 3.2});\n"
js += f"tl.to('#ddl',{{x:{x18 - x14},duration:1.1,ease:'power3.inOut'}},{T[4] + 3.2});\n"  # 12/2: 마감 칸 이동
js += f"tl.fromTo('#dzone',{FADE},{T[5] + 1.2});\n"
(COMP / "c-days.html").write_text(comp("c-days", css, body, js), encoding="utf-8")

# ── 3b 개인화 (16초): 같은 공고, 조건만 다른 두 사용자
COL = f'position:absolute;top:330px;width:780px;background:#fff;border-radius:24px;padding:34px 38px;box-shadow:0 1px 3px rgba(0,0,0,.05),0 16px 40px rgba(0,0,0,.08)'
body = (f'<div style="position:absolute;inset:0;background:{G}"></div>'
        f'<div id="q-t" style="position:absolute;left:0;right:0;top:110px;text-align:center;font-size:64px;font-weight:700;letter-spacing:-.03em">조건이 바뀌면, 판단도 바뀐다.'
        f'<span style="display:block;font-size:30px;font-weight:400;color:{SUB};margin-top:16px;letter-spacing:-.01em">같은 공고 · 2026 서울 야간경제 활성화 해커톤 (팀 필수)</span></div>'
        f'<div id="q-a" data-hold style="{COL};left:150px"><div style="font-size:28px;color:{SUB}">사용자 A · 혼자(1인)만</div>'
        f'<div style="font-size:96px;font-weight:700;letter-spacing:-.045em;margin:6px 0 18px">침묵</div>'
        f'<div style="font-size:29px;line-height:1.5">팀 필수 → 알림 0건, 파일 0개</div></div>'
        f'<div id="q-b" data-hold style="{COL};left:990px"><div style="font-size:28px;color:{SUB}">사용자 B · 팀 구성 가능</div>'
        f'<div style="font-size:96px;font-weight:700;letter-spacing:-.045em;margin:6px 0 18px;color:{BLUE}">알림</div>'
        f'<div style="font-size:26px;line-height:1.5">“[새 공모전] 2026 서울 야간경제 활성화 해커톤 — 참가 조건에 맞습니다. … 개발자 1명 이상을 포함한 5명 내외 팀으로 신청합니다. 접수·예선 마감은 12/7입니다.”'
        f'<small style="display:block;font-size:23px;color:{SUB};margin-top:8px">에이전트 알림 (실제 출력, 프로필 B 평가 실행)</small></div></div>'
        f'<div id="q-f" data-hold style="position:absolute;left:150px;right:150px;top:900px;text-align:center;font-size:28px;color:{SUB}">'
        f'프로필 B로 16개 시나리오를 다시 돌리면 예상한 3건만 달라짐 · 1건(S13)은 예상 밖 보류 — evals/results.md</div>')
js = ("gsap.set(['#q-t','#q-a','#q-b','#q-f'],{opacity:0});" + chr(10)
      + f"tl.fromTo('#q-t',{IN},0.3);tl.fromTo('#q-a',{IN},2.0);tl.fromTo('#q-b',{IN},4.5);tl.fromTo('#q-f',{FADE},9.5);" + chr(10))
(COMP / "c-persona.html").write_text(comp("c-persona", "", body, js), encoding="utf-8")

# ── 4 구조 (16초)
BOX = f'flex:1;background:#fff;border-radius:24px;padding:36px;box-shadow:0 1px 3px rgba(0,0,0,.05),0 16px 40px rgba(0,0,0,.07)'
boxes = [("LangChain Deep Agents", "원문 읽기", "공고와 이전 기록을 읽고<br>근거 문장과 조건을 뽑음"),
         ("rules.py", "결정", "알림 · 침묵 · 보류 · 정정<br>같은 입력이면 같은 결과"),
         ("승인 게이트", "밖으로 나가는 일", "캘린더 파일(.ics)은<br>사용자 승인 뒤에만")]
body = (f'<div style="position:absolute;inset:0;background:{G}"></div>'
        f'<div id="h-t" style="position:absolute;left:0;right:0;top:200px;text-align:center;font-size:68px;font-weight:700;letter-spacing:-.03em">읽는 건 에이전트, 정하는 건 코드.</div>'
        f'<div style="position:absolute;left:160px;right:160px;top:440px;display:flex;gap:20px;align-items:stretch">'
        + f'<div id="h-a1" style="align-self:center;font-size:44px;color:{FAINT}">→</div>'.join(
            f'<div id="h-b{i}" data-hold style="{BOX}"><small style="display:block;font-size:26px;color:{SUB}">{a}</small>'
            f'<b style="display:block;font-size:46px;margin:10px 0 14px;letter-spacing:-.03em">{b}</b><span style="font-size:27px;line-height:1.55;color:#3A3A3C">{c}</span></div>'
            for i, (a, b, c) in enumerate(boxes)).replace('id="h-a1"', 'class="harr"')
        + "</div>")
js = ("gsap.set(['#h-t','#h-b0','#h-b1','#h-b2','.harr'],{opacity:0});\n"
      f"tl.fromTo('#h-t',{IN},0.3);\ntl.fromTo('#h-b0',{IN},1.6);\ntl.fromTo('.harr',{FADE},3.4);\ntl.fromTo('#h-b1',{IN},3.8);\ntl.fromTo('#h-b2',{IN},6.2);\n")
(COMP / "c-how.html").write_text(comp("c-how", "", body, js), encoding="utf-8")

# ── 5 수치 (18초)
stats = [(200, "165/165", "조건 추출 필드 정확도<br>개발 8건 × 3회"), (820, "63/63", "hold-out 3건 × 3회<br>라벨 실행 전 고정"),
         (1340, "16/16", "시나리오 pass^3<br>16건을 3회 모두 통과")]
body = ('<div style="position:absolute;inset:0;background:#000"></div>'
        '<div id="n-h" style="position:absolute;left:200px;top:130px;color:#F5F5F7;font-size:58px;font-weight:700;letter-spacing:-.03em">평가 — Opus 5.5'
        '<span style="display:block;font-size:28px;font-weight:400;color:#A1A1A6;margin-top:14px;letter-spacing:0">라벨은 코드·실행 전에 고정 · evals/results.md</span></div>'
        + "".join(f'<div id="n-s{i}" style="position:absolute;left:{x}px;top:400px;color:#F5F5F7"><b style="display:block;font-size:128px;font-weight:700;letter-spacing:-.045em;line-height:1">{v}</b>'
                  f'<span style="display:block;font-size:30px;color:#A1A1A6;margin-top:18px;line-height:1.4">{t}</span></div>' for i, (x, v, t) in enumerate(stats))
        + '<div id="n-f" data-hold style="position:absolute;left:200px;top:840px;font-size:28px;color:#A1A1A6;line-height:1.6">공고 속 지시문 주입 3/3 따르지 않음 · 이벤트 평균 $0.16~0.18, 약 13~14초<br>'
          '한계: 프로필 B 시나리오 S13에서 예상 밖 실패 1건 — 고치지 않고 기록</div>')
js = ("gsap.set(['#n-h','#n-s0','#n-s1','#n-s2','#n-f'],{opacity:0});\n"
      f"tl.fromTo('#n-h',{IN},0.3);\ntl.fromTo('#n-s0',{IN},1.6);\ntl.fromTo('#n-s1',{IN},3.4);\ntl.fromTo('#n-s2',{IN},5.2);\ntl.fromTo('#n-f',{IN},7.6);\n")
(COMP / "c-numbers.html").write_text(comp("c-numbers", "", body, js), encoding="utf-8")

# ── 6 엔딩 (11초)
html, css, pos = big_month("e", True)
body = (f'<div id="e-t" data-hold style="position:absolute;left:150px;top:110px;font-size:64px;font-weight:700;letter-spacing:-.03em">말을 아끼는 비서, 공고 레이더.</div>'
        + f'<div id="e-cal" style="position:absolute;inset:0">{html}</div>'
        + f'<div id="e-f" style="position:absolute;left:150px;top:990px;font-size:24px;color:{SUB}">11/28·12/1·12/2 공고는 시험용 변형 공고 · 11/20·11/30 공고는 실제 공고 원문 · LangChain Personal Agent Hackathon 출품작</div>')
js = ("gsap.set(['#e-t','#e-cal','#e-f'],{opacity:0});\n"
      f"tl.fromTo('#e-cal',{FADE},0.2);\ntl.fromTo('#e-t',{IN},1.0);\ntl.fromTo('#e-f',{FADE},2.2);\n")
(COMP / "c-end.html").write_text(comp("c-end", css, body, js), encoding="utf-8")

# ── 루트
SC = [("c-hook", 0, 12), ("c-intro", 12, 10), ("c-days", 22, 102), ("c-persona", 124, 16), ("c-how", 140, 14), ("c-numbers", 154, 16), ("c-end", 170, 8)]
hosts = "\n".join(f'      <div id="h-{c}" data-composition-id="{c}" data-composition-src="compositions/{c}.html" data-start="{s}" data-duration="{d}" '
                  f'data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>' for c, s, d in SC)
(ROOT / "index.html").write_text(f'''<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: #fff; }}
      #root {{ width: 100%; height: 100%; }}
      #ground {{ position: absolute; inset: 0; background: #fff; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="178" data-width="1920" data-height="1080">
      <div id="ground"></div>
{hosts}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
''', encoding="utf-8")
print("ok")
