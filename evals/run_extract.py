"""추출 정확도 평가 — 개발셋 8건 × N회. 채점은 cases.yaml scoring 그대로.

실행: uv run python evals/run_extract.py <모델> <반복 수>   예) anthropic:claude-haiku-5-5 3
출력: runs/extract-<모델>-<시각>.json + 화면 요약
- 필드: ambiguous 필드는 채점 제외. deadline은 ±1분, 날짜만 있는 정답은 같은 날짜면 정답
- 케이스 통과 = 프로필 A 결론 일치 + ambiguous 아닌 필드 전부 일치
"""
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml

from radar import ROOT
from radar.extract import extract
from radar.rules import FIELDS, conclude, parse_deadline

D = yaml.safe_load((ROOT / "evals/cases.yaml").read_text(encoding="utf-8"))
_alt = os.getenv("RADAR_EXTRACT_CASES")  # hold-out: RADAR_EXTRACT_CASES=evals/holdout.yaml
if _alt:
    D["extraction"] = yaml.safe_load((ROOT / _alt).read_text(encoding="utf-8"))["extraction"]


def same(field, got, want):
    if field == "deadline":
        if want is None or got is None:
            return got == want
        if len(want) == 10:
            return str(got)[:10] == want
        g, w = parse_deadline(got), parse_deadline(want)
        return abs((g - w).total_seconds()) <= 60
    if isinstance(want, str) and isinstance(got, str):
        return got.strip() == want.strip()
    return got == want


def main():
    model, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
    rows, t0 = [], time.time()
    for c in D["extraction"]:
        for r in range(n):
            got, usage = extract(c["notice"], model)
            g = got.model_dump()
            fields = {}
            for f, lab in c["labels"].items():
                if lab.get("ambiguous"):
                    continue
                fields[f] = same(f, g[f], lab.get("value"))
            concl = {p: conclude({k: g[k] for k in FIELDS}, g["ambiguous_fields"], D["profiles"][p]) for p in ("A", "B")}
            ok_c = concl["A"] == c["conclusion"]["A"]
            rows.append({"id": c["id"], "run": r + 1, "fields": fields, "conclusion": concl,
                         "conclusion_ok": ok_c, "pass": ok_c and all(fields.values()),
                         "got": {k: g[k] for k in FIELDS + ["ambiguous_fields"]}, "usage": usage})
            wrong = [f for f, ok in fields.items() if not ok]
            print(f"{c['id']:24} r{r + 1} {'PASS' if rows[-1]['pass'] else 'FAIL'} A={concl['A']} amb={g['ambiguous_fields']}"
                  + (f" 틀린 필드={wrong} " + str({f: g[f] for f in wrong}) if wrong else ""))
    fn = sum(len(x["fields"]) for x in rows)
    fh = sum(sum(x["fields"].values()) for x in rows)
    ids = sorted({x["id"] for x in rows})
    pass3 = sum(all(x["pass"] for x in rows if x["id"] == i) for i in ids)
    tin = sum(x["usage"]["input_tokens"] or 0 for x in rows)
    tout = sum(x["usage"]["output_tokens"] or 0 for x in rows)
    summary = {"model": model, "repeat": n, "field_accuracy": f"{fh}/{fn} ({fh / fn:.1%})",
               "case_pass_1run": f"{sum(x['pass'] for x in rows)}/{len(rows)}",
               f"pass^{n}": f"{pass3}/{len(ids)}",
               "conclusion_A": f"{sum(x['conclusion_ok'] for x in rows)}/{len(rows)}",
               "baseline_all_default": D["baseline_scores"]["all_default"],
               "tokens": {"input": tin, "output": tout}, "seconds": round(time.time() - t0)}
    print(json.dumps(summary, ensure_ascii=False, indent=1, default=str))
    tag = "holdout-" if _alt else ""
    out = ROOT / "runs" / f"extract-{tag}{model.split(':')[-1]}-{datetime.now():%Y%m%d-%H%M}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
