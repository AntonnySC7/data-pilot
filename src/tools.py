"""Ferramentas que o modelo pode chamar. O Python calcula; a IA só explica."""
import json

import pandas as pd

from src import metrics

DIMENSIONS = ["produto", "categoria", "cidade", "canal"]

FILTERS = {
    "categoria": {
        "type": "string",
        "description": "Categoria do produto, ex.: Móveis. Omita para todas.",
    },
    "mes": {
        "type": "string",
        "description": "Mês no formato AAAA-MM, ex.: 2025-03. Omita para todo o período.",
    },
}


def _revenue(df):
    return {"receita_total": metrics.format_brl(metrics.total_revenue(df))}


def _orders(df):
    return {"pedidos_concluidos": metrics.total_orders(df)}


def _ticket(df):
    return {"ticket_medio": metrics.format_brl(metrics.average_ticket_value(df))}


def _clients(df):
    return {"clientes_unicos": metrics.unique_clients(df)}


def _products(df):
    return {"unidades_vendidas": metrics.products_sold(df)}


def _cancellation(df):
    rate = f"{metrics.cancellation_rate(df):.1f}".replace(".", ",")
    return {"taxa_cancelamento": f"{rate}%"}


def _monthly(df):
    data = metrics.monthly_revenue(df)
    return {"receita_por_mes": dict(zip(data["mes"], data["receita"].map(metrics.format_brl)))}


def _ranking(df, dimensao):
    if dimensao not in DIMENSIONS:
        raise ValueError(f"Dimensão inválida. Use uma destas: {DIMENSIONS}")
    data = metrics.revenue_by(df, dimensao)
    return {
        "ranking": [
            {"posicao": i, dimensao: name, "receita": metrics.format_brl(value)}
            for i, (name, value) in enumerate(zip(data[dimensao], data["receita"]), 1)
        ]
    }


# nome -> (função, descrição, parâmetros extras obrigatórios)
REGISTRY = {
    "receita_total": (_revenue, "Receita total dos pedidos concluídos.", {}),
    "total_pedidos": (_orders, "Quantidade de pedidos concluídos.", {}),
    "ticket_medio": (_ticket, "Valor médio por pedido concluído.", {}),
    "clientes_unicos": (_clients, "Clientes distintos com pedido concluído.", {}),
    "produtos_vendidos": (_products, "Unidades vendidas em pedidos concluídos.", {}),
    "taxa_cancelamento": (_cancellation, "Percentual de pedidos cancelados.", {}),
    "receita_mensal": (_monthly, "Receita de cada mês. Use para evolução, melhor ou pior mês.", {}),
    "ranking_receita": (
        _ranking,
        "Ranking de receita por produto, categoria, cidade ou canal. Use para o que mais ou menos vendeu.",
        {"dimensao": {"type": "string", "enum": DIMENSIONS, "description": "Como agrupar a receita."}},
    ),
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {**extra, **FILTERS},
                "required": list(extra),
            },
        },
    }
    for name, (_, description, extra) in REGISTRY.items()
]


def _apply_filters(df: pd.DataFrame, categoria=None, mes=None) -> pd.DataFrame:
    if categoria:
        options = {c.lower(): c for c in df["categoria"].unique()}
        if categoria.strip().lower() not in options:
            raise ValueError(f"Categoria inexistente. Opções: {sorted(options.values())}")
        df = df[df["categoria"] == options[categoria.strip().lower()]]
    if mes:
        months = sorted(df["mes"].dropna().unique())
        if mes not in months:
            raise ValueError(f"Mês sem dados. Opções: {months}")
        df = df[df["mes"] == mes]
    return df


def run_tool(name: str, arguments: str, df: pd.DataFrame) -> str:
    """Executa a ferramenta pedida pelo nome e devolve o resultado em JSON.

    Um erro volta como texto para o modelo corrigir a chamada ou explicar o problema.
    """
    try:
        if name not in REGISTRY:
            raise ValueError(f"Ferramenta inexistente. Opções: {list(REGISTRY)}")
        args = json.loads(arguments or "{}") or {}
        filtered = _apply_filters(df, args.pop("categoria", None), args.pop("mes", None))
        result = REGISTRY[name][0](filtered, **args)
    except (ValueError, TypeError, AttributeError) as error:
        result = {"erro": str(error)}
    return json.dumps(result, ensure_ascii=False)
