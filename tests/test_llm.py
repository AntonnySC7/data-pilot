"""Testa o ciclo de ferramentas com respostas simuladas, sem gastar a cota da API."""
import json

import pandas as pd
import pytest

from src import llm, metrics
from src.preprocess import CLEAN_PATH
from src.tools import TOOLS, run_tool


@pytest.fixture
def df():
    return pd.read_csv(CLEAN_PATH, sep=";", decimal=",")


def test_tool_matches_dashboard(df):
    result = json.loads(run_tool("receita_total", "{}", df))
    assert result["receita_total"] == metrics.format_brl(metrics.total_revenue(df))


def test_every_tool_runs(df):
    for tool in TOOLS:
        function = tool["function"]
        args = {"dimensao": "produto"} if function["parameters"]["required"] else {}
        assert "erro" not in json.loads(run_tool(function["name"], json.dumps(args), df))


@pytest.mark.parametrize("name, args", [
    ("nao_existe", "{}"),
    ("receita_total", "isto nao e json"),
    ("receita_total", '{"categoria": "Brinquedos"}'),
    ("receita_total", '{"mes": "1999-01"}'),
    ("ranking_receita", "{}"),
])
def test_bad_call_returns_error(df, name, args):
    assert "erro" in json.loads(run_tool(name, args, df))


def test_ask_runs_requested_tool(df, monkeypatch):
    sent = []
    replies = iter([
        {"content": None, "tool_calls": [{
            "id": "call_1", "type": "function",
            "function": {"name": "total_pedidos", "arguments": "{}"},
        }]},
        {"content": "Resposta final"},
    ])

    def fake_request(messages):
        sent.append(list(messages))
        return next(replies)

    monkeypatch.setattr(llm, "_request", fake_request)
    answer, used = llm.ask([{"role": "user", "content": "Quantos pedidos?"}], df)
    assert (answer, used) == ("Resposta final", ["total_pedidos"])
    assert json.loads(sent[1][-1]["content"]) == {"pedidos_concluidos": metrics.total_orders(df)}


def test_missing_key(df, monkeypatch):
    monkeypatch.setattr(llm, "load_dotenv", lambda: None)
    for name in llm.SETTINGS:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(llm.LLMError, match="LLM_API_KEY"):
        llm.ask([{"role": "user", "content": "Oi"}], df)


@pytest.mark.parametrize("base_url", ["https://exemplo.com/v1", "https://exemplo.com/v1/"])
def test_provider_comes_from_env(df, monkeypatch, base_url):
    monkeypatch.setattr(llm, "load_dotenv", lambda: None)
    monkeypatch.setenv("LLM_BASE_URL", base_url)
    monkeypatch.setenv("LLM_API_KEY", "chave-teste")
    monkeypatch.setenv("LLM_MODEL", "modelo-teste")
    sent = {}

    class FakeResponse:
        status_code = 200
        ok = True

        def json(self):
            return {"choices": [{"message": {"content": "Olá"}}]}

    def fake_post(url, **kwargs):
        sent.update(url=url, **kwargs)
        return FakeResponse()

    monkeypatch.setattr(llm.requests, "post", fake_post)
    assert llm.ask([{"role": "user", "content": "Oi"}], df) == ("Olá", [])
    assert sent["url"] == "https://exemplo.com/v1/chat/completions"
    assert sent["headers"]["Authorization"] == "Bearer chave-teste"
    assert sent["json"]["model"] == "modelo-teste"
