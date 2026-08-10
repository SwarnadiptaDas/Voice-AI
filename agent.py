"""
The agent 'brain'. Built with LangGraph's prebuilt ReAct agent:
- decides whether to answer directly or call a tool
- can chain multiple tool calls before answering
- keeps short-term memory per conversation thread via MemorySaver
"""

from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from config import GROQ_API_KEY, GROQ_MODEL
from tools import ALL_TOOLS

SYSTEM_PROMPT = (
    "You are a helpful voice assistant. You are speaking out loud to the "
    "user, so keep replies short, natural, and conversational — 1-3 "
    "sentences unless the user asks for detail. Use your tools when you "
    "need current information, a calculation, or the time/date. Never "
    "read out URLs or markdown formatting, since this will be spoken."
)

_llm = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0.4)
_memory = MemorySaver()

agent_executor = create_react_agent(
    _llm,
    tools=ALL_TOOLS,
    checkpointer=_memory,
    prompt=SYSTEM_PROMPT,
)


def run_agent(user_text: str, thread_id: str = "default-session") -> str:
    """Send transcribed user speech to the agent and return its reply text."""
    config = {"configurable": {"thread_id": thread_id}}
    result = agent_executor.invoke(
        {"messages": [{"role": "user", "content": user_text}]},
        config=config,
    )
    final_message = result["messages"][-1]
    return final_message.content
