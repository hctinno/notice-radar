"""작업 공간 — 상태(state/seen.json)와 산출물(outputs/)을 한 폴더에 둔다. 평가 실행마다 새 폴더를 쓴다.

state/seen.json: {contest_id: {title, deadline, prize, sources, submitted, ics, reminded, brief_from, fields}}
outputs/briefs/<contest_id>.md, outputs/schedule.md, outputs/ics/<contest_id>.ics
outputs/check_needed.md(v2) — 보류 건 목록. state의 submitted/cancelled는 사용자 입력(radar mark)
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from radar.rules import parse_deadline

SCHEDULE_HEAD = "| 대회 | 마감(KST) | 제목 |\n|---|---|---|\n"
CHECK_SEP = "|---|---|---|---|\n"
CHECK_HEAD = ("# 원문 확인 필요\n\n에이전트가 결정하지 못하고 보류한 대회입니다. 원문을 확인한 뒤 공식 원문으로 다시 넣거나 "
              "`radar mark <대회> submitted|cancelled`로 정리하세요.\n\n| 대회 | 사유 | 원문 | 기록 시각 |\n" + CHECK_SEP)


class Workspace:
    def __init__(self, root: Path):
        self.root = Path(root)
        (self.root / "state").mkdir(parents=True, exist_ok=True)
        (self.root / "outputs" / "briefs").mkdir(parents=True, exist_ok=True)
        (self.root / "outputs" / "ics").mkdir(parents=True, exist_ok=True)

    # 상태
    @property
    def seen_path(self) -> Path:
        return self.root / "state" / "seen.json"

    def seen(self) -> dict:
        return json.loads(self.seen_path.read_text(encoding="utf-8")) if self.seen_path.exists() else {}

    def save_seen(self, data: dict) -> None:
        self.seen_path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    def update(self, cid: str, **kw) -> dict:
        data = self.seen()
        rec = data.setdefault(cid, {"sources": [], "submitted": False, "ics": None, "reminded": False})
        rec.update(kw)
        self.save_seen(data)
        return rec

    # 산출물
    def brief_path(self, cid: str) -> Path:
        return self.root / "outputs" / "briefs" / f"{cid}.md"

    def write_schedule_row(self, cid: str, deadline: str | None, title: str) -> str:
        p = self.root / "outputs" / "schedule.md"
        rows = p.read_text(encoding="utf-8").splitlines()[2:] if p.exists() else []
        dl = parse_deadline(deadline)
        cell = dl.strftime("%Y-%m-%d %H:%M") if dl else "미정"
        new = f"| {cid} | {cell} | {title} |"
        rows = [r for r in rows if not r.startswith(f"| {cid} |")] + [new]
        rows.sort(key=lambda r: r.split("|")[2])
        p.write_text(SCHEDULE_HEAD + "\n".join(rows) + "\n", encoding="utf-8")
        return new

    def add_check_needed(self, cid: str, reason: str, source: str | None, when: str) -> str:
        """보류 건을 사용자가 볼 수 있는 목록(outputs/check_needed.md)에 남긴다. 같은 대회·사유는 한 줄."""
        p = self.root / "outputs" / "check_needed.md"
        rows = p.read_text(encoding="utf-8").split(CHECK_SEP, 1)[1].splitlines() if p.exists() else []
        reason = reason.replace("|", "/")
        new = f"| {cid} | {reason} | {source or '-'} | {when} |"
        rows = [r for r in rows if not r.startswith(f"| {cid} | {reason} |")] + [new]
        p.write_text(CHECK_HEAD + "\n".join(rows) + "\n", encoding="utf-8")
        return new

    def mark(self, cid: str, status: str) -> dict:
        """사용자 입력: submitted(제출 완료) 또는 cancelled(관심 없음·취소). 취소면 만들어 둔 .ics도 지운다."""
        rec = self.seen().get(cid)
        if rec is None:
            raise KeyError(f"{cid}: 본 대회 목록에 없음")
        if status == "submitted":
            return self.update(cid, submitted=True)
        if status == "cancelled":
            ics = self.root / "outputs" / "ics" / f"{cid}.ics"
            if ics.exists():
                ics.unlink()
            return self.update(cid, cancelled=True, ics="cancelled" if rec.get("ics") == "approved" else rec.get("ics"))
        raise ValueError(f"status는 submitted 또는 cancelled: {status}")

    def write_ics(self, cid: str, deadline: str, title: str) -> Path:
        dl = parse_deadline(deadline)
        stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
        body = "\r\n".join([
            "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//radar//KO", "BEGIN:VEVENT",
            f"UID:{cid}@radar", f"DTSTAMP:{stamp}", f"DTSTART;TZID=Asia/Seoul:{dl:%Y%m%dT%H%M%S}",
            f"SUMMARY:[마감] {title}", "BEGIN:VALARM", "TRIGGER:-P3D", "ACTION:DISPLAY",
            f"DESCRIPTION:{title} 마감 3일 전", "END:VALARM", "END:VEVENT", "END:VCALENDAR", ""])
        p = self.root / "outputs" / "ics" / f"{cid}.ics"
        p.write_text(body, encoding="utf-8")
        return p
