import pandas as pd
import plotly.express as px
import streamlit as st

from src.llm import LLMError, ask
from src.metrics import (
    average_ticket_value,
    cancellation_rate,
    completed_orders,
    format_brl,
    monthly_revenue,
    products_sold,
    revenue_by,
    total_orders,
    total_revenue,
    unique_clients,
)
from src.preprocess import CLEAN_PATH


@st.cache_data
def load_data(modified_at: float) -> pd.DataFrame:
    # modified_at muda quando o CSV é reprocessado, o que renova o cache.
    return pd.read_csv(CLEAN_PATH, sep=";", decimal=",")


def get_data() -> pd.DataFrame:
    if not CLEAN_PATH.exists():
        st.error("Dado limpo não encontrado. Rode: uv run python src/preprocess.py")
        st.stop()
    return load_data(CLEAN_PATH.stat().st_mtime)


def revenue_sparkline(data: pd.DataFrame):
    """Minigráfico do card de receita, na mesma cor do gráfico mensal."""
    fig = px.line(data, x="mes", y="receita")
    fig.update_traces(
        line={"color": "#cba6f7", "width": 3},
        fill="tozeroy",
        fillcolor="rgba(203, 166, 247, 0.20)",
        hovertemplate="%{x|%m/%Y}: R$ %{y:,.2f}<extra></extra>",
    )
    fig.update_layout(
        height=130,
        margin={"l": 0, "r": 0, "t": 6, "b": 0},
        separators=",.",
        showlegend=False,
    )
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True, rangemode="tozero")
    return fig


def top_cities_chart(cities: pd.DataFrame):
    """Barras horizontais com as cidades de maior receita, a primeira no topo."""
    fig = px.bar(cities, x="receita", y="cidade", orientation="h", text=cities["receita"].map(format_brl))
    fig.update_traces(
        marker_color="#cba6f7",
        textposition="auto",
        hovertemplate="%{y}: %{text}<extra></extra>",
    )
    fig.update_layout(
        height=300,
        margin={"l": 20, "r": 20, "t": 10, "b": 10},
        xaxis_title=None,
        yaxis_title=None,
        showlegend=False,
    )
    fig.update_xaxes(visible=False, fixedrange=True, rangemode="tozero")
    fig.update_yaxes(autorange="reversed", fixedrange=True)
    return fig


def dashboard():
    df = get_data()

    with st.sidebar:
        st.subheader(":material/tune: Controle")
        st.caption("Filtre a visualização")
        categories = st.pills(
            "Categorias",
            sorted(df["categoria"].unique()),
            selection_mode="multi",
            width="stretch",
            key="categories"
        )

    filtered_df = df[df["categoria"].isin(categories)] if categories else df

    data = monthly_revenue(filtered_df)

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        with st.container(gap="xxsmall"):
            st.title(":material/space_dashboard: :violet[DataPilot]", anchor=False)
            st.caption("Visão consolidada das vendas por categoria e período.")
        st.badge("Painel de vendas", icon=":material/space_dashboard:", color="violet")

    st.space("small")

    revenue_panel, secondary_panel = st.columns([1.65, 1])
    with revenue_panel.container(border=True, height=280):
        st.metric(
            ":violet-badge[:material/paid: Receita Total]",
            format_brl(total_revenue(filtered_df)),
        )
        st.plotly_chart(
            revenue_sparkline(data),
            width="stretch",
            key="revenue_sparkline",
            config={"displayModeBar": False, "scrollZoom": False},
        )
    with secondary_panel:
        st.metric(
            ":blue-badge[:material/receipt_long: Pedidos]",
            total_orders(filtered_df),
            border=True,
            height=132,
        )
        st.metric(
            ":green-badge[:material/analytics: Ticket médio]",
            format_brl(average_ticket_value(filtered_df)),
            border=True,
            height=132
        )

    st.space("small")

    clients_card, products_card, cancellation_card = st.columns(3)
    clients_card.metric("Clientes únicos", unique_clients(filtered_df), border=True)
    products_card.metric("Unidades vendidas", products_sold(filtered_df), border=True)
    rate = f"{cancellation_rate(filtered_df):.1f}".replace(".", ",")
    cancellation_card.metric("Taxa de cancelamento", f"{rate}%", border=True)

    fig = px.line(data, x="mes", y="receita", markers=True)
    fig.update_traces(
        line={"color": "#cba6f7", "width": 3},
        marker={"color": "#b4befe", "size": 7},
        fill="tozeroy",
        fillcolor="rgba(203, 166, 247, 0.15)",
    )
    fig.update_layout(
        height=300,
        margin={"l": 20, "r": 20, "t": 20, "b": 16},
        hovermode="x unified",
        xaxis_title=None,
        yaxis_title=None,
    )
    fig.update_yaxes(tickprefix="R$ ", tickformat="~s")

    with st.container(border=True):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.subheader(":material/show_chart: Receita por mês")
            st.badge("Mensal", color="blue")
        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False, "scrollZoom": False},
        )
        undated = completed_orders(filtered_df)
        undated = undated[undated["data"].isna()]
        if len(undated):
            total = format_brl(undated["receita"].sum()).replace("$", "\\$")
            st.caption(f"Fora do gráfico por não ter data válida: {len(undated)} pedido(s), {total}.")

    with st.container(border=True):
        st.subheader(":material/location_city: Top 5 cidades por receita")
        st.plotly_chart(
            top_cities_chart(revenue_by(filtered_df, "cidade").head(5)),
            width="stretch",
            key="top_cities",
            config={"displayModeBar": False, "scrollZoom": False},
        )


def show_message(message: dict):
    with st.chat_message(message["role"]):
        # Sem o escape, o Streamlit lê dois cifrões como fórmula matemática.
        st.markdown(message["content"].replace("$", "\\$"))
        if message.get("tools"):
            st.caption("Ferramentas usadas: " + ", ".join(message["tools"]))


def chat():
    df = get_data()
    st.title(":material/forum: :violet[Converse com os dados]", anchor=False)
    st.caption("O Python calcula, a IA explica. O chat usa a base inteira, sem o filtro do painel.")

    messages = st.session_state.setdefault("messages", [])
    if st.sidebar.button("Limpar conversa"):
        messages.clear()
    for message in messages:
        show_message(message)

    question = st.chat_input("Ex.: qual foi o melhor mês de vendas?")
    if not question:
        return

    user_message = {"role": "user", "content": question}
    show_message(user_message)
    history = [{"role": m["role"], "content": m["content"]} for m in messages[-10:]]
    try:
        with st.spinner("Consultando os dados..."):
            answer, tools = ask([*history, user_message], df)
    except LLMError as error:
        st.error(str(error))
        return
    reply = {"role": "assistant", "content": answer, "tools": tools}
    show_message(reply)
    messages.extend([user_message, reply])


def main():
    st.set_page_config(page_title="DataPilot", page_icon=":material/analytics:", layout="wide")
    st.navigation([
        st.Page(dashboard, title="Painel", icon=":material/space_dashboard:", default=True),
        st.Page(chat, title="Conversa", icon=":material/forum:"),
    ]).run()
