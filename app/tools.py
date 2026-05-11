import ast
import operator
from datetime import datetime


async def web_search(query: str) -> str:
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
        if not results:
            return "По запросу ничего не найдено."
        return "\n\n".join(
            f"[{r['title']}]\n{r['body']}\nСсылка: {r['href']}"
            for r in results
        )
    except Exception as e:
        return f"Ошибка поиска: {e}"


async def wikipedia_search(query: str) -> str:
    try:
        import wikipedia
        wikipedia.set_lang("ru")
        summary = wikipedia.summary(query, sentences=5)
        return summary
    except Exception:
        try:
            import wikipedia
            wikipedia.set_lang("en")
            summary = wikipedia.summary(query, sentences=5)
            return summary
        except Exception as e:
            return f"Статья не найдена: {e}"


_SAFE_OPS: dict = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant):
        if not isinstance(node.value, (int, float)):
            raise ValueError("Допустимы только числа")
        return float(node.value)
    if isinstance(node, ast.BinOp):
        op = _SAFE_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Операция не поддерживается: {type(node.op).__name__}")
        return op(_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp):
        op = _SAFE_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Операция не поддерживается: {type(node.op).__name__}")
        return op(_safe_eval(node.operand))
    raise ValueError(f"Неподдерживаемый тип выражения: {type(node).__name__}")


async def calculator(expression: str) -> str:
    try:
        tree = ast.parse(expression.strip(), mode="eval")
        result = _safe_eval(tree.body)
        if result == int(result):
            return str(int(result))
        return str(round(result, 10))
    except Exception as e:
        return f"Ошибка вычисления: {e}"


async def get_date(_: str = "") -> str:
    now = datetime.now()
    return now.strftime("%d %B %Y, %H:%M")


TOOLS: dict = {
    "search": web_search,
    "wikipedia": wikipedia_search,
    "calculator": calculator,
    "get_date": get_date,
}

TOOL_DESCRIPTIONS = """\
Доступные инструменты:
- search(query): поиск информации в интернете через DuckDuckGo
- wikipedia(query): получить краткую статью из Wikipedia по теме
- calculator(expression): вычислить математическое выражение (например: "15 * 7 + 3")
- get_date(): узнать текущую дату и время\
"""
