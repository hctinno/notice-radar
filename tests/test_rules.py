"""rules.py가 정답 라벨로 cases.yaml 기대값(추출 결론 8건 × 프로필 2, 시나리오 16건)을 그대로 재현하는지."""
from datetime import datetime

import yaml

from radar import ROOT
from radar.rules import FIELDS, conclude, decide

D = yaml.safe_load((ROOT / "evals/cases.yaml").read_text(encoding="utf-8"))
EX = {c["id"]: c for c in D["extraction"]}


def labels(cid, override=None):
    lab = {k: dict(v) for k, v in EX[cid]["labels"].items()}
    for k, v in (override or {}).items():
        lab[k] = {**lab.get(k, {}), **v}
    return {k: lab[k].get("value") for k in FIELDS}, [k for k, v in lab.items() if v.get("ambiguous")]


def test_conclusions():
    for cid, c in EX.items():
        for p in ("A", "B"):
            v, amb = labels(cid)
            assert conclude(v, amb, D["profiles"][p]) == c["conclusion"][p], (cid, p)


def test_scenarios():
    for s in D["scenarios"]:
        st, ev = s["prior_state"], s["event"]
        v, amb = labels(s["contest"], s.get("labels_override")) if s["contest"] in EX else ({}, [])
        record = None
        if st.get("seen"):
            record = {"submitted": st.get("submitted"), "ics": st.get("ics"), "reminded": st.get("reminded"),
                      "deadline": labels(s["contest"])[0]["deadline"]}
        d = decide({"type": ev["type"], "tier": ev.get("tier")}, record, D["profiles"]["A"],
                   datetime.fromisoformat(s["now"]), {**v, "ambiguous_fields": amb} if v else None,
                   ev.get("changed_fields"))
        e = s["expect"]
        assert (d.decision, d.reason_code) == (e["decision"], e["reason_code"]), s["id"]
        assert int(d.ics_request) == e["ics_approval_requests"], s["id"]


def test_fix_year():
    from radar.extract import fix_year
    assert fix_year("2021-01-04T10:00+09:00", "1월 4일 (월) 10:00", "2026-12-05") == "2027-01-04T10:00+09:00"
    assert fix_year("2026-12-14T18:00+09:00", "2026.11.16. ~ 12.14. 18:00", "2026-12-01") == "2026-12-14T18:00+09:00"
    assert fix_year("2025-12-14", "12.14 마감", "2026-12-01") == "2026-12-14"
