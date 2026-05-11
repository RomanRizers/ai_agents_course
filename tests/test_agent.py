import pytest
from app.agent import ReactAgent
from app.schemas import StepType


@pytest.mark.asyncio
async def test_demo_mode_runs():
    import os
    os.environ["DEMO"] = "true"

    agent = ReactAgent()
    assert agent.demo_mode is True

    steps = []
    async for step in agent.run("Что такое AI-агент?", []):
        steps.append(step)

    assert len(steps) > 0
    types = [s.type for s in steps]
    assert StepType.final_answer in types


@pytest.mark.asyncio
async def test_demo_mode_has_all_step_types():
    import os
    os.environ["DEMO"] = "true"

    agent = ReactAgent()
    steps = []
    async for step in agent.run("Тестовый запрос", []):
        steps.append(step)

    types = {s.type for s in steps}
    assert StepType.thought in types
    assert StepType.tool_call in types
    assert StepType.final_answer in types


@pytest.mark.asyncio
async def test_memory_integration():
    from app.memory import add_message, clear_history, get_history

    clear_history("test_session")
    add_message("test_session", "user", "Привет")
    add_message("test_session", "assistant", "Здравствуйте!")

    history = get_history("test_session")
    assert len(history) == 2
    assert history[0].role == "user"
    assert history[1].content == "Здравствуйте!"

    clear_history("test_session")
    assert get_history("test_session") == []
