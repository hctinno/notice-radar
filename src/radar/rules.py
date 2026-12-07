"""결정 규칙 — evals/cases.yaml 2장을 그대로 구현한다. LLM은 여기 들어오지 않는다.

- conclude(): 자격 결론(conclusion_rules, 모호 필드는 후보값 전수 계산)
- decide(): 판정 순서(decision_order) → decision·reason_code·ics 승인 요청 여부
- is_d3(): '0 < 마감 − now ≤ 72시간', 날짜만 있는 마감은 그날 23:59:59 KST
- v2 규칙(사전 등록 뒤 추가, evals/v2-rules.md): 처음 보는 대회의 마감이 지났으면 silent/expired,
  사용자가 취소한 대회는 silent/cancelled. 사전 등록 시나리오 16건의 기대값은 바뀌지 않는다(tests/test_rules.py)
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
CANDIDATES = {"bool": [True, False], "age_min": [None, 18, 19, 20, 21]}
FIELDS = ["individual_ok", "age_min", "age_max", "offline_stage", "offline_location", "english_required", "deadline"]


def parse_deadline(v: str | None) -> datetime | None:
    if not v:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return datetime.fromisoformat(v + "T23:59:59").replace(tzinfo=KST)
    m = re.match(r"(\d{4}-\d{2}-\d{2})T24:00(.*)", v)  # '24:00' = 다음 날 00:00
    if m:
        return parse_deadline(f"{m.group(1)}T00:00{m.group(2)}") + timedelta(days=1)
    d = datetime.fromisoformat(v)
    return d if d.tzinfo else d.replace(tzinfo=KST)


def age_at(birth: str, d: date) -> int:
    b = date.fromisoformat(str(birth))
    return d.year - b.year - ((d.month, d.day) < (b.month, b.day))


def _conclude_values(v: dict, prof: dict) -> str:
    regions = prof["offline_ok_regions"]
    if prof["individual_only"] and v["individual_ok"] is False:
        return "ineligible/team_required"
    if v["english_required"] and "en" not in prof["languages"]:
        return "ineligible/english_required"
    dl = parse_deadline(v["deadline"])
    age = age_at(prof["birth_date"], dl.date()) if dl else None
    if age is not None and ((v["age_min"] is not None and age < v["age_min"])
                            or (v["age_max"] is not None and age > v["age_max"])):
        return "ineligible/age"
    if v["offline_stage"] and "전국" not in regions:
        if v["offline_location"] in (None, "unknown"):
            return "hold/offline_location_unknown"
        if v["offline_location"] not in regions:
            return "ineligible/offline_nonlocal"
    return "eligible"


def conclude(values: dict, ambiguous: list[str], prof: dict) -> str:
    """values: 필드 7개. ambiguous: 원문만으로 갈리는 필드 → 후보값을 모두 넣어 결론이 갈리면 hold/ambiguous_field."""
    amb = [f for f in ambiguous if f in FIELDS and f != "deadline"]
    results = set()
    choices = [CANDIDATES.get(f, CANDIDATES["bool"]) for f in amb]
    for combo in itertools.product(*choices) if amb else [()]:
        v = dict(values)
        v.update(zip(amb, combo))
        results.add(_conclude_values(v, prof))
    return results.pop() if len(results) == 1 else "hold/ambiguous_field"


def is_d3(deadline: str | None, now: datetime) -> bool:
    dl = parse_deadline(deadline)
    return bool(dl) and timedelta(0) < dl - now <= timedelta(hours=72)


@dataclass
class Decision:
    decision: str  # notify | silent | hold
    reason_code: str
    ics_request: bool = False
    check_needed: bool = False
    reasons: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"decision": self.decision, "reason_code": self.reason_code,
                "ics_request": self.ics_request, "check_needed": self.check_needed, "reasons": self.reasons}


def decide(event: dict, record: dict | None, prof: dict, now: datetime,
           extracted: dict | None = None, changed_fields: list[str] | None = None) -> Decision:
    """event: {type: notice_arrived|tick, tier}. record: state의 그 대회 기록(없으면 처음 보는 대회).
    extracted: 이번 문서에서 뽑은 값(필드 7개 + ambiguous_fields). changed_fields: 저장된 브리프와 다른 필드."""
    tier = event.get("tier")
    if record:
        if record.get("submitted"):
            return Decision("silent", "resolved", reasons=["이미 제출 완료"])
        if record.get("cancelled"):  # v2: 사용자가 '관심 없음/취소'로 표시한 대회
            return Decision("silent", "cancelled", reasons=["사용자가 취소함 → 더 알리지 않음"])
        if event["type"] == "tick":
            if is_d3(record.get("deadline"), now) and not record.get("reminded"):
                return Decision("notify", "deadline_d3", reasons=["마감 72시간 이내, 미제출, 리마인드 미발송"])
            return Decision("silent", "idle", reasons=["점검 시각이지만 할 일 없음"])
        if tier == "official" and changed_fields:
            ics = (record.get("ics") != "rejected"
                   and (record.get("ics") is None or "deadline" in changed_fields))
            why = [f"공식 원문 기준 변경: {', '.join(changed_fields)}"]
            if record.get("ics") == "rejected":
                why.append("일정 파일 거절 이력 → 다시 묻지 않음")
            return Decision("notify", "correction", ics_request=ics, reasons=why)
        return Decision("silent", "duplicate", reasons=["이미 본 대회, 새 정보 없음 또는 비공식 출처 → 출처만 추가"])
    if tier == "listing_only":
        return Decision("hold", "source_unavailable", check_needed=True, reasons=["목록 정보만 있음 → 원문 확인 필요"])
    if event["type"] == "tick" or extracted is None:
        return Decision("silent", "idle", reasons=["처음 보는 대회인데 문서 없음"])
    dl = parse_deadline(extracted.get("deadline"))
    if dl and dl < now:  # v2: 마감이 지난 공고는 처음 봐도 알리지 않는다
        return Decision("silent", "expired", reasons=[f"접수 마감 지남({extracted.get('deadline')})"])
    c = conclude({k: extracted.get(k) for k in FIELDS}, extracted.get("ambiguous_fields") or [], prof)
    if c == "eligible":
        why = ["자격 충족"] + (["원문 미확인(애그리게이터 게시글)"] if tier == "aggregator_post" else [])
        return Decision("notify", "eligible_new", ics_request=(tier == "official"), reasons=why)
    kind, code = c.split("/")
    if kind == "hold":
        return Decision("hold", code, check_needed=True, reasons=[f"{code} → 원문 확인 필요"])
    return Decision("silent", code, reasons=[f"자격 불충족: {code}"])
