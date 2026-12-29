"""ETL: lê o CSV bruto, limpa os dados e salva a versão usada pelo painel."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "sales.csv"
CLEAN_PATH = ROOT / "data_processed" / "sales_clean.csv"

EXPECTED_COLUMNS = {
    "pedido_id", "data", "produto", "categoria", "cliente_id",
    "cidade", "canal", "quantidade", "preco_unitario", "status",
}


def extract(path: Path = RAW_PATH) -> pd.DataFrame:
    """Lê o arquivo bruto e confere se as colunas esperadas existem."""
    # utf-8-sig lê o arquivo com ou sem a marca BOM que o Excel costuma gravar.
    df = pd.read_csv(path, encoding="utf-8-sig")
    missing = EXPECTED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Colunas ausentes: {sorted(missing)}")
    return df


def transform(df: pd.DataFrame) -> pd.DataFrame:
    """Converte datas, padroniza status, remove duplicados e calcula a receita."""
    df = df.copy()
    # errors="coerce" transforma datas inválidas em nulo (NaT).
    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    # Sem data válida, o mês fica vazio (e não com o texto "NaT").
    df["mes"] = df["data"].dt.strftime("%Y-%m")
    df["status"] = df["status"].str.strip().str.lower()
    # Depois de padronizar, para pegar linhas que só diferiam no status.
    df = df.drop_duplicates()
    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    return df


def report(df: pd.DataFrame) -> None:
    """Mostra o que merece atenção antes da análise."""
    print(f"Linhas: {len(df)}")
    print(f"Datas inválidas: {df['data'].isna().sum()}")
    print(f"pedido_id repetidos: {df['pedido_id'].duplicated().sum()}")
    print(f"Status: {df['status'].value_counts().to_dict()}")


def load(df: pd.DataFrame, path: Path = CLEAN_PATH) -> None:
    """Salva o CSV limpo com ; como separador e vírgula como decimal."""
    path.parent.mkdir(exist_ok=True)
    df.to_csv(path, index=False, sep=";", decimal=",")


def main() -> None:
    df = transform(extract())
    report(df)
    load(df)
    print(f"[Sucesso] Dado limpo salvo em {CLEAN_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
