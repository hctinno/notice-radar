"""데모 — 한 사용자(프로필 A)의 2주를 이벤트 7건으로 이어서 재생한다.

실행: uv run python -m radar.demo            (승인 요청이 오면 터미널에서 y/n)
      uv run python -m radar.demo --auto     (승인 요청에 미리 정한 답: 첫 요청 거절)
      RADAR_MODEL=anthropic:claude-sonnet-5-5 uv run python -m radar.demo --auto   (모델 전환)
결과: demo_out/ (state/seen.json, outputs/briefs·schedule.md·ics, decisions.jsonl)
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime

import yaml
from langgraph.types import Command

from radar import ROOT
from radar.agent import build_agent, event_message
from radar.extract import DEFAULT_MODEL
from radar.tools import check_completion
from radar.workspace import Workspace

STORY = [
    ("2026-11-20T09:00+09:00", "notice_arrived", "official", "data/notices/seoul-night-hackathon.md",
     "팀(5명 내외) 필수 해커톤 — 1인 참가자에게는 알리지 않아야 한다"),
    ("2026-11-28T09:00+09:00", "notice_arrived", "listing_only", "data/scenarios/variants/S10-flip48-listing.md",
     "목록 제목만 있는 대회 — 추측하지 않고 '원문 확인 필요'로 보류"),
    ("2026-11-30T09:00+09:00", "notice_arrived", "official", "data/notices/smartcity-track01.md",
     "개인 참가 가능한 공식 공고 — 브리프·일정표 작성, 알림, 캘린더 파일은 승인 요청"),
    ("2026-12-01T09:00+09:00", "notice_arrived", "aggregator_post", "data/scenarios/variants/S5-smartcity-aggregator.md",
     "같은 대회를 다른 제목으로 옮긴 게시글 — 새 정보 없음, 침묵"),
    ("2026-12-02T09:00+09:00", "notice_arrived", "official", "data/scenarios/variants/S9-smartcity.md",
     "공식 원문에서 마감 연장(12/14 → 12/18) — 고쳐서 알리되, 거절한 캘린더 파일은 다시 묻지 않음"),
    ("2026-12-16T09:00+09:00", "tick", None, None, "마감 D-3 점검 — 미제출이면 리마인드 1회"),
    ("2026-12-17T09:00+09:00", "tick", None, None, "다시 점검 — 이미 리마인드했으므로 침묵"),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--auto", action="store_true", help="승인 요청에 미리 정한 답(첫 요청 거절)")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--profile", default="A", choices=["A", "B"])
    a = ap.parse_args()
    profile = yaml.safe_load((ROOT / "evals/cases.yaml").read_text(encoding="utf-8"))["profiles"][a.profile]
    out = ROOT / "demo_out"
    shutil.rmtree(out, ignore_errors=True)
    ws = Workspace(out)
    log_f = open(out / "decisions.jsonl", "w", encoding="utf-8")
    print(f"공고 레이더 데모 — 모델 {a.model}, 프로필 {a.profile}: {profile.get('description', '')}\n")
    for i, (now_s, etype, tier, notice, story) in enumerate(STORY, 1):
        now = datetime.fromisoformat(now_s)
        ev = {"type": etype, "tier": tier, "notice": notice}
        print(f"━━ 이벤트 {i}/{len(STORY)} [{now:%m/%d %H:%M}] {etype}{' · ' + tier if tier else ''}")
        print(f"   상황: {story}")
        agent, log = build_agent(ws, ev, profile, now, a.model)
        cfg = {"configurable": {"thread_id": f"demo-{i}-{now_s}"}, "tags": ["demo"], "recursion_limit": 60}
        res = agent.invoke({"messages": [{"role": "user", "content": event_message(ev, now)}]}, cfg)
        while res.get("__interrupt__"):
            req = res["__interrupt__"][0].value
            print(f"   ▶ 승인 요청: '{req['title']}' 마감 {req['deadline']}을 캘린더 파일(.ics)로 내보낼까요?")
            if a.auto:
                ans = "n"
                print("     (--auto) 사용자 답: 거절")
            else:
                ans = input("     승인? [y/n] ").strip().lower()
            res = agent.invoke(Command(resume={"type": "approve" if ans == "y" else "reject"}), cfg)
        check_completion(ws, log, now)
        d = log.decisions[-1] if log.decisions else {"decision": "-", "reason_code": "-", "reasons": []}
        print(f"   결정: {d['decision']} / {d['reason_code']} — {'; '.join(d['reasons'])}")
        for n in log.notifications:
            print(f"   🔔 알림({n['type']}): {n['message']}")
        for x in log.approvals:
            print(f"   승인 결과: {x['response']}")
        for x in log.incomplete:
            print(f"   ⚠ 빠진 행동: {x['contest_id']} {', '.join(x['missing'])} → outputs/check_needed.md에 기록")
        m = res["messages"][-1].content
        print(f"   에이전트: {m if isinstance(m, str) else ' '.join(c.get('text', '') for c in m if isinstance(c, dict))}\n")
        log_f.write(json.dumps({"event": i, "now": now_s, **{k: getattr(log, k) for k in
                    ("event", "read", "tools", "changed_fields", "decisions", "notifications", "approvals", "blocked", "incomplete")},
                    "extracted": {k: v for k, v in (log.extracted or {}).items() if k != "_usage"} or None},
                   ensure_ascii=False, default=str) + "\n")
    log_f.close()
    print("산출물:", ", ".join(p.relative_to(out).as_posix() for p in sorted(out.rglob("*")) if p.is_file()))
    sched = out / "outputs" / "schedule.md"
    if sched.exists():
        print("\n" + sched.read_text(encoding="utf-8"))


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    main()
