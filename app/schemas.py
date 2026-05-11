from enum import Enum
from pydantic import BaseModel


class StepType(str, Enum):
    thought = "thought"
    tool_call = "tool_call"
    observation = "observation"
    final_answer = "final_answer"
    error = "error"


class AgentStep(BaseModel):
    type: StepType
    content: str
    tool_name: str | None = None


class ChatMessage(BaseModel):
    role: str
    content: str
