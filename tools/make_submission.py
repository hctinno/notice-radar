"""AIFactory 제출용 ZIP 하나를 만든다(제출 화면은 파일 1개 + 메모만 받는다).

사용: uv run python tools/make_submission.py <출품 저장소 고정 커밋 해시>
결과: dist/알리바바_공고레이더_제출.zip  (dist/는 git 제외)
담는 것: 설명서 PDF, 3분 영상, 핵심 실행 기록(runs/key), README, 제출안내.md(저장소·커밋·실행 방법)
키·.env가 섞이면 만들지 않고 멈춘다.
"""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/hctinno/notice-radar"
OUT = ROOT / "dist" / "알리바바_공고레이더_제출.zip"
FILES = [
    ("docs/설명서.pdf", "1_설명서.pdf"),
    ("video/out/공고레이더-데모.mp4", "2_데모영상.mp4"),
    ("README.md", "3_README.md"),
]
SECRET = re.compile(rb"sk-ant-[A-Za-z0-9_-]{10,}|lsv2_[A-Za-z0-9_]{10,}|ANTHROPIC_API_KEY\s*=\s*\S+")


def main() -> None:
    if len(sys.argv) != 2 or not re.fullmatch(r"[0-9a-f]{7,40}", sys.argv[1]):
        sys.exit("사용: make_submission.py <고정 커밋 해시>")
    commit = sys.argv[1]
    entries = [(ROOT / src, arc) for src, arc in FILES]
    entries += [(p, f"4_핵심실행기록/{p.name}") for p in sorted((ROOT / "runs" / "key").iterdir()) if p.is_file()]
    for path, arc in entries:
        if not path.exists():
            sys.exit(f"없음: {path}")
        if path.suffix != ".mp4" and SECRET.search(path.read_bytes()):
            sys.exit(f"키로 보이는 문자열이 있어 중단: {arc}")
    guide = (
        "# 공고 레이더 — 제출 안내 (팀 알리바바)\n\n"
        f"- 소스 저장소: {REPO}\n- 고정 커밋: `{commit}`\n"
        "- 구성: 1_설명서.pdf(10쪽) · 2_데모영상.mp4(2:52) · 3_README.md · 4_핵심실행기록/(행동·침묵·보류·승인 거절)\n"
        "- 키 없이 확인: `uv sync` → `uv run pytest`, `4_핵심실행기록/README.md`의 표\n"
        "- 키로 재현: `.env`에 ANTHROPIC_API_KEY → `uv run python -m radar.demo --auto`(약 $1.2). 제출물에는 키가 없다\n"
    )
    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("0_제출안내.md", guide)
        for path, arc in entries:
            z.write(path, arc)
    print(f"{OUT} {OUT.stat().st_size / 1e6:.1f} MB, 파일 {len(entries) + 1}개")


if __name__ == "__main__":
    main()
