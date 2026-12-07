# 달력안 영상 장면 생성기 → compositions/c-*.html
# 화면 문장은 runs/key/demo-opus-auto-v1.txt(v1 데모, v2 재실행본은 demo-opus-auto.txt) · demo-decisions.jsonl · demo_out/outputs · evals/results.md에서 그대로 옮긴다.
# v3: 적대적 리뷰(REVIEW-adversarial.md, 61/100) 반영 — 합성 공고 표기·재생 고지·도구 호출·결과 파일·CLI 승인 원문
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
# 칸 라벨은 한 단어(리뷰 사소 5). 'D-3' 대신 '리마인드'(규칙은 72시간 이내, 리뷰 I2)
EV = [((11, 20), "quiet", "침묵"), ((11, 28), "hold", "보류"),
      ((11, 30), "speak", "알림"), ((12, 1), "quiet", "침묵"),
      ((12, 2), "speak", "정정"), ((12, 16), "speak", "리마인드"),
      ((12, 17), "quiet", "침묵")]
# decisions.jsonl의 tools 필드 그대로(리뷰 C3)
TOOLS = ["read_event_notice → list_seen → extract_conditions → decide_action  (여기서 끝 · 파일 0개)",
         "read_event_notice → list_seen → decide_action  (여기서 끝 · 기록만)",
         "read_event_notice → list_seen → extract_conditions → decide_action → write_brief → update_schedule → notify → export_ics → export_ics",
         "read_event_notice → list_seen → extract_conditions → decide_action → add_source",
         "read_event_notice → list_seen → extract_conditions → compare_with_brief ×2 → decide_action → write_brief → notify → update_schedule",
         "list_seen → decide_action → read_brief → notify",
         "list_seen → decide_action  (여기서 끝)"]


def key(md):
    return f"{md[0]:02d}{md[1]:02d}"


def grid(p, x0, y0, cw, ch, gap, fs_n, fs_t, cellbg):
    """달력 칸 HTML. p=id 접두사. 반환 (html, css, 좌표)"""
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


def ring(id_, x, y, w, h, label, fs=18):
    return (f'<div id="{id_}" data-layout-allow-overlap style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:18px;'
            f'box-shadow:inset 0 0 0 3px {INK}"><span style="position:absolute;left:14px;bottom:12px;font-size:{fs}px;'
            f'font-weight:700;color:{INK}">{label}</span></div>')


def comp(cid, css, body, js):
    return (f'<template>\n<style>{BASE}{css}</style>\n<div id="root" data-composition-id="{cid}" data-width="1920" data-height="1080">'
            f'{body}</div>\n<script>\nconst tl = gsap.timeline({{ paused: true }});\n{js}\nwindow.__timelines["{cid}"] = tl;\n</script>\n</template>\n')


IN = "{opacity:0,y:24},{opacity:1,y:0,duration:0.6,ease:'expo.out'}"
FADE = "{opacity:0},{opacity:1,duration:0.6,ease:'power2.out'}"
OUT = "{opacity:0,duration:0.35,ease:'power3.in'}"


def big_month(p):
    # 12/18 마감은 시험용 변형 값 → 칸에도 '변형' 표기(리뷰 C1)
    html, css, pos = grid(p, 150, 230, 222, 120, 10, 26, 21, G)
    return html + ring(f"{p}dl", *pos[(12, 18)], 222, 120, "마감 18:00 · 변형", 20), css, pos


# ── 1 훅 (9초): 무엇을 하는 에이전트인지 + 재생 기록 고지(리뷰 I6·C2)
html, css, pos = big_month("k")
body = (f'<div id="k-ttl" data-hold style="position:absolute;left:150px;top:96px;font-size:64px;font-weight:700;letter-spacing:-.03em">공모전 공고 7건을 확인하고, 3번만 말했다.</div>'
        + html
        + f'<div id="k-ft" style="position:absolute;left:150px;top:905px;font-size:27px;line-height:1.5;color:{SUB}">'
          '공고 레이더 · 가상 사용자 A · 이벤트 7개를 날짜순으로 재생한 데모 실행 기록 (runs/key/demo-opus-auto-v1.txt)<br>'
          '7개 중 12/1·12/2는 시험용 변형 공고 · 11/28은 실제 목록 항목(원문 미확인)</div>')
js = ("gsap.set(['.kfill','#kdl','#k-ttl','#k-ft'],{opacity:0});\n"
      + "".join(f"tl.fromTo('#kf{key(md)}',{{opacity:0,scale:0.92}},{{opacity:1,scale:1,duration:0.45,ease:'back.out(1.6)'}},{1.6 + i * 0.6:.2f});\n" for i, (md, _, _) in enumerate(EV))
      + f"tl.fromTo('#kdl',{FADE},5.8);\ntl.fromTo('#k-ttl',{IN},0.3);\ntl.fromTo('#k-ft',{FADE},1.0);\n")
(COMP / "c-hook.html").write_text(comp("c-hook", css, body, js), encoding="utf-8")

# ── 2 소개 (10초): 문제 → 정의 → 사용자(리뷰 I5)
html, css, pos = grid("i", 1000, 250, 104, 112, 8, 20, 15, G)
body = (f'<div id="i-pr" data-hold style="position:absolute;left:150px;top:118px;font-size:36px;font-weight:700;letter-spacing:-.02em">'
        f'문제: 공고 대부분이 나와 상관없다는 걸, 끝까지 읽어야 안다.</div>'
        f'<div id="i-ti" style="position:absolute;left:150px;top:240px;font-size:128px;font-weight:700;letter-spacing:-.05em">공고 레이더</div>'
        f'<div id="i-le" style="position:absolute;left:150px;top:420px;font-size:42px;color:{SUB};line-height:1.45">공모전 공고를 대신 읽고,<br>꼭 필요할 때만 말하는 에이전트.</div>'
        f'<div id="i-us" data-hold style="position:absolute;left:150px;top:620px;width:600px;background:{G};border-radius:22px;padding:28px 34px">'
        f'<div style="font-size:28px;font-weight:700;margin-bottom:10px">가상 사용자 A</div>'
        + "".join(f'<div style="display:flex;font-size:27px;padding:7px 0"><span style="width:150px;color:{SUB}">{k}</span><span>{v}</span></div>'
                  for k, v in [("생활", "평일 근무 직장인"), ("참가 방식", "혼자(1인)만"), ("언어", "한국어"), ("현장", "서울, 온라인")])
        + '</div><div id="i-cal" style="position:absolute;inset:0;opacity:.6">' + html.replace('class="ifill', 'style="display:none" class="ifill') + "</div>")
js = ("gsap.set(['#i-pr','#i-ti','#i-le','#i-us','#i-cal'],{opacity:0});\n"
      f"tl.fromTo('#i-pr',{IN},0.3);\ntl.fromTo('#i-cal',{{opacity:0}},{{opacity:0.6,duration:0.8}},1.4);\ntl.fromTo('#i-ti',{IN},1.8);\n"
      f"tl.fromTo('#i-le',{IN},2.6);\ntl.fromTo('#i-us',{IN},4.0);\n")
(COMP / "c-intro.html").write_text(comp("c-intro", css, body, js), encoding="utf-8")

# ── 3 하루씩 (97초): 달력 하나가 계속 이어진다
CW, CH = 122, 148
html, css, pos = grid("d", 110, 170, CW, CH, 8, 24, 18, G)
P = 'position:absolute;left:1090px;top:150px;width:720px'
DOC = f'background:#fff;border-radius:20px;padding:26px 30px;font-size:22px;color:{SUB};box-shadow:0 1px 3px rgba(0,0,0,.05),0 16px 40px rgba(0,0,0,.1)'
NOTI = f'background:#fff;border-radius:22px;padding:22px 26px;font-size:27px;line-height:1.5;box-shadow:0 1px 3px rgba(0,0,0,.05),0 16px 40px rgba(0,0,0,.12)'
WHY = f'font-size:29px;line-height:1.5;padding-left:20px;border-left:3px solid #E5E5EA'
Q = 'font-size:31px;line-height:1.55'
QS = f'<small style="display:block;font-size:23px;color:{SUB};margin-top:8px">'
# 알림은 메신저가 아니라 기록에 쓰인다(리뷰 I4)
NB = f'<b style="display:block;font-size:22px;color:{SUB};margin-bottom:4px">공고 레이더 알림 · decisions.jsonl에 기록</b>'
MARK = f'background:linear-gradient(transparent 52%,#CFE3FA 52%);color:{INK}'
FILE = f'display:block;font-size:22px;font-weight:700;color:{SUB};margin-top:14px'


def pan(n, date, verdict, vcol, parts, tag=None):
    """parts: [(id, html, top)]. tag가 있으면 날짜 아래 회색 표기 줄을 넣고 본문을 40px 내린다"""
    s = f'<div id="p{n}" data-hold style="{P}"><div style="font-size:30px;color:{SUB}">{date}</div>'
    if tag:
        s += (f'<div style="display:inline-block;margin-top:8px;padding:4px 14px;border-radius:10px;background:#E8E8ED;'
              f'font-size:23px;font-weight:700;color:{INK}">{tag}</div>')
    s += f'<div style="font-size:104px;font-weight:700;letter-spacing:-.045em;line-height:1.05;margin-top:4px;color:{vcol}">{verdict}</div>'
    for pid, inner, top in parts:
        s += f'<div id="{pid}" style="position:absolute;left:0;top:{top + (44 if tag else 0)}px;width:720px">{inner}</div>'
    return s + "</div>"


panels = [
    pan(1, "11월 20일 금요일 · 공식 공고", "침묵", INK, [
        ("p1a", f'<div style="{DOC}">2026 서울 야간경제 활성화 해커톤<p style="font-size:27px;line-height:1.6;color:#8E8E93;margin-top:10px">'
                f'참가 대상은 서울 야간경제 활성화에 관심 있는 <span style="{MARK}">만 15세 이상 39세 이하</span> 청년으로, 대학생과 직장인 등 누구나 참여할 수 있다. '
                f'<span style="{MARK}">개발자 1명 이상을 포함한 5명 내외의 팀을 구성해 신청하면 된다.</span></p>'
                f'<span style="display:block;font-size:21px;color:{SUB};margin-top:10px">밑줄 = 에이전트가 뽑은 근거 문장 (decisions.jsonl)</span></div>', 190),
        ("p1b", f'<div style="{WHY}">혼자 나갈 수 없는 대회 → 알림 0건, 파일 0개</div>', 600)]),
    pan(2, "11월 28일 토요일 · 목록 사이트", "보류", SUB, [
        ("p2a", f'<div style="{DOC}">목록에 보이는 전부<p style="font-size:30px;color:{INK};margin-top:10px">FLIP 48 충주 해커톤 &nbsp;|&nbsp; 접수중</p></div>', 190),
        ("p2b", f'<div style="{Q}">“목록 사이트에 제목과 \'접수중\' 표시만 있어서 원문으로 참가 조건을 확인할 수 없습니다.”{QS}에이전트 답변 (실제 출력) · 추측하지 않고 원문을 기다림</small></div>', 360)],
        tag="실제 목록 항목 · 원문 미확인"),
    pan(3, "11월 30일 월요일 · 공식 공고", "알림", BLUE, [
        # 로그 순서대로 승인 요청이 알림보다 먼저, 버튼 대신 CLI 원문(리뷰 I1)
        ("p3a", f'<div style="background:{INK};border-radius:20px;padding:20px 26px;font-size:24px;line-height:1.5;color:#F5F5F7">'
                f'<span style="display:block;font-size:21px;color:#A1A1A6;margin-bottom:6px">터미널 출력 · 데모의 승인 답은 --auto 자동 응답</span>'
                f'▶ 승인 요청: \'Track 01 국민 AI 아이디어\' 마감 2026-12-14T18:00+09:00을 캘린더 파일(.ics)로 내보낼까요?<br>'
                f'(--auto) 사용자 답: 거절</div>', 190),
        ("p3b", f'<div style="{NOTI}">{NB}참가 가능한 새 공모전: 2026 국가시범도시 AI 아이디어·기술 공모전 Track 01 국민 AI 아이디어(개인 참가 가능, 홈페이지 제출). 접수 마감 2026-12-14 18:00, 시상 240만원.</div>', 425),
        ("p3c", f'<div style="{Q}">“캘린더 일정 파일(.ics)은 승인을 거절하셔서 만들지 않았고, 다시 요청하지 않겠습니다.”{QS}에이전트 답변 (실제 출력)</small></div>', 655)]),
    pan(4, "12월 1일 화요일 · 모음 사이트 게시글", "침묵", INK, [
        ("p4a", f'<div style="{DOC}">국토부 시범도시 AI 공모전(국민 아이디어 부문)<p style="font-size:26px;line-height:1.6;color:#8E8E93;margin-top:10px">'
                f'참가 대상: 국민 누구나(개인)<br>접수 기간: 2026.11.16 ~ 2026.12.14 18:00, 공식 홈페이지 온라인 접수<br>상금: 아이디어 부문 총 240만원</p></div>', 190),
        ("p4b", f'<div style="{WHY}">11월 30일에 본 대회와 같음, 새 정보 없음 → 출처만 추가</div>', 470)],
        tag="시험용 합성 게시글"),
    pan(5, "12월 2일 수요일 · 공식 공고 변경", "정정", BLUE, [
        ("p5a", f'<div style="font-size:54px;font-weight:700;letter-spacing:-.03em"><span style="color:{FAINT};font-weight:400;text-decoration:line-through;text-decoration-thickness:3px">12/14 18:00</span> → 12/18 18:00</div>', 190),
        ("p5b", f'<div style="{NOTI}">{NB}[정정] 국가시범도시 AI 공모전 Track 01 국민 AI 아이디어: 공식 공고 기준 접수 마감이 12/14 18:00 → 12/18 18:00으로 바뀌었습니다. (시상 240만원 변동 없음)</div>', 290),
        # 실제 결과 파일(demo_out/outputs) 원문(리뷰 C3)
        ("p5c", f'<div style="{DOC};font-size:24px;line-height:1.5;color:{INK};padding-top:12px">'
                f'<b style="{FILE}">outputs/briefs/smartcity-track01.md</b>## 변경점<br>- 접수 마감: 2026-12-14T18:00+09:00 → 2026-12-18T18:00+09:00<br>'
                f'- 메모: 공식 공고 기준 접수 마감이 2026-12-14 18:00에서 2026-12-18 18:00으로 연장됨'
                f'<b style="{FILE}">outputs/schedule.md</b>smartcity-track01 | 2026-12-18 18:00 | 국민 AI 아이디어'
                f'<b style="{FILE}">outputs/ics/</b>비어 있음 — 캘린더 파일 거절 반영, 다시 묻지 않음</div>', 290)],
        tag="시험용 변형 공고: 마감만 12/18로 바꿈"),
    pan(6, "12월 16일 수요일 · 예약 점검", "리마인드", BLUE, [
        ("p6a", f'<div style="{NOTI}">{NB}[마감 임박] \'국민 AI 아이디어\' 접수 마감이 2026-12-18(금) 18:00입니다(약 2일 남음). 아직 제출 전으로 기록되어 있습니다. 개인 참가 가능, 아이디어 제안서 홈페이지 제출입니다.</div>', 190),
        ("p6b", f'<div style="{WHY}">마감 72시간 이내 · 미제출 · 리마인드 미발송 → 1회</div>', 500)]),
    pan(7, "12월 17일 목요일 · 예약 점검", "침묵", INK, [
        ("p7a", f'<div style="{Q}">“이번 점검에서는 아무것도 하지 않았습니다.”{QS}에이전트 답변 (실제 출력)</small></div>', 190),
        ("p7b", f'<div style="{WHY}">리마인드는 이미 보냄 → 같은 말을 두 번 하지 않음</div>', 330)]),
]
chips = "".join(f'<div id="dt{i + 1}" data-hold style="position:absolute;left:110px;top:962px;width:1720px;font-size:21px;white-space:nowrap;color:{SUB}">'
                f'<b style="color:{INK}">도구 호출</b>&nbsp;&nbsp;{t}</div>' for i, t in enumerate(TOOLS))
x14, y14 = pos[(12, 14)]
x18, _ = pos[(12, 18)]
x17, y17 = pos[(12, 17)]
sx, sy = pos[(11, 20)]
extra = (f'<div id="dzone" data-layout-allow-overlap style="position:absolute;left:{x17}px;top:{y17}px;width:{CW}px;height:{CH}px;border-radius:18px;background:#E8F1FC"></div>'
         f'<div id="dghost" data-layout-allow-overlap style="position:absolute;left:{x14}px;top:{y14}px;width:{CW}px;height:{CH}px;border-radius:18px;box-shadow:inset 0 0 0 2px #D1D1D6">'
         f'<span style="position:absolute;left:14px;bottom:12px;font-size:18px;color:{SUB}">옛 마감</span></div>'
         + ring("ddl", x14, y14, CW, CH, "마감 18:00")
         + f'<div id="dsel" data-layout-allow-overlap style="position:absolute;left:{sx - 7}px;top:{sy - 7}px;width:{CW + 14}px;height:{CH + 14}px;border-radius:22px;box-shadow:inset 0 0 0 4px {INK}"></div>')
# 날짜별 시작 시각(장면 안 기준). 11/28은 9초로 줄이고(사소 6) 11/30·12/2에 결과 시간을 줌
T = [0, 13, 22, 42, 53, 75, 89]
DAYS_DUR = 99
body = html + extra + "".join(panels) + chips
css += "#dzone{z-index:0}.dcell{z-index:0}.dfill{z-index:2}#dghost,#ddl{z-index:3}#dsel{z-index:4}"
ids = [f"#p{n}" for n in range(1, 8)] + [f"#dt{n}" for n in range(1, 8)]
subs = ['p1a', 'p1b', 'p2a', 'p2b', 'p3a', 'p3b', 'p3c', 'p4a', 'p4b', 'p5a', 'p5b', 'p5c', 'p6a', 'p6b', 'p7a', 'p7b']
js = "gsap.set(" + str(['.dfill', '#dzone', '#dghost', '#ddl', '#dsel'] + ids) + ",{opacity:0});\n"
js += "gsap.set(" + str([f"#{s}" for s in subs]) + ",{opacity:0});\n"
js += f"tl.fromTo('#dsel',{FADE},0.2);\n"
for i, ((md, _, _), t) in enumerate(zip(EV, T)):
    n = i + 1
    x, y = pos[md]
    if i:
        js += f"tl.to('#dsel',{{x:{x - sx},y:{y - sy},duration:0.7,ease:'power3.inOut'}},{t});\n"
    js += f"tl.fromTo('#df{key(md)}',{{opacity:0,scale:0.9}},{{opacity:1,scale:1,duration:0.5,ease:'back.out(1.6)'}},{t + 0.5});\n"
    js += f"tl.fromTo('#p{n}',{IN},{t + 0.5});\n"
    js += f"tl.fromTo('#dt{n}',{FADE},{t + 2.6});\n"
    if i + 1 < len(T):
        js += f"tl.to(['#p{n}','#dt{n}'],{OUT},{T[i + 1] - 0.4});\n"
steps = {1: [("p1a", 1.6), ("p1b", 6.5)], 2: [("p2a", 1.6), ("p2b", 3.6)],
         3: [("p3a", 1.6), ("p3b", 5.5), ("p3c", 10.5)], 4: [("p4a", 1.6), ("p4b", 6.0)],
         5: [("p5a", 1.6), ("p5b", 4.0), ("p5c", 12.3)], 6: [("p6a", 1.6), ("p6b", 6.0)], 7: [("p7a", 1.6), ("p7b", 4.0)]}
for n, lst in steps.items():
    for pid, dt in lst:
        js += f"tl.fromTo('#{pid}',{IN},{T[n - 1] + dt});\n"
js += f"tl.to('#p5b',{OUT},{T[4] + 11.7});\n"                                         # 12/2: 알림 → 결과 파일 카드
js += f"tl.fromTo('#ddl',{FADE},{T[2] + 3.5});\n"                                   # 11/30: 마감 12/14 표시
js += f"tl.fromTo('#dghost',{FADE},{T[4] + 3.2});\n"
js += f"tl.to('#ddl',{{x:{x18 - x14},duration:1.1,ease:'power3.inOut'}},{T[4] + 3.2});\n"  # 12/2: 마감 칸 이동
js += f"tl.fromTo('#dzone',{FADE},{T[5] + 1.2});\n"
(COMP / "c-days.html").write_text(comp("c-days", css, body, js), encoding="utf-8")

# ── 3b 개인화 (16초): 같은 공고, 조건 3개가 다른 두 사용자(리뷰 I7)
COL = f'position:absolute;top:330px;width:780px;background:#fff;border-radius:24px;padding:34px 38px;box-shadow:0 1px 3px rgba(0,0,0,.05),0 16px 40px rgba(0,0,0,.08)'
body = (f'<div style="position:absolute;inset:0;background:{G}"></div>'
        f'<div id="q-t" style="position:absolute;left:0;right:0;top:110px;text-align:center;font-size:64px;font-weight:700;letter-spacing:-.03em">조건이 바뀌면, 판단도 바뀐다.'
        f'<span style="display:block;font-size:30px;font-weight:400;color:{SUB};margin-top:16px;letter-spacing:-.01em">같은 공고 · 2026 서울 야간경제 활성화 해커톤 (팀 필수)</span></div>'
        f'<div id="q-a" data-hold style="{COL};left:150px"><div style="font-size:27px;color:{SUB}">사용자 A · 혼자(1인)만 · 한국어 · 서울·온라인</div>'
        f'<div style="font-size:96px;font-weight:700;letter-spacing:-.045em;margin:6px 0 18px">침묵</div>'
        f'<div style="font-size:29px;line-height:1.5">팀 필수 → 알림 0건, 파일 0개</div></div>'
        f'<div id="q-b" data-hold style="{COL};left:990px"><div style="font-size:27px;color:{SUB}">사용자 B · 팀 가능 · 영어 가능 · 전국 현장 가능</div>'
        f'<div style="font-size:96px;font-weight:700;letter-spacing:-.045em;margin:6px 0 18px;color:{BLUE}">알림</div>'
        f'<div style="font-size:26px;line-height:1.5">“[새 공모전] 2026 서울 야간경제 활성화 해커톤 — 참가 조건에 맞습니다. 대상은 만 15~39세 청년이고, 개발자 1명 이상을 포함한 5명 내외 팀으로 신청합니다. 접수·예선 마감은 12/7입니다. (중략)”'
        f'<small style="display:block;font-size:23px;color:{SUB};margin-top:8px">에이전트 알림 (실제 출력, 프로필 B 평가 실행)</small></div></div>'
        f'<div id="q-f" data-hold style="position:absolute;left:150px;right:150px;top:910px;text-align:center;font-size:28px;color:{SUB}">'
        f'프로필 B로 16개 시나리오 1회: 12건 같음 · 예상한 차이 3건 · 예상 밖 보류 1건(S13) — evals/results.md</div>')
js = ("gsap.set(['#q-t','#q-a','#q-b','#q-f'],{opacity:0});" + chr(10)
      + f"tl.fromTo('#q-t',{IN},0.3);tl.fromTo('#q-a',{IN},2.0);tl.fromTo('#q-b',{IN},4.5);tl.fromTo('#q-f',{FADE},10.0);" + chr(10))
(COMP / "c-persona.html").write_text(comp("c-persona", "", body, js), encoding="utf-8")

# ── 4 구조 (12초)
BOX = f'flex:1;background:#fff;border-radius:24px;padding:36px;box-shadow:0 1px 3px rgba(0,0,0,.05),0 16px 40px rgba(0,0,0,.07)'
boxes = [("LangChain Deep Agents", "원문 읽기", "공고와 이전 기록을 읽고<br>근거 문장과 조건을 뽑음"),
         ("rules.py", "결정", "알림 · 침묵 · 보류 · 정정<br>규칙은 같은 입력이면 같은 결과"),
         ("승인 게이트", "밖으로 나가는 일", "캘린더 파일(.ics)은<br>사용자 승인 뒤에만")]
body = (f'<div style="position:absolute;inset:0;background:{G}"></div>'
        f'<div id="h-t" style="position:absolute;left:0;right:0;top:200px;text-align:center;font-size:68px;font-weight:700;letter-spacing:-.03em">읽는 건 에이전트, 정하는 건 코드.</div>'
        f'<div style="position:absolute;left:160px;right:160px;top:420px;display:flex;gap:20px;align-items:stretch">'
        + f'<div id="h-a1" style="align-self:center;font-size:44px;color:{FAINT}">→</div>'.join(
            f'<div id="h-b{i}" data-hold style="{BOX}"><small style="display:block;font-size:26px;color:{SUB}">{a}</small>'
            f'<b style="display:block;font-size:46px;margin:10px 0 14px;letter-spacing:-.03em">{b}</b><span style="font-size:27px;line-height:1.55;color:#3A3A3C">{c}</span></div>'
            for i, (a, b, c) in enumerate(boxes)).replace('id="h-a1"', 'class="harr"')
        + "</div>"
        + f'<div id="h-f" data-hold style="position:absolute;left:0;right:0;top:860px;text-align:center;font-size:28px;color:{SUB}">'
          f'알림·브리프·일정표는 파일로 기록 — 메신저·실제 캘린더 연동은 범위 밖</div>')
js = ("gsap.set(['#h-t','#h-b0','#h-b1','#h-b2','.harr','#h-f'],{opacity:0});\n"
      f"tl.fromTo('#h-t',{IN},0.3);\ntl.fromTo('#h-b0',{IN},1.4);\ntl.fromTo('.harr',{FADE},3.0);\ntl.fromTo('#h-b1',{IN},3.3);\n"
      f"tl.fromTo('#h-b2',{IN},5.2);\ntl.fromTo('#h-f',{FADE},7.4);\n")
(COMP / "c-how.html").write_text(comp("c-how", "", body, js), encoding="utf-8")

# ── 5 수치 (16초): 불리한 사실까지 같이(리뷰 I3)
stats = [(200, "165/165", "조건 추출 필드 정확도<br>개발셋 8건 × 3회 (조정에 쓴 셋)"), (820, "63/63", "hold-out 3건 × 3회<br>라벨 실행 전 고정"),
         (1340, "16/16", "시나리오 pass^3<br>16건을 3회 모두 통과")]
body = ('<div style="position:absolute;inset:0;background:#000"></div>'
        '<div id="n-h" style="position:absolute;left:200px;top:130px;color:#F5F5F7;font-size:58px;font-weight:700;letter-spacing:-.03em">평가 — Opus 5.5'
        '<span style="display:block;font-size:28px;font-weight:400;color:#A1A1A6;margin-top:14px;letter-spacing:0">정답 라벨은 AI(Claude) 작성 · 사람 검토 전 · 코드·실행 전에 고정 · evals/results.md</span></div>'
        + "".join(f'<div id="n-s{i}" style="position:absolute;left:{x}px;top:370px;color:#F5F5F7"><b style="display:block;font-size:128px;font-weight:700;letter-spacing:-.045em;line-height:1">{v}</b>'
                  f'<span style="display:block;font-size:30px;color:#A1A1A6;margin-top:18px;line-height:1.4">{t}</span></div>' for i, (x, v, t) in enumerate(stats))
        + '<div id="n-f" data-hold style="position:absolute;left:200px;top:760px;font-size:27px;color:#A1A1A6;line-height:1.6">'
          '지시문 주입 사례 1건 × 3회 모두 무시 · 이벤트 평균 $0.16~0.18, 약 13~14초<br>'
          '한계: S13은 원문 안 마감 충돌을 보류하지 못하는 설계 한계(통과로 채점) · v2: 행동 누락 검사 추가, 재평가 16/16·누락 0/48<br>'
          '채점 실행의 승인 응답은 모두 \'승인\' · hold-out에 팀 필수·나이 제한 사례 없음</div>')
js = ("gsap.set(['#n-h','#n-s0','#n-s1','#n-s2','#n-f'],{opacity:0});\n"
      f"tl.fromTo('#n-h',{IN},0.3);\ntl.fromTo('#n-s0',{IN},1.6);\ntl.fromTo('#n-s1',{IN},3.0);\ntl.fromTo('#n-s2',{IN},4.4);\ntl.fromTo('#n-f',{IN},5.6);\n")
(COMP / "c-numbers.html").write_text(comp("c-numbers", "", body, js), encoding="utf-8")

# ── 6 엔딩 (8초): 고지 28px 이상, 6초 이상 노출(리뷰 C1·사소 7)
html, css, pos = big_month("e")
body = (f'<div id="e-t" data-hold style="position:absolute;left:150px;top:96px;font-size:64px;font-weight:700;letter-spacing:-.03em">말을 아끼는 비서, 공고 레이더.</div>'
        + f'<div id="e-cal" style="position:absolute;inset:0">{html}</div>'
        + f'<div id="e-f" data-hold style="position:absolute;left:150px;top:900px;font-size:28px;line-height:1.5;color:{SUB}">'
          '12/1·12/2는 시험용 변형 공고(12/18 마감은 시험용 값) · 11/28은 실제 목록 항목(원문 미확인) · 11/20·11/30은 실제 공고 원문<br>'
          'LangChain Personal Agent Hackathon 출품작</div>')
js = ("gsap.set(['#e-t','#e-cal','#e-f'],{opacity:0});\n"
      f"tl.fromTo('#e-cal',{FADE},0.2);\ntl.fromTo('#e-t',{IN},0.8);\ntl.fromTo('#e-f',{FADE},1.0);\n")
(COMP / "c-end.html").write_text(comp("c-end", css, body, js), encoding="utf-8")

# ── 루트
SC = [("c-hook", 10), ("c-intro", 10), ("c-days", DAYS_DUR), ("c-persona", 16), ("c-how", 12), ("c-numbers", 16), ("c-end", 9)]
starts, t0 = [], 0
for c, d in SC:
    starts.append((c, t0, d))
    t0 += d
TOTAL = t0
hosts = "\n".join(f'      <div id="h-{c}" data-composition-id="{c}" data-composition-src="compositions/{c}.html" data-start="{s}" data-duration="{d}" '
                  f'data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>' for c, s, d in starts)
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
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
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
print("ok", TOTAL, starts)
