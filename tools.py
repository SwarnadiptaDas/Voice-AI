"""
Tools the agent can call. This is the 'agentic' part of the project —
the LLM decides WHEN and WHICH of these to invoke based on the user's
spoken request, instead of just replying with text.
"""

import ast
import operator
from datetime import datetime

from langchain_core.tools import tool
from duckduckgo_search import DDGS


@tool
def get_current_time() -> str:
    """Get the current date and time. Use this when the user asks what
    time or date it is."""
    return datetime.now().strftime("%A, %d %B %Y, %I:%M %p")


@tool
def web_search(query: str) -> str:
    """Search the web for up-to-date information (news, facts, current
    events, anything the agent doesn't already know). Input should be a
    concise search query string."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
        if not results:
            return "No results found."
        formatted = []
        for r in results:
            formatted.append(f"{r.get('title', '')}: {r.get('body', '')}")
        return "\n".join(formatted)
    except Exception as e:
        return f"Search failed: {e}"


# Safe arithmetic evaluator (no eval()) for the calculator tool
_ALLOWED_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.Mod: operator.mod,
}


def _safe_eval(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported expression")


@tool
def calculator(expression: str) -> str:
    """Evaluate a basic math expression, e.g. '23 * 7 + 1'. Use this for
    any arithmetic the user asks for by voice."""
    try:
        tree = ast.parse(expression, mode="eval").body
        result = _safe_eval(tree)
        return str(result)
    except Exception as e:
        return f"Could not evaluate expression: {e}"


ALL_TOOLS = [get_current_time, web_search, calculator]
