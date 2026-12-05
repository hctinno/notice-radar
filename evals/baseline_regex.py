"""정규식 마감 기준선 — LLM 없이 '접수·신청·마감' 줄에서 날짜 범위의 끝을 마감으로 잡는다.

실행: uv run python evals/baseline_regex.py   → 개발셋 8건의 마감 정확도(채점 규칙은 run_extract.same)
목적: LLM 추출이 '날짜 하나 찾기'보다 나은지 나란히 보여 준다(cases.yaml baselines.regex_deadline).
"""
import re
import sys

import yaml

from radar import ROOT
from radar.extract import notice_body

sys.path.insert(0, str(ROOT / "evals"))
from run_extract import same  # noqa: E402

D = yaml.safe_load((ROOT / "evals/cases.yaml").read_text(encoding="utf-8"))
KEY = re.compile(r"접수|신청|마감|deadline|Submission Period", re.I)
DATE = re.compile(r"(?:(20\d\d)\s*[.\-/년]\s*)?(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*[.일]?\s*(?:\([^)]*\))?\s*(?:(\d{1,2}):(\d{2}))?")


def regex_deadline(body: str, year: int = 2026) -> str | None:
    for line in body.splitlines():
        if not KEY.search(line):
            continue
        ms = list(DATE.finditer(line))
        if not ms:
            continue
        m = ms[1] if len(ms) > 1 else ms[0]  # 범위면 끝 날짜
        y = int(m.group(1) or (ms[0].group(1) or year))
        mo, d = int(m.group(2)), int(m.group(3))
        if not (1 <= mo <= 12 and 1 <= d <= 31):
            continue
        if m.group(4):
            h, mi = int(m.group(4)), m.group(5)
            if h == 24:
                return f"{y:04d}-{mo:02d}-{d + 1:02d}T00:{mi}+09:00"
            return f"{y:04d}-{mo:02d}-{d:02d}T{h:02d}:{mi}+09:00"
        return f"{y:04d}-{mo:02d}-{d:02d}"
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    hit = 0
    for c in D["extraction"]:
        _, body = notice_body(c["notice"])
        got, want = regex_deadline(body), c["labels"]["deadline"]["value"]
        ok = got is not None and same("deadline", got, want)
        hit += ok
        print(f"{c['id']:24} {'O' if ok else 'X'} 정규식={got} 정답={want}")
    print(f"정규식 마감 정확도 {hit}/{len(D['extraction'])}")


if __name__ == "__main__":
    main()
