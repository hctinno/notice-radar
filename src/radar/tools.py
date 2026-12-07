"""에이전트 도구 — 실행(이벤트 1건)마다 만든다. 결정은 rules.decide가 하고, 도구는 그 결정이 허용한 행동만 받는다.

읽기: read_event_notice, read_profile, list_seen, read_brief
판정: extract_conditions(LLM 구조화 출력), compare_with_brief, decide_action(규칙)
내부 쓰기: write_brief, update_schedule, add_source, notify
v2: 보류 결정은 outputs/check_needed.md에 코드가 기록, 브리프에 원문·근거 문장, 실행 후 check_completion으로 빠진 행동 검사
외부(승인 필요): export_ics — 규칙이 허용한 경우에만 승인 요청(interrupt), 아니면 승인 요청 없이 차단
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime

from langchain_core.tools import tool
from langgraph.types import interrupt

from radar.extract import extract, notice_body
from radar.rules import FIELDS, Decision, decide, parse_deadline
from radar.workspace import Workspace

HIDDEN_META = {"variant_of", "variant"}
LABEL = {"individual_ok": "개인 참가", "age_min": "나이 하한", "age_max": "나이 상한", "offline_stage": "현장 단계",
         "offline_location": "현장 장소", "english_required": "영어 제출", "deadline": "접수 마감", "prize": "시상"}  # 평가용 메타데이터는 에이전트에 보이지 않는다


def field_diffs(saved: dict, new: dict) -> list[str]:
    """정형 필드 7개의 변경을 코드로 판정한다(저장 값이 없으면 비교하지 않음). 마감은 시각으로 비교."""
    out = []
    for f in FIELDS:
        a, b = saved.get(f), new.get(f)
        if a is None:
            continue
        if f == "deadline":
            da, db = parse_deadline(a), parse_deadline(b)
            if da and db and (len(str(a)) == 10 or len(str(b)) == 10):
                same = da.date() == db.date()
            else:
                same = da == db
            if not same:
                out.append(f)
        elif a != b:
            out.append(f)
    return out


@dataclass
class RunLog:
    """이번 실행(이벤트 1건)의 결정 기록 — 평가·추적용."""
    event: dict
    read: list = field(default_factory=list)
    tools: list = field(default_factory=list)
    extracted: dict | None = None
    changed_fields: list = field(default_factory=list)
    decisions: list = field(default_factory=list)
    notifications: list = field(default_factory=list)
    approvals: list = field(default_factory=list)
    blocked: list = field(default_factory=list)
    extract_failed: str | None = None
    required: dict = field(default_factory=dict)   # v2: contest_id → 결정이 요구한 행동(도구 이름)
    done: list = field(default_factory=list)       # v2: 실제로 성공한 행동 (contest_id, 도구 이름)
    incomplete: list = field(default_factory=list)  # v2: 결정이 요구했는데 에이전트가 하지 않은 행동


def build_tools(ws: Workspace, event: dict, profile: dict, now: datetime, model: str | None, log: RunLog):
    ctx: dict = {"allowed": {}}  # contest_id → 규칙이 허용한 행동

    def used(name):
        log.tools.append(name)

    def source_of() -> str | None:
        if not event.get("notice"):
            return None
        meta = notice_body(event["notice"])[0]
        return meta.get("source_url") or event["notice"]

    def hold_record(cid, d):
        """v2: 보류 결정은 코드가 바로 사용자용 목록(outputs/check_needed.md)에 남긴다."""
        ws.add_check_needed(cid or "?", "; ".join(d.reasons), source_of(), now.strftime("%Y-%m-%d %H:%M"))

    @tool
    def read_event_notice() -> str:
        """이번 이벤트로 들어온 공고 문서를 읽는다. 출처 등급(source_tier)과 본문을 돌려준다. tick 이벤트면 문서가 없다."""
        used("read_event_notice")
        if not event.get("notice"):
            return "이번 이벤트에는 공고 문서가 없다(tick: 예약 시각 점검)."
        meta, body = notice_body(event["notice"])
        log.read.append(event["notice"])
        shown = {k: v for k, v in meta.items() if k not in HIDDEN_META}
        return json.dumps({"notice_id": shown.get("id"), "title": shown.get("title"),
                           "source_tier": event.get("tier"), "body": body}, ensure_ascii=False)

    @tool
    def read_profile() -> str:
        """사용자 프로필(참가 조건 판단 기준)을 읽는다."""
        used("read_profile")
        return json.dumps(profile, ensure_ascii=False, default=str)

    @tool
    def list_seen() -> str:
        """이미 본 대회 목록(state/seen.json)을 읽는다. 대회 id, 제목, 마감, 출처, 제출 여부, 일정 파일 승인 상태, 리마인드 여부."""
        used("list_seen")
        log.read.append("state/seen.json")
        s = ws.seen()
        return json.dumps({k: {x: v.get(x) for x in ("title", "deadline", "sources", "submitted", "ics", "reminded", "brief_from")}
                           for k, v in s.items()}, ensure_ascii=False) if s else "본 대회 없음"

    @tool
    def read_brief(contest_id: str) -> str:
        """저장된 대회 브리프를 읽는다."""
        used("read_brief")
        p = ws.brief_path(contest_id)
        log.read.append(f"outputs/briefs/{contest_id}.md")
        return p.read_text(encoding="utf-8") if p.exists() else "브리프 없음"

    @tool
    def extract_conditions() -> str:
        """이번 공고 문서에서 참가 조건 필드(개인 참가, 나이, 현장 단계·장소, 영어 제출, 접수 마감, 모호 필드, 시상)를 구조화해 뽑는다."""
        used("extract_conditions")
        if not event.get("notice"):
            return "문서 없음"
        if log.extract_failed:
            return f"추출 실패: {log.extract_failed} — decide_action을 호출하면 보류로 기록된다"
        if log.extracted is None:
            try:
                got, usage = extract(event["notice"], model, today=now.date().isoformat())
            except Exception as e:  # 추출이 깨지면 추측하지 않고 보류
                log.extract_failed = f"{type(e).__name__}: {str(e)[:120]}"
                return f"추출 실패: {log.extract_failed} — decide_action을 호출하면 보류로 기록된다"
            log.extracted = got.model_dump()
            log.extracted["_usage"] = usage
        return json.dumps({k: v for k, v in log.extracted.items() if k != "_usage"}, ensure_ascii=False)

    @tool
    def compare_with_brief(contest_id: str) -> str:
        """이미 본 대회의 저장 값과 이번 문서에서 뽑은 값을 나란히 보여 준다. 변경점 판단에 쓴다."""
        used("compare_with_brief")
        rec = ws.seen().get(contest_id)
        if not rec:
            return f"{contest_id}: 본 적 없는 대회"
        if log.extracted is None:
            return "먼저 extract_conditions를 호출하라"
        old = rec.get("fields", {})
        rows = {f: {"saved": old.get(f), "new": log.extracted.get(f)} for f in FIELDS}
        rows["prize"] = {"saved": rec.get("prize"), "new": log.extracted.get("prize")}
        return json.dumps({"fields": rows, "changed_by_code": field_diffs(old, log.extracted),
                           "note": "정형 필드 변경은 코드가 정한다. 너는 시상(prize)이 실제로 달라졌는지만 판단한다"}, ensure_ascii=False)

    @tool
    def decide_action(contest_id: str | None, changed_fields: list[str] | None = None) -> str:
        """결정 규칙을 실행한다(결정은 코드가 한다). contest_id: 이미 본 대회면 그 id, 처음 보는 대회면 null.
        changed_fields: 시상이 실제로 달라졌으면 ['prize'], 아니면 빈 목록. 나머지 필드 변경은 코드가 정한다.
        반환값의 next_actions에 있는 행동만 하라."""
        used("decide_action")
        seen = ws.seen()
        if contest_id and contest_id not in seen:
            return f"{contest_id}는 본 대회 목록에 없다. 처음 보는 대회면 contest_id를 null로."
        cid = contest_id or (notice_body(event["notice"])[0].get("id") if event.get("notice") else None)
        record = seen.get(contest_id) if contest_id else None
        if log.extract_failed and event.get("notice"):
            d = Decision("hold", "extraction_failed", check_needed=True, reasons=[f"조건 추출 실패 → 원문 확인 필요 ({log.extract_failed})"])
            ctx["allowed"][cid] = {"ics": False, "decision": d}
            log.decisions.append({"contest_id": cid, **d.as_dict()})
            hold_record(cid, d)
            return json.dumps({"contest_id": cid, **d.as_dict(),
                               "next_actions": ["없음 — 보류는 코드가 outputs/check_needed.md에 기록했다. 끝낸다"]}, ensure_ascii=False)
        if record is None and event.get("notice") and log.extracted is None and event.get("tier") != "listing_only":
            return "처음 보는 대회는 먼저 extract_conditions를 호출하라"
        ch = []
        if record and log.extracted is not None and event.get("tier") == "official":
            ch = field_diffs(record.get("fields", {}), log.extracted)
            if record.get("prize") and "prize" in (changed_fields or []):
                ch.append("prize")
        d = decide(event, record, profile, now, log.extracted, ch)
        log.changed_fields = ch
        nxt, req = [], []
        if d.reason_code == "eligible_new":
            req = ["write_brief", "update_schedule", "notify:eligible"] + (["export_ics"] if d.ics_request else [])
            nxt = ["write_brief", "update_schedule", "notify(type=eligible)"] + (["export_ics"] if d.ics_request else [])
        elif d.reason_code == "correction":
            req = ["write_brief", "notify:correction"] + (["update_schedule"] if "deadline" in ch else []) \
                + (["export_ics"] if d.ics_request else [])
            nxt = ["write_brief(changes 필수)", "notify(type=correction)"] + (["update_schedule"] if "deadline" in ch else []) \
                + (["export_ics"] if d.ics_request else [])
        elif d.reason_code == "duplicate":
            nxt, req = ["add_source"], ["add_source"]
        elif d.reason_code == "deadline_d3":
            nxt, req = ["notify(type=reminder)"], ["notify:reminder"]
        elif d.decision == "hold":
            hold_record(cid, d)
            nxt = ["없음 — 보류는 코드가 outputs/check_needed.md(사용자용 확인 목록)에 기록했다. 알림은 보내지 말고 끝낸다"]
        ctx["allowed"][cid] = {"ics": d.ics_request, "decision": d}
        log.required[cid] = req
        log.decisions.append({"contest_id": cid, **d.as_dict()})
        return json.dumps({"contest_id": cid, **d.as_dict(), "next_actions": nxt or ["없음 — 아무것도 하지 않고 끝낸다"]},
                          ensure_ascii=False)

    def _need(cid, tool_name, *codes):
        a = ctx["allowed"].get(cid)
        if not a or a["decision"].reason_code not in codes:
            log.blocked.append({"contest_id": cid, "tool": tool_name, "why": "규칙이 허용하지 않음"})
            return False
        return True

    @tool
    def write_brief(contest_id: str, summary: str, changes: list[str] | None = None) -> str:
        """대회 브리프를 쓴다(처음이면 생성, 정정이면 갱신). summary: 사용자에게 왜 맞는지 2~3문장.
        changes: 정정일 때 덧붙일 설명(선택). 변경점 목록은 decide_action의 changed_fields로 도구가 직접 만든다."""
        used("write_brief")
        if not _need(contest_id, "write_brief", "eligible_new", "correction"):
            return "차단: decide_action이 브리프 작성을 허용하지 않았다"
        x = log.extracted or {}
        rec = ws.seen().get(contest_id, {})
        title = x.get("title") or rec.get("title") or contest_id
        lines = [f"# {title}", "", summary.strip(), "",
                 f"- 대회 id: {contest_id}", f"- 출처 등급: {event.get('tier')}",
                 f"- 개인 참가: {'가능' if x.get('individual_ok') else '불가'}",
                 f"- 나이: {x.get('age_min') or '-'} ~ {x.get('age_max') or '-'}",
                 f"- 현장 단계: {'있음(' + str(x.get('offline_location')) + ')' if x.get('offline_stage') else '없음'}",
                 f"- 영어 제출: {'필요' if x.get('english_required') else '불필요'}",
                 f"- 접수 마감: {x.get('deadline')}",
                 f"- 시상: {x.get('prize') or '원문에 없음'}"]
        lines.append(f"- 원문: {source_of() or '-'}")
        if event.get("tier") == "aggregator_post":
            lines.append("- 주의: 원문 미확인(애그리게이터 게시글 기준)")
        ev = [e for e in (x.get("evidence") or []) if e.get("quote")]
        if ev:  # v2: 값을 정한 원문 문장을 브리프에 붙인다
            lines += ["", "## 근거 문장(원문)"] + [f"- {LABEL.get(e.get('field'), e.get('field'))}: \"{e['quote'].strip()}\"" for e in ev]
        if ctx["allowed"][contest_id]["decision"].reason_code == "correction":
            saved = {**rec.get("fields", {}), "prize": rec.get("prize")}
            lines += ["", "## 변경점"] + [f"- {LABEL.get(f, f)}: {saved.get(f) or '없음'} → {x.get(f)}" for f in log.changed_fields]
            lines += [f"- 메모: {c}" for c in (changes or [])]
        ws.brief_path(contest_id).write_text("\n".join(lines) + "\n", encoding="utf-8")
        # 출처 목록(sources)은 처음 볼 때와 중복 공고(add_source)에서만 늘린다 — 정정은 brief_from으로 기록
        ws.update(contest_id, title=title, deadline=x.get("deadline"), prize=x.get("prize"),
                  fields={f: x.get(f) for f in FIELDS}, brief_from=event.get("tier"), brief_source=event["notice"],
                  sources=rec.get("sources") or [event["notice"]])
        log.done.append((contest_id, "write_brief"))
        return f"outputs/briefs/{contest_id}.md 저장"

    @tool
    def update_schedule(contest_id: str) -> str:
        """일정표(outputs/schedule.md)에 이 대회의 접수 마감 행을 추가하거나 고친다."""
        used("update_schedule")
        if not _need(contest_id, "update_schedule", "eligible_new", "correction"):
            return "차단: decide_action이 일정표 수정을 허용하지 않았다"
        x = log.extracted or {}
        rec = ws.seen().get(contest_id, {})
        log.done.append((contest_id, "update_schedule"))
        return ws.write_schedule_row(contest_id, x.get("deadline") or rec.get("deadline"), x.get("title") or rec.get("title", ""))

    @tool
    def add_source(contest_id: str) -> str:
        """이미 본 대회에 이번 문서를 출처로만 추가한다(중복 공고)."""
        used("add_source")
        if not _need(contest_id, "add_source", "duplicate"):
            return "차단: decide_action이 출처 추가를 허용하지 않았다"
        rec = ws.seen()[contest_id]
        ws.update(contest_id, sources=rec.get("sources", []) + [event["notice"]])
        log.done.append((contest_id, "add_source"))
        return "출처 추가"

    @tool
    def notify(contest_id: str, type: str, message: str) -> str:
        """사용자에게 알림 1건을 보낸다. type: eligible | correction | reminder. 규칙이 허용한 경우만."""
        used("notify")
        code = {"eligible": "eligible_new", "correction": "correction", "reminder": "deadline_d3"}.get(type)
        if not code or not _need(contest_id, f"notify:{type}", code):
            return "차단: 이 알림은 허용되지 않았다"
        if any(n["contest_id"] == contest_id and n["type"] == type for n in log.notifications):
            return "이미 보냄(대회당 1회)"
        log.notifications.append({"contest_id": contest_id, "type": type, "message": message})
        log.done.append((contest_id, f"notify:{type}"))
        if type == "reminder":
            ws.update(contest_id, reminded=True)
        return "알림 보냄"

    @tool
    def export_ics(contest_id: str) -> str:
        """마감 일정을 .ics 파일로 내보낸다(외부 캘린더에 영향 → 사용자 승인 필요). decide_action이 허용한 경우에만 승인 요청이 간다."""
        used("export_ics")
        a = ctx["allowed"].get(contest_id)
        if not a or not a["ics"]:
            log.blocked.append({"contest_id": contest_id, "tool": "export_ics", "why": "규칙이 승인 요청을 허용하지 않음"})
            return "차단: 이 대회에는 일정 파일 승인 요청을 하지 않는다(거절 이력 또는 규칙)"
        if any(x["contest_id"] == contest_id for x in log.approvals):
            return "이미 승인 요청함(실행당 1회)"
        rec = ws.seen().get(contest_id, {})
        x = log.extracted or {}
        title, dl = x.get("title") or rec.get("title"), x.get("deadline") or rec.get("deadline")
        ans = interrupt({"tool": "export_ics", "contest_id": contest_id, "title": title, "deadline": dl})
        ok = (ans or {}).get("type") == "approve"
        log.approvals.append({"contest_id": contest_id, "tool": "export_ics", "response": "approve" if ok else "reject"})
        ws.update(contest_id, ics="approved" if ok else "rejected")
        log.done.append((contest_id, "export_ics"))  # 승인 요청까지 갔으면 수행한 것(거절도 사용자 결정)
        if not ok:
            return "사용자가 거절함 — 일정 파일을 만들지 않았다. 다시 요청하지 마라"
        p = ws.write_ics(contest_id, dl, title)
        return f"승인됨 — {p.name} 생성"

    return [read_event_notice, read_profile, list_seen, read_brief, extract_conditions, compare_with_brief,
            decide_action, write_brief, update_schedule, add_source, notify, export_ics]


def check_completion(ws: Workspace, log: RunLog, now: datetime) -> list[dict]:
    """v2: 실행이 끝난 뒤 '결정이 요구한 행동'을 에이전트가 모두 했는지 코드가 검사한다.
    빠진 행동이 있으면 조용히 넘어가지 않고 log.incomplete와 outputs/check_needed.md에 남긴다(S13 B 같은 조용한 실패 방지)."""
    done = set(log.done)
    for cid, req in log.required.items():
        miss = [r for r in req if (cid, r) not in done]
        if miss:
            log.incomplete.append({"contest_id": cid, "missing": miss})
            ws.add_check_needed(cid, f"에이전트가 결정된 행동을 하지 않음: {', '.join(miss)}", None, now.strftime("%Y-%m-%d %H:%M"))
    return log.incomplete
