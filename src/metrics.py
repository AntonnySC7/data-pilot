from decimal import Decimal
import pandas as pd

def completed_orders(df: pd.DataFrame) -> pd.DataFrame:
    """
    Filtra o DataFrame para incluir apenas pedidos concluídos.

    Args:
        df (pd.DataFrame): DataFrame contendo os dados de pedidos.

    Returns:
        pd.DataFrame: DataFrame filtrado contendo apenas pedidos concluídos.
    """
    return df[df['status'] == 'concluido'].copy()

def total_revenue(df: pd.DataFrame) -> Decimal:
    """
    Calcula a receita total dos pedidos concluídos.

    Args:
        df (pd.DataFrame): DataFrame contendo os dados de pedidos.

    Returns:
        Decimal: Receita total dos pedidos concluídos.
    """
    validos = completed_orders(df)
    return Decimal(str(round(float(validos['receita'].sum()), 2)))

def total_orders(df: pd.DataFrame) -> int:
    """
    Calcula o número total de pedidos concluídos.

    Args:
        df (pd.DataFrame): DataFrame contendo os dados de pedidos.

    Returns:
        int: Número total de pedidos concluídos.
    """
    return completed_orders(df)["pedido_id"].nunique()

def products_sold(df: pd.DataFrame) -> int:
    """
    Calcula o número total de produtos vendidos nos pedidos concluídos.

    Args:
        df (pd.DataFrame): DataFrame contendo os dados de pedidos.

    Returns:
        int: Número total de produtos vendidos nos pedidos concluídos.
    """
    return int(completed_orders(df)["quantidade"].sum())

def unique_clients(df: pd.DataFrame) -> int:
    """
    Calcula o número de clientes únicos que fizeram pedidos concluídos.

    Args:
        df (pd.DataFrame): DataFrame contendo os dados de pedidos.

    Returns:
        int: Número de clientes únicos que fizeram pedidos concluídos.
    """
    return completed_orders(df)["cliente_id"].nunique()

def average_ticket_value(df: pd.DataFrame) -> Decimal:
    """
    Calcula o valor médio do ticket dos pedidos concluídos.

    Args:
        df (pd.DataFrame): DataFrame contendo os dados de pedidos.

    Returns:
        Decimal: Valor médio do ticket dos pedidos concluídos.
    """
    orders = total_orders(df)
    if orders == 0:
        return Decimal(0)
    return total_revenue(df) / orders

def cancellation_rate(df: pd.DataFrame) -> float:
    """
    Calcula a taxa de cancelamento dos pedidos.

    Args:
        df (pd.DataFrame): DataFrame contendo os dados de pedidos.

    Returns:
        float: Taxa de cancelamento dos pedidos.
    """
    total = df["pedido_id"].nunique()
    cancelled = df.loc[df["status"] == "cancelado", "pedido_id"].nunique()
    return (cancelled / total * 100) if total  else 0.0

def monthly_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula a receita mensal dos pedidos concluídos.

    Args:
        df (pd.DataFrame): DataFrame contendo os dados de pedidos.

    Returns:
        pd.DataFrame: DataFrame contendo a receita mensal dos pedidos concluídos.
    """
    valid = completed_orders(df)
    # Pedidos sem data válida contam na receita total, mas não têm mês.
    valid = valid[valid["data"].notna()]
    return valid.groupby("mes", as_index=False)["receita"].sum().sort_values(by="mes")


def revenue_by(df: pd.DataFrame, dimension: str) -> pd.DataFrame:
    """
    Calcula a receita dos pedidos concluídos por dimensão, da maior para a menor.

    Args:
        df (pd.DataFrame): DataFrame contendo os dados de pedidos.
        dimension (str): Coluna de agrupamento (produto, categoria, cidade ou canal).

    Returns:
        pd.DataFrame: Colunas da dimensão e da receita.
    """
    valid = completed_orders(df)
    result = valid.groupby(dimension, as_index=False)["receita"].sum()
    return result.sort_values("receita", ascending=False, ignore_index=True)


def format_brl(value) -> str:
    """Formata um número como moeda brasileira: 1234.5 vira R$ 1.234,50."""
    text = f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"R$ {text}"
