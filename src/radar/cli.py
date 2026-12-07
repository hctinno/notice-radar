"""실사용 입구(v2) — 공고 파일 하나를 넣어 처리하고, 제출·취소를 표시하고, 상태를 본다.

  uv run radar run 공고.md --tier official          공고 1건 처리(승인 요청은 터미널에서 y/n)
  uv run radar run 공고.txt                         메타데이터 없는 평문도 됨(출처 등급 기본값 aggregator_post: 일정 파일 승인 요청 없음)
  uv run radar tick                                 지금 시각 기준 마감 D-3 점검
  uv run radar mark <대회 id> submitted|cancelled    제출 완료·관심 없음 표시(취소면 .ics 삭제)
  uv run radar status                               본 대회·일정표·확인 필요 목록 출력

작업 폴더 기본값 radar_ws/, 프로필 기본값 profile.yaml(평가 라벨 파일과 분리된 사용자 설정).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import yaml
from langgraph.types import Command

from radar import ROOT
from radar.agent import build_agent, event_message
from radar.extract import DEFAULT_MODEL
from radar.rules import KST
from radar.tools import check_completion
from radar.workspace import Workspace

TIERS = ["official", "aggregator_post", "listing_only"]


def load_profile(path: str) -> dict:
    p = Path(path)
    p = p if p.is_absolute() else ROOT / p
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def run_event(ws: Workspace, ev: dict, profile: dict, now: datetime, model: str, answer: str | None = None) -> dict:
    agent, log = build_agent(ws, ev, profile, now, model)
    cfg = {"configurable": {"thread_id": f"cli-{now.isoformat()}-{ev.get('notice')}"}, "tags": ["cli"], "recursion_limit": 60}
    res = agent.invoke({"messages": [{"role": "user", "content": event_message(ev, now)}]}, cfg)
    while res.get("__interrupt__"):
        req = res["__interrupt__"][0].value
        print(f"▶ 승인 요청: '{req['title']}' 마감 {req['deadline']}을 캘린더 파일(.ics)로 내보낼까요?")
        ans = answer or input("  승인? [y/n] ").strip().lower()
        res = agent.invoke(Command(resume={"type": "approve" if ans == "y" else "reject"}), cfg)
    check_completion(ws, log, now)
    for d in log.decisions:
        print(f"결정: {d['contest_id']} {d['decision']}/{d['reason_code']} — {'; '.join(d['reasons'])}")
    for n in log.notifications:
        print(f"🔔 알림({n['type']}): {n['message']}")
    for x in log.incomplete:
        print(f"⚠ 빠진 행동: {x['contest_id']} {', '.join(x['missing'])} → outputs/check_needed.md")
    m = res["messages"][-1].content
    print("에이전트:", m if isinstance(m, str) else " ".join(c.get("text", "") for c in m if isinstance(c, dict)))
    rec = {"now": now.isoformat(), "event": ev, "tools": log.tools, "decisions": log.decisions,
           "notifications": log.notifications, "approvals": log.approvals, "blocked": log.blocked, "incomplete": log.incomplete}
    with open(ws.root / "decisions.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
    return rec


def main(argv: list[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="radar", description="공고 레이더 — 공모전 공고를 넣으면 알릴 가치가 있을 때만 움직인다")
    ap.add_argument("--ws", default="radar_ws", help="작업 폴더(상태·산출물)")
    ap.add_argument("--profile", default="profile.yaml", help="사용자 프로필 YAML")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--now", help="기준 시각 ISO 8601(기본: 지금, KST)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="공고 파일 1건 처리")
    r.add_argument("notice")
    r.add_argument("--tier", choices=TIERS, default="aggregator_post", help="출처 등급(공식 원문이면 official)")
    r.add_argument("--yes", action="store_true", help="승인 요청에 자동 승인")
    r.add_argument("--no", action="store_true", help="승인 요청에 자동 거절")
    sub.add_parser("tick", help="마감 D-3 점검")
    m = sub.add_parser("mark", help="제출 완료·취소 표시")
    m.add_argument("contest_id")
    m.add_argument("status", choices=["submitted", "cancelled"])
    sub.add_parser("status", help="상태 보기")
    a = ap.parse_args(argv)

    ws = Workspace(Path(a.ws).resolve())
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(KST)
    if a.cmd == "run":
        notice = Path(a.notice).resolve()
        if not notice.exists():
            sys.exit(f"파일 없음: {a.notice}")
        ans = "y" if a.yes else "n" if a.no else None
        run_event(ws, {"type": "notice_arrived", "tier": a.tier, "notice": str(notice)}, load_profile(a.profile), now, a.model, ans)
    elif a.cmd == "tick":
        run_event(ws, {"type": "tick", "tier": None, "notice": None}, load_profile(a.profile), now, a.model, "n")
    elif a.cmd == "mark":
        try:
            ws.mark(a.contest_id, a.status)
        except KeyError as e:
            sys.exit(str(e))
        print(f"{a.contest_id}: {'제출 완료' if a.status == 'submitted' else '취소(더 알리지 않음, .ics 삭제)'}로 표시")
    else:
        seen = ws.seen()
        print(f"본 대회 {len(seen)}건")
        for k, v in seen.items():
            flag = "제출" if v.get("submitted") else "취소" if v.get("cancelled") else "진행"
            print(f"- {k} [{flag}] 마감 {v.get('deadline')} · 일정 파일 {v.get('ics')}")
        for name in ("schedule.md", "check_needed.md"):
            p = ws.root / "outputs" / name
            if p.exists():
                print(f"\n{p.read_text(encoding='utf-8')}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
