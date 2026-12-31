import pandas as pd
import plotly.express as px
import streamlit as st
from src.llm import ask_openrouter

from src.metrics import (
    ticket_medio,
    receita_por_mes,
    total_pedidos,
    receita_total,
)

@st.cache_data
def load_data():
    df = pd.read_csv("data_processed/sales_clean.csv", sep=";", decimal=",")
    df["data"] = pd.to_datetime(df["data"])
    return df

def main():
    st.set_page_config(
        page_title="DataPilot",
        page_icon="📊",
        layout="wide",
    )
    
    df = load_data()

    with st.sidebar:
        st.subheader(":material/tune: Controle")
        st.caption("Filtre a visualização")
        categories = st.pills(
            "Categorias",
            sorted(df["categoria"].unique()),
            selection_mode="multi",
            width="stretch",
            key="categories",
        )
    filtered_df = df[df["categoria"].isin(categories)] if categories else df
    meses = sorted(filtered_df["mes"].unique())

    mes_selecionado = st.sidebar.selectbox(
        "Selecione o mês",
        ["Todos"] + meses
    )

    if mes_selecionado != "Todos":
        filtered_df = filtered_df[
            filtered_df["mes"] == mes_selecionado
        ]

    periodo = st.sidebar.date_input(
        "Selecione o período",

        key=f"periodo_{mes_selecionado}",
        value=(
            filtered_df["data"].min().date(),
            filtered_df["data"].max().date()
        ),
        min_value=df["data"].min().date(),
        max_value=df["data"].max().date(),
        format="DD/MM/YYYY"
    )

    if len(periodo) == 2:
        inicio, fim = periodo

        filtered_df = filtered_df[
            (filtered_df["data"].dt.date >= inicio) &
            (filtered_df["data"].dt.date <= fim)
        ]

    if filtered_df.empty:
        st.warning("Nenhuma venda encontrada neste período.")
        st.stop()

    data = receita_por_mes(filtered_df)
    
    st.markdown(
        """
        <div style="background: linear-gradient(90deg, #673AB7, #512DA8);
                    padding: 25px 30px;
                    border-radius: 20px;
                    margin-bottom: 20px;">
        <h1 style="color: white; font-size: 42px; margin: 0;">
        📊 DataPilot
        </h1>
        <p style="color: #EDE7F6; font-size: 17px; margin: 5px 0 0 0;">
        Visão consolidada das vendas por categoria e período
        </p>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    col1, col2, col3 = st.columns(3, gap="medium")

    with col1:
        st.metric(
            ":violet-badge[:material/paid: Receita total]",
            f"R$ {receita_total(filtered_df):,.2f}",
            border=True,
            height=140,
        )

    with col2:
        st.metric(
            ":blue-badge[:material/receipt_long: Pedidos]",
            total_pedidos(filtered_df),
            border=True,
            height=140,
        )

    with col3:
        st.metric(
            ":green-badge[:material/analytics: Ticket médio]",
            f"R$ {ticket_medio(filtered_df):,.2f}",
            border=True,
            height=140,
        )

    st.space("small")

    receita_categoria = (
        filtered_df.groupby("categoria", as_index=False)["receita"]
        .sum()
        .sort_values("receita", ascending=True)
    )

    fig_categoria = px.bar(
        receita_categoria,
        x="receita",
        y="categoria",
        orientation="h",
    )

    fig_categoria.update_traces(
        marker_color="#cba6f7"
    )

    fig_categoria.update_layout(
        height=380,
        margin={"l": 20, "r": 20, "t": 20, "b": 16},
        xaxis_title=None,
        yaxis_title=None,
    )
    fig = px.line(data, x="mes", y="receita", markers=True)
    fig.update_traces(
        line={"color": "#cba6f7", "width": 3},
        marker={"color": "#b3bdff", "size": 7},
        fill="tozeroy",
        fillcolor="rgba(203, 166, 247, 0.08)",
    )
    fig.update_layout(
        height=380,
        margin={"l": 20, "r": 20, "t": 20, "b": 16},
        hovermode="x unified",
        xaxis_title=None,
        yaxis_title=None,
    )
    fig.update_yaxes(tickprefix="R$ ", tickformat="~s")

    grafico1, grafico2 = st.columns(2, gap="medium")

    with grafico1:
        with st.container(border=True):
            st.subheader(":material/show_chart: Receita por mês")
            st.badge("Mensal", color="blue")

            st.plotly_chart(
                fig,
                width="stretch",
                config={"displayModeBar": False, "scrollZoom": False},
            )

    with grafico2:
        with st.container(border=True):
            st.subheader(":material/bar_chart: Vendas por categoria")
            st.badge("Categorias", color="violet")

            st.plotly_chart(
                fig_categoria,
                width="stretch",
                config={"displayModeBar": False, "scrollZoom": False},
            )
    with st.container(border=True):
        data_chat(filtered_df)

def data_chat(filtered_df):
    st.markdown(
        """
        <style>
        [data-testid="stChatMessage"] p { font-size: 1.15rem; line-height: 1.7; }
        [data-testid="stChatInput"] textarea { font-size: 1.1rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title(":material/forum: :violet[Converse com os dados]", anchor=False)
    st.caption("Pergunte sobre os indicadores calculados no painel.")

    messages = st.session_state.setdefault("data_chat_messages", [])
    for message in messages:
        with st.chat_message(message["role"], avatar=message.get("avatar")):
            st.write(message["content"])

    if question := st.chat_input(
    "Faça uma pergunta sobre os dados"
    ):
        messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant", avatar=":material/robot_2:"):
            with st.spinner("Consultando os dados..."):
                answer = ask_openrouter(question, filtered_df)
            st.write(answer)
        messages.append({"role": "assistant", "content": answer, "avatar": ":material/robot_2:"})
if __name__ == "__main__":
    main()
    
