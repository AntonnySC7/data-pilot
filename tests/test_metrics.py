import pandas as pd
import pytest

from src import metrics
from src.preprocess import transform


@pytest.fixture
def df():
    raw = pd.DataFrame({
        "pedido_id": ["P1", "P1", "P2", "P3", "P4"],
        "data": ["2025-01-10", "2025-01-10", "data-invalida", "2025-02-01", "2025-02-05"],
        "produto": ["Mesa", "Mesa", "Mouse", "Mesa", "Mouse"],
        "categoria": ["Móveis", "Móveis", "Acessórios", "Móveis", "Acessórios"],
        "cliente_id": ["C1", "C1", "C1", "C2", "C2"],
        "cidade": ["Recife"] * 5,
        "canal": ["site"] * 5,
        "quantidade": [2, 2, 1, 1, 3],
        "preco_unitario": [100.0, 100.0, 50.0, 100.0, 50.0],
        "status": ["CONCLUIDO", " concluido", "Concluido", "Cancelado", "concluido"],
    })
    return transform(raw)


def test_transform(df):
    # 5 linhas - 1 duplicada (P1) = 4
    assert len(df) == 4
    assert df["mes"].isna().sum() == 1


def test_metrics(df):
    # P1 2*100 + P2 1*50 + P4 3*50 = 400 (P3 foi cancelado)
    assert metrics.total_revenue(df) == 400
    assert metrics.total_orders(df) == 3
    # 400 / 3 = 133,33
    assert float(metrics.average_ticket_value(df)) == pytest.approx(133.33, abs=0.01)
    # C1 (P1, P2) e C2 (P4) = 2
    assert metrics.unique_clients(df) == 2
    # 2 + 1 + 3 = 6
    assert metrics.products_sold(df) == 6
    # 1 cancelado / 4 pedidos = 25%
    assert metrics.cancellation_rate(df) == 25


def test_monthly_revenue_ignores_invalid_date(df):
    # janeiro: P1 = 200; fevereiro: P4 = 150; P2 não tem data
    data = metrics.monthly_revenue(df)
    assert dict(zip(data["mes"], data["receita"])) == {"2025-01": 200, "2025-02": 150}


def test_empty(df):
    assert metrics.average_ticket_value(df.iloc[0:0]) == 0
    assert metrics.cancellation_rate(df.iloc[0:0]) == 0


def test_format_brl():
    assert metrics.format_brl(1234.5) == "R$ 1.234,50"


def test_revenue_by_orders_from_highest(df):
    # C1: P1 200 + P2 50 = 250; C2: P4 150 (P3 foi cancelado)
    data = metrics.revenue_by(df, "cliente_id")
    assert list(zip(data["cliente_id"], data["receita"])) == [("C1", 250), ("C2", 150)]
