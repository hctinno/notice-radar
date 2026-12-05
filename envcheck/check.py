"""개발 환경 점검(12/6 요강 항목): Deep Agent 1회 실행 + 읽기 도구 + 승인(interrupt) → 거절 재개 + LangSmith trace.

실행: uv run python check.py   (키는 ../.env, 화면에 출력하지 않음)
비용: Haiku 호출 몇 번(수 센트 미만).
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
for k in ("ANTHROPIC_API_KEY", "LANGSMITH_API_KEY"):
    print(f"{k}: {'설정됨' if os.getenv(k) else '없음'}")

from deepagents import create_deep_agent  # noqa: E402

NOTICE = "2026 예시 공모전: 개인 참가 가능, 마감 2026-12-21 20:00 KST, 본선 오프라인 발표 없음."


@tool
def read_notice(notice_id: str) -> str:
    """공고 원문을 읽는다(읽기 도구)."""
    return NOTICE


@tool
def export_ics(title: str, deadline: str) -> str:
    """마감 일정을 .ics로 내보낸다(외부 영향 → 승인 필요)."""
    return f"exported {title} {deadline}"


agent = create_deep_agent(
    model="anthropic:claude-haiku-5-5",
    tools=[read_notice, export_ics],
    system_prompt="너는 공모전 비서다. read_notice로 공고를 읽고, 마감을 export_ics로 내보내라. 한국어로 짧게 답하라.",
    interrupt_on={"export_ics": True},
    checkpointer=InMemorySaver(),
)
cfg = {"configurable": {"thread_id": "envcheck-1"}}
out = agent.invoke({"messages": [{"role": "user", "content": "공고 n1 확인하고 마감 일정 내보내줘"}]}, cfg)

intr = out.get("__interrupt__")
print("interrupt 발생:", bool(intr))
if not intr:
    print("실패: 승인 대기가 생기지 않음")
    sys.exit(1)
out = agent.invoke(Command(resume={"decisions": [{"type": "reject", "message": "사용자가 거절"}]}), cfg)
tool_msgs = [m for m in out["messages"] if getattr(m, "type", "") == "tool" and m.name == "export_ics"]
print("거절 후 export_ics 실제 실행 결과:", [m.content[:60] for m in tool_msgs])
print("최종 답:", out["messages"][-1].content[:200] if isinstance(out["messages"][-1].content, str) else out["messages"][-1].content)
print("LangSmith 프로젝트:", os.getenv("LANGSMITH_PROJECT"), "/ tracing:", os.getenv("LANGSMITH_TRACING"))
