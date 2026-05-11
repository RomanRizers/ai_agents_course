import asyncio
import os
import re
from typing import AsyncGenerator

import openai
from dotenv import load_dotenv

from .schemas import AgentStep, ChatMessage, StepType
from .tools import TOOL_DESCRIPTIONS, TOOLS

load_dotenv()

SYSTEM_PROMPT = f"""Ты умный исследовательский ассистент. Всегда отвечай на русском языке.

{TOOL_DESCRIPTIONS}

Для решения задачи используй СТРОГО следующий формат (повторяй цикл сколько нужно):

Мысль: [твои рассуждения о следующем шаге]
Действие: [название инструмента]
Ввод: [аргумент для инструмента, или пусто для get_date]

После получения результата продолжай рассуждать. Когда ответ найден:

Мысль: Я теперь могу дать финальный ответ.
Финальный ответ: [подробный ответ пользователю]

Правила:
- Всегда начинай с Мысли
- Используй инструменты для получения актуальной информации
- Финальный ответ должен быть развёрнутым и полезным
- Никогда не выдумывай факты — используй инструменты
"""

DEMO_SCENARIOS: dict[str, list[AgentStep]] = {
    "default": [
        AgentStep(type=StepType.thought, content="Нужно найти информацию по запросу пользователя. Воспользуюсь поиском."),
        AgentStep(type=StepType.tool_call, content="AI агенты применение 2024", tool_name="search"),
        AgentStep(type=StepType.observation, content="[Что такое AI-агент]\nAI-агент — это автономная программа, которая использует большую языковую модель (LLM) для принятия решений и выполнения задач...\n\n[Применение AI-агентов]\nАгенты используются в: автоматизации задач, исследованиях, программировании, анализе данных..."),
        AgentStep(type=StepType.thought, content="Хорошие результаты найдены. Теперь уточню через Wikipedia для более академического определения."),
        AgentStep(type=StepType.tool_call, content="AI agent artificial intelligence", tool_name="wikipedia"),
        AgentStep(type=StepType.observation, content="Интеллектуальный агент — это агент, действующий рационально. В информатике интеллектуальный агент — автономная сущность, которая наблюдает через датчики и действует через исполнительные механизмы..."),
        AgentStep(type=StepType.thought, content="Теперь у меня достаточно информации для развёрнутого ответа."),
        AgentStep(type=StepType.final_answer, content="**AI-агент** — это автономная программная система, которая использует большую языковую модель (LLM) в качестве «мозга» для восприятия окружающей среды, принятия решений и выполнения действий.\n\n**Ключевые компоненты:**\n- **LLM** — языковая модель для рассуждений и генерации ответов\n- **Инструменты** — функции для взаимодействия с миром (поиск, код, API)\n- **Память** — хранение контекста разговора и фактов\n- **Планировщик** — декомпозиция сложных задач\n\n**Применения:** автоматизация research, написание кода, анализ данных, поддержка клиентов, научные исследования."),
    ]
}


class ReactAgent:
    def __init__(self) -> None:
        self.demo_mode = os.getenv("DEMO", "false").lower() == "true" or not os.getenv("OPENROUTER_API_KEY")
        if not self.demo_mode:
            self.client = openai.AsyncOpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=os.getenv("OPENROUTER_API_KEY"),
            )
        self.model = os.getenv("MODEL", "meta-llama/llama-3.1-8b-instruct:free")

    async def run(self, query: str, history: list[ChatMessage]) -> AsyncGenerator[AgentStep, None]:
        if self.demo_mode:
            async for step in self._run_demo(query):
                yield step
            return
        async for step in self._run_real(query, history):
            yield step

    async def _run_demo(self, query: str) -> AsyncGenerator[AgentStep, None]:
        steps = DEMO_SCENARIOS["default"]
        steps[0] = AgentStep(type=StepType.thought, content=f"Анализирую запрос: «{query}». Нужно найти актуальную информацию.")
        steps[1] = AgentStep(type=StepType.tool_call, content=query[:60], tool_name="search")
        for step in steps:
            await asyncio.sleep(0.6)
            yield step

    async def _run_real(self, query: str, history: list[ChatMessage]) -> AsyncGenerator[AgentStep, None]:
        messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
        for msg in history[-8:]:
            messages.append({"role": msg.role, "content": msg.content})
        messages.append({"role": "user", "content": query})

        max_steps = 8
        for _ in range(max_steps):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.1,
                    max_tokens=1024,
                )
            except Exception as e:
                yield AgentStep(type=StepType.error, content=str(e))
                return

            text = response.choices[0].message.content or ""
            messages.append({"role": "assistant", "content": text})

            final_match = re.search(r"Финальный ответ:\s*(.*)", text, re.DOTALL)
            thought_match = re.search(r"Мысль:\s*(.*?)(?=Действие:|Финальный ответ:|$)", text, re.DOTALL)
            action_match = re.search(r"Действие:\s*(\w+)", text)
            input_match = re.search(r"Ввод:\s*(.*?)(?:\n[А-ЯA-Z]|$)", text, re.DOTALL)

            if thought_match and thought_match.group(1).strip():
                yield AgentStep(type=StepType.thought, content=thought_match.group(1).strip())

            if final_match:
                yield AgentStep(type=StepType.final_answer, content=final_match.group(1).strip())
                return

            if action_match:
                tool_name = action_match.group(1).strip().lower()
                tool_input = input_match.group(1).strip() if input_match else ""

                yield AgentStep(type=StepType.tool_call, content=tool_input, tool_name=tool_name)

                tool_fn = TOOLS.get(tool_name)
                if tool_fn is None:
                    result = f"Инструмент '{tool_name}' не найден."
                else:
                    try:
                        result = await tool_fn(tool_input)
                    except Exception as e:
                        result = f"Ошибка выполнения: {e}"

                yield AgentStep(type=StepType.observation, content=result)
                messages.append({"role": "user", "content": f"Наблюдение: {result}"})
            else:
                yield AgentStep(type=StepType.final_answer, content=text.strip())
                return

        yield AgentStep(type=StepType.final_answer, content="Превышено максимальное число шагов рассуждения.")
