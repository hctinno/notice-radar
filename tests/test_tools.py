"""도구 계층: 추출이 실패하면 추측하지 않고 보류, 규칙이 허용하지 않은 행동은 차단."""
import json
from datetime import datetime

import radar.tools as T
from radar.workspace import Workspace

PROFILE = {"birth_date": "1988-03-01", "individual_only": True, "languages": ["ko"], "offline_ok_regions": ["서울"]}
EVENT = {"type": "notice_arrived", "tier": "official", "notice": "data/notices/kps-ai-idea.md"}


def tools(tmp_path, monkeypatch, fail=False):
    if fail:
        def boom(*a, **k):
            raise ValueError("파싱 실패")
        monkeypatch.setattr(T, "extract", boom)
    log = T.RunLog(event=EVENT)
    ts = {t.name: t for t in T.build_tools(Workspace(tmp_path), EVENT, PROFILE, datetime(2026, 11, 25), "x", log)}
    return ts, log


def test_extract_failure_holds(tmp_path, monkeypatch):
    ts, log = tools(tmp_path, monkeypatch, fail=True)
    assert "추출 실패" in ts["extract_conditions"].invoke({})
    d = json.loads(ts["decide_action"].invoke({"contest_id": None}))
    assert (d["decision"], d["reason_code"], d["check_needed"]) == ("hold", "extraction_failed", True)
    assert "차단" in ts["write_brief"].invoke({"contest_id": d["contest_id"], "summary": "x"})


def test_blocked_without_decision(tmp_path, monkeypatch):
    ts, log = tools(tmp_path, monkeypatch)
    assert "차단" in ts["export_ics"].invoke({"contest_id": "kps-ai-idea"})
    assert "차단" in ts["notify"].invoke({"contest_id": "kps-ai-idea", "type": "eligible", "message": "x"})
    assert log.approvals == [] and log.notifications == []
