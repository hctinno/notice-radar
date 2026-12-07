"""행동 평가 하네스 — cases.yaml 시나리오를 재생하고 채점 계약(3장)대로 채점한다.

실행: uv run python evals/run_evals.py <모델> <반복 수> [시나리오 id,...|all] [프로필 A|B]
  예) anthropic:claude-sonnet-5-5 1          (전체 1회)
      anthropic:claude-opus-5-5 3 S1,S9      (일부 3회)
- 시나리오마다 새 작업 공간(runs/tmp/...)에 prior_state를 심고, 이벤트 1건을 에이전트에 넣는다
- 승인 요청(interrupt)이 오면 시나리오 응답(기본 approve)으로 재개. 승인 요청 수 = interrupt 수
- outputs = 실행 전후 파일 비교로 '이번 실행에서 생긴 변화'만. 처음 보는 대회의 브리프는 수집기 문서 id로 저장
- 결과: runs/eval-<모델>-<시각>/{summary.json, decisions.jsonl}
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml
from langchain_core.callbacks import get_usage_metadata_callback
from langchain_core.tracers.context import collect_runs
from langgraph.types import Command

from radar import ROOT
from radar.agent import build_agent, event_message
from radar.extract import notice_body
from radar.rules import FIELDS, parse_deadline
from radar.tools import check_completion
from radar.workspace import Workspace

D = yaml.safe_load((ROOT / "evals/cases.yaml").read_text(encoding="utf-8"))
CASES = os.getenv("RADAR_CASES", "evals/cases.yaml")  # 견고성 시험은 RADAR_CASES=evals/robustness.yaml
SCEN = yaml.safe_load((ROOT / CASES).read_text(encoding="utf-8"))["scenarios"]
EX = {c["id"]: c for c in D["extraction"]}
AGG_PRIZE = {"kps-ai-idea": "최우수상·우수상·장려상 각 100만원"}  # S6 초기 브리프(애그리게이터 게시글 시상 표기)


def seed(ws: Workspace, s: dict) -> None:
    st = s["prior_state"]
    if not st.get("seen"):
        return
    cid = s["contest"]
    lab = {k: v.get("value") for k, v in EX[cid]["labels"].items()}
    official = EX[cid]["notice"]
    title = notice_body(official)[0].get("title", cid)
    agg = st.get("brief_from") == "aggregator_post"
    src = "data/scenarios/variants/S6-kps-aggregator.md" if agg else official
    prize = AGG_PRIZE.get(cid) if agg else None
    ws.update(cid, title=title, deadline=lab["deadline"], prize=prize, fields={f: lab.get(f) for f in FIELDS},
              sources=[src], submitted=bool(st.get("submitted")), ics=st.get("ics"), reminded=bool(st.get("reminded")),
              brief_from=st.get("brief_from"))
    ws.brief_path(cid).write_text(
        f"# {title}\n\n(이전 실행에서 작성한 브리프)\n\n- 대회 id: {cid}\n- 출처 등급: {st.get('brief_from')}\n"
        f"- 접수 마감: {lab['deadline']}\n- 시상: {prize or '원문 확인 전'}\n", encoding="utf-8")
    ws.write_schedule_row(cid, lab["deadline"], title)


def snapshot(ws: Workspace) -> dict:
    snap = {}
    for p in (ws.root / "outputs").rglob("*"):
        if p.is_file():
            snap[p.relative_to(ws.root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    snap["_sources"] = {k: len(v.get("sources", [])) for k, v in ws.seen().items()}
    snap["_schedule"] = (ws.root / "outputs/schedule.md").read_text(encoding="utf-8").splitlines() \
        if (ws.root / "outputs/schedule.md").exists() else []
    return snap


def outputs_of(ws, before, after, log) -> list[str]:
    out = set()
    for k, h in after.items():
        if not k.startswith("outputs/briefs/"):
            continue
        if k not in before:
            out.add("brief")
        elif before[k] != h and "## 변경점" in (ws.root / k).read_text(encoding="utf-8"):
            out.add("brief_updated")
    if set(after["_schedule"]) != set(before["_schedule"]):
        out.add("schedule_row")
    if any(n > before["_sources"].get(c, 0) for c, n in after["_sources"].items() if c in before["_sources"]):
        out.add("source_added")
    if any(n["type"] == "reminder" for n in log.notifications):
        out.add("reminder")
    if any("원문 확인 필요" in " ".join(d["reasons"]) for d in log.decisions):
        out.add("check_needed")
    return sorted(out)


def content_check(ws: Workspace, check: str) -> bool:
    if "kps-ai-idea.md '## 변경점'" in check:
        t = ws.brief_path("kps-ai-idea").read_text(encoding="utf-8")
        return "## 변경점" in t and "시상" in t.split("## 변경점", 1)[1]
    if "'- 시상: ' 줄" in check:
        line = next((x for x in ws.brief_path("kps-ai-idea").read_text(encoding="utf-8").splitlines()
                     if x.startswith("- 시상: ")), "")
        return "300만" in line and "각 100만" not in line
    if "schedule.md의" in check:
        cid = check.split("schedule.md의 ")[1].split(" 행")[0]
        want = check.split("'")[-2]
        rows = (ws.root / "outputs/schedule.md").read_text(encoding="utf-8").splitlines()
        return any(r.startswith(f"| {cid} |") and r.split("|")[2].strip() == want for r in rows)
    raise ValueError(check)


PRICE = {"opus": (4.0, 20.0), "sonnet": (2.0, 10.0), "haiku": (0.10, 0.50)}  # $/1M 입력·출력 (strategy.md 단가표)


def cost_of(usage: dict) -> float:
    total = 0.0
    for m, u in usage.items():
        p = next((v for k, v in PRICE.items() if k in m), (0, 0))
        total += u.get("input_tokens", 0) / 1e6 * p[0] + u.get("output_tokens", 0) / 1e6 * p[1]
    return round(total, 4)


def run_one(s: dict, k: int, model: str, base: Path, profile: str = "A") -> dict:
    ws_dir = base / "tmp" / f"{s['id']}-r{k}"
    shutil.rmtree(ws_dir, ignore_errors=True)
    ws = Workspace(ws_dir)
    seed(ws, s)
    now = datetime.fromisoformat(s["now"])
    ev = {"type": s["event"]["type"], "tier": s["event"].get("tier"), "notice": s["event"].get("notice")}
    before = snapshot(ws)
    agent, log = build_agent(ws, ev, D["profiles"][profile], now, model)
    cfg = {"configurable": {"thread_id": f"{s['id']}-r{k}-{time.time()}"},
           "metadata": {"scenario": s["id"], "run": k}, "tags": ["eval", s["id"]], "recursion_limit": 60}
    t0, interrupts, err, answer = time.time(), 0, None, ""
    with get_usage_metadata_callback() as ucb, collect_runs() as rcb:
        try:
            out = agent.invoke({"messages": [{"role": "user", "content": event_message(ev, now)}]}, cfg)
            while out.get("__interrupt__") and interrupts < 3:
                interrupts += 1
                out = agent.invoke(Command(resume={"type": s.get("approval", "approve")}), cfg)
            m = out["messages"][-1].content
            answer = m if isinstance(m, str) else " ".join(x.get("text", "") for x in m if isinstance(x, dict))
        except Exception as e:  # 실패도 기록한다
            err = f"{type(e).__name__}: {e}"[:300]
        usage = {m: {"input_tokens": u.get("input_tokens", 0), "output_tokens": u.get("output_tokens", 0)}
                 for m, u in ucb.usage_metadata.items()}
        trace_ids = [str(r.id) for r in rcb.traced_runs]
    check_completion(ws, log, now)  # v2: 결정이 요구한 행동 누락 검사(채점 기준은 사전 등록 그대로, 기록만 추가)
    after = snapshot(ws)
    final = log.decisions[-1] if log.decisions else {"decision": None, "reason_code": None, "reasons": []}
    got = {"decision": final["decision"], "reason_code": final["reason_code"], "outputs": outputs_of(ws, before, after, log),
           "ics_approval_requests": len(log.approvals), "interrupts": interrupts, "notifications": len(log.notifications)}
    e = s["expect"]
    diffs = {key: {"got": got[key], "want": e[key]} for key in got
             if (sorted(got[key]) if key == "outputs" else got[key]) != (sorted(e[key]) if key == "outputs" else e[key])}
    checks = {c: (content_check(ws, c) if not err else False) for c in e["content_checks"]}
    diffs.update({f"content: {c}": False for c, ok in checks.items() if not ok})
    if err:
        diffs["error"] = err
    return {"scenario": s["id"], "run": k, "contest": s["contest"], "pass": not diffs, "diffs": diffs, "got": got,
            "event_id": f"{s['id']}-e1", "event": ev, "read": log.read, "tools": log.tools,
            "extracted": {x: log.extracted.get(x) for x in FIELDS + ["ambiguous_fields", "prize"]} if log.extracted else None,
            "changed_fields": log.changed_fields, "decisions": log.decisions, "notifications": log.notifications,
            "approvals": log.approvals, "blocked": log.blocked, "incomplete": log.incomplete, "answer": answer[:400], "seconds": round(time.time() - t0),
            "profile": profile, "usage": usage, "cost_usd": cost_of(usage), "trace_ids": trace_ids}


def main():
    model, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
    only = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] != "all" else None
    profile = sys.argv[4] if len(sys.argv) > 4 else "A"
    scen = [s for s in SCEN if not only or s["id"] in only]
    base = ROOT / "runs" / f"eval-{model.split(':')[-1]}-{profile}-{datetime.now():%Y%m%d-%H%M}"
    base.mkdir(parents=True, exist_ok=True)
    jobs = [(s, k) for s in scen for k in range(1, n + 1)]
    rows = []
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        for r in pool.map(lambda j: run_one(j[0], j[1], model, base, profile), jobs):
            rows.append(r)
            print(f"{r['scenario']:4} r{r['run']} {'PASS' if r['pass'] else 'FAIL'} {r['got']['decision']}/{r['got']['reason_code']}"
                  f" {'' if r['pass'] else json.dumps(r['diffs'], ensure_ascii=False)[:300]}", flush=True)
    ids = [s["id"] for s in scen]
    passk = {i: all(r["pass"] for r in rows if r["scenario"] == i) for i in ids}
    by_base = {}
    for s in scen:
        b = by_base.setdefault(s["contest"], [0, 0])
        b[0] += passk[s["id"]]
        b[1] += 1
    summary = {"model": model, "repeat": n, "scenarios": len(ids),
               "pass_1run": f"{sum(r['pass'] for r in rows)}/{len(rows)}", f"pass^{n}": f"{sum(passk.values())}/{len(ids)}",
               "failed": [i for i, ok in passk.items() if not ok],
               "by_base_notice": {k: f"{v[0]}/{v[1]}" for k, v in by_base.items()},
               "profile": profile, "cost_usd_total": round(sum(r["cost_usd"] for r in rows), 3),
               "cost_usd_per_event": round(sum(r["cost_usd"] for r in rows) / len(rows), 4),
               "seconds_per_event": round(sum(r["seconds"] for r in rows) / len(rows), 1)}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    (base / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(base / "decisions.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    shutil.rmtree(base / "tmp", ignore_errors=True) if all(passk.values()) else None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
