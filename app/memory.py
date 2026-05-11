from collections import defaultdict
from .schemas import ChatMessage

_sessions: dict[str, list[ChatMessage]] = defaultdict(list)


def get_history(session_id: str) -> list[ChatMessage]:
    return list(_sessions[session_id])


def add_message(session_id: str, role: str, content: str) -> None:
    _sessions[session_id].append(ChatMessage(role=role, content=content))


def clear_history(session_id: str) -> None:
    _sessions[session_id].clear()
