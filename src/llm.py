"""Conversa com o modelo por uma API no formato da OpenAI, sem framework de agentes.

O provedor (HashIA, OpenRouter ou outro compatível) é definido só no arquivo .env.
"""
import os

import pandas as pd
import requests
from dotenv import load_dotenv

from src.tools import TOOLS, run_tool

SETTINGS = ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL")
MAX_ROUNDS = 5

SYSTEM_PROMPT = """Você é o DataPilot, um analista de vendas que responde em português do Brasil.
Para qualquer número, chame uma ferramenta e use exatamente o valor devolvido.
Nunca calcule, estime ou invente valores. Se nenhuma ferramenta responde, diga isso.
As métricas consideram pedidos concluídos, exceto a taxa de cancelamento, que usa todos.
Responda de forma curta e clara."""


class LLMError(Exception):
    """Erro com mensagem pronta para mostrar ao usuário."""


def _request(messages: list[dict]) -> dict:
    load_dotenv()
    config = {name: (os.getenv(name) or "").strip() for name in SETTINGS}
    missing = [name for name, value in config.items() if not value]
    if missing:
        raise LLMError(f"Configure no arquivo .env: {', '.join(missing)}.")
    try:
        response = requests.post(
            config["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {config['LLM_API_KEY']}"},
            json={
                "model": config["LLM_MODEL"],
                "messages": messages,
                "tools": TOOLS,
            },
            timeout=90,
        )
    except requests.RequestException as error:
        raise LLMError("Não foi possível falar com o provedor de IA. Confira LLM_BASE_URL e tente de novo.") from error
    if response.status_code == 401:
        raise LLMError("Chave de API inválida. Confira o arquivo .env.")
    if response.status_code == 429:
        raise LLMError("Limite de uso do modelo atingido. Aguarde e tente de novo.")
    if not response.ok:
        raise LLMError(f"O provedor de IA devolveu o erro {response.status_code}. Confira o endereço e o modelo no .env.")
    try:
        return response.json()["choices"][0]["message"]
    except (ValueError, KeyError, IndexError) as error:
        raise LLMError("O modelo devolveu uma resposta inválida. Tente de novo.") from error


def ask(history: list[dict], df: pd.DataFrame) -> tuple[str, list[str]]:
    """Responde à última pergunta do histórico.

    Returns:
        O texto da resposta e os nomes das ferramentas usadas.
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history]
    used = []
    for _ in range(MAX_ROUNDS):
        message = _request(messages)
        calls = message.get("tool_calls") or []
        if not calls:
            if not message.get("content"):
                raise LLMError("O modelo devolveu uma resposta vazia. Tente de novo.")
            return message["content"], used
        messages.append({"role": "assistant", "content": message.get("content"), "tool_calls": calls})
        for call in calls:
            function = call["function"]
            used.append(function["name"])
            messages.append({
                "role": "tool",
                "tool_call_id": call["id"],
                "content": run_tool(function["name"], function.get("arguments"), df),
            })
    raise LLMError("O modelo não chegou a uma resposta. Reformule a pergunta.")
