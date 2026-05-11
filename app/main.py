import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sse_starlette.sse import EventSourceResponse

from .agent import ReactAgent
from .memory import add_message, clear_history, get_history

load_dotenv()

app = FastAPI(title="AI Research Assistant")

_base = os.path.dirname(__file__)
app.mount("/static", StaticFiles(directory=os.path.join(_base, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(_base, "templates"))

agent = ReactAgent()


@app.get("/")
async def index(request: Request):
    demo = agent.demo_mode
    return templates.TemplateResponse(request, "index.html", {"demo": demo})


@app.get("/stream")
async def stream(request: Request, query: str, session_id: str = "default"):
    history = get_history(session_id)

    async def event_generator():
        final_answer = ""
        async for step in agent.run(query, history):
            if step.type == "final_answer":
                final_answer = step.content
            yield {"data": step.model_dump_json()}

        add_message(session_id, "user", query)
        if final_answer:
            add_message(session_id, "assistant", final_answer)

    return EventSourceResponse(event_generator())


@app.post("/clear")
async def clear(session_id: str = "default"):
    clear_history(session_id)
    return JSONResponse({"status": "ok"})


@app.get("/history")
async def history(session_id: str = "default"):
    messages = get_history(session_id)
    return JSONResponse({"messages": [m.model_dump() for m in messages]})
