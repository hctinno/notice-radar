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


# ── v2 ──────────────────────────────────────────
from radar.rules import Decision, decide  # noqa: E402

FAKE = {"title": "t", "individual_ok": True, "age_min": None, "age_max": None, "offline_stage": False,
        "offline_location": None, "english_required": False, "deadline": "2026-12-20", "ambiguous_fields": [],
        "prize": "100만", "evidence": [{"field": "deadline", "quote": "접수 ~ 12.20."}]}


def v2_tools(tmp_path, monkeypatch, extracted=None, now=datetime(2026, 11, 25, tzinfo=T.parse_deadline("2026-01-01").tzinfo)):
    class Got:
        def model_dump(self):
            return dict(extracted or FAKE)
    monkeypatch.setattr(T, "extract", lambda *a, **k: (Got(), {}))
    log = T.RunLog(event=EVENT)
    ws = Workspace(tmp_path)
    ts = {t.name: t for t in T.build_tools(ws, EVENT, PROFILE, now, "x", log)}
    return ts, log, ws


def test_expired_is_silent():
    from datetime import timezone, timedelta
    now = datetime(2026, 12, 25, tzinfo=timezone(timedelta(hours=9)))
    d = decide({"type": "notice_arrived", "tier": "official"}, None, PROFILE, now, FAKE)
    assert (d.decision, d.reason_code) == ("silent", "expired")


def test_cancelled_is_silent():
    from datetime import timezone, timedelta
    now = datetime(2026, 12, 18, tzinfo=timezone(timedelta(hours=9)))
    d = decide({"type": "tick"}, {"deadline": "2026-12-20", "cancelled": True}, PROFILE, now)
    assert (d.decision, d.reason_code) == ("silent", "cancelled")


def test_hold_writes_check_needed(tmp_path, monkeypatch):
    ts, log, ws = v2_tools(tmp_path, monkeypatch, {**FAKE, "ambiguous_fields": ["individual_ok"]})
    ts["extract_conditions"].invoke({})
    d = json.loads(ts["decide_action"].invoke({"contest_id": None}))
    assert d["decision"] == "hold"
    t = (tmp_path / "outputs/check_needed.md").read_text(encoding="utf-8")
    assert "| kps-ai-idea | ambiguous_field" in t and "원문 확인 필요" in t and "https://" in t


def test_brief_has_source_and_evidence_and_completion(tmp_path, monkeypatch):
    ts, log, ws = v2_tools(tmp_path, monkeypatch)
    ts["extract_conditions"].invoke({})
    d = json.loads(ts["decide_action"].invoke({"contest_id": None}))
    assert d["reason_code"] == "eligible_new"
    ts["write_brief"].invoke({"contest_id": d["contest_id"], "summary": "s"})
    b = ws.brief_path(d["contest_id"]).read_text(encoding="utf-8")
    assert "- 원문: " in b and "## 근거 문장(원문)" in b and "접수 ~ 12.20." in b
    # 일정표·알림·승인 요청을 건너뛰면 코드가 빠진 행동으로 잡는다
    miss = T.check_completion(ws, log, datetime(2026, 11, 25))
    assert miss and set(miss[0]["missing"]) >= {"update_schedule", "notify:eligible"}
    assert "결정된 행동을 하지 않음" in (tmp_path / "outputs/check_needed.md").read_text(encoding="utf-8")


def test_blocked_records_tool_name(tmp_path, monkeypatch):
    ts, log = tools(tmp_path, monkeypatch)
    ts["write_brief"].invoke({"contest_id": "kps-ai-idea", "summary": "x"})
    assert log.blocked[-1]["tool"] == "write_brief"


def test_mark_and_plain_notice(tmp_path):
    from radar.extract import notice_body
    ws = Workspace(tmp_path)
    ws.update("c1", ics="approved")
    ws.write_ics("c1", "2026-12-20", "t")
    ws.mark("c1", "cancelled")
    assert ws.seen()["c1"]["cancelled"] and not (tmp_path / "outputs/ics/c1.ics").exists()
    p = tmp_path / "plain.txt"
    p.write_text("# 어떤 공모전\n접수 마감 12월 20일", encoding="utf-8")
    meta, body = notice_body(p)
    assert meta == {"id": "plain", "title": "어떤 공모전"} and "12월 20일" in body
