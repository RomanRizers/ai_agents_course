import pytest
from app.tools import calculator, get_date, web_search, wikipedia_search


@pytest.mark.asyncio
async def test_calculator_basic():
    assert await calculator("2 + 2") == "4"
    assert await calculator("10 * 5") == "50"
    assert await calculator("100 / 4") == "25"


@pytest.mark.asyncio
async def test_calculator_complex():
    assert await calculator("2 ** 10") == "1024"
    assert await calculator("15 * 7 + 3") == "108"


@pytest.mark.asyncio
async def test_calculator_error():
    result = await calculator("import os")
    assert "Ошибка" in result


@pytest.mark.asyncio
async def test_get_date():
    result = await get_date()
    assert len(result) > 5
    assert "202" in result


@pytest.mark.asyncio
async def test_web_search_returns_string():
    result = await web_search("Python programming language")
    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.asyncio
async def test_wikipedia_returns_string():
    result = await wikipedia_search("Python programming")
    assert isinstance(result, str)
    assert len(result) > 0
