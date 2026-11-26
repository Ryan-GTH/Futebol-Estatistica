from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ============================================================
# PROJETO: ANÁLISE ESTATÍSTICA DO DESEMPENHO DE JOGADORES
# Interface interativa com Streamlit + Plotly
# Mantém a base CSV e os cálculos do projeto original.
# ============================================================

PASTA_PROJETO = Path(__file__).resolve().parent
ARQUIVO_CSV = PASTA_PROJETO / "jogadores_reais.csv"

st.set_page_config(
    page_title="Futebol Analytics",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Identidade visual
COR_FUNDO = "#0B1220"
COR_CARD = "#111C2E"
COR_TEXTO = "#E8EEF8"
COR_SECUNDARIA = "#9AAAC0"
PALETA = ["#39A0ED", "#20C997", "#F5B942", "#A78BFA", "#F87171", "#22D3EE"]

st.markdown(
    f"""
    <style>
    .stApp {{
        background: {COR_FUNDO};
        color: {COR_TEXTO};
    }}
    [data-testid="stSidebar"] {{
        background: #0F1A2B;
        border-right: 1px solid #24344D;
    }}
    [data-testid="stMetric"] {{
        background: {COR_CARD};
        border: 1px solid #263750;
        padding: 16px 18px;
        border-radius: 14px;
    }}
    [data-testid="stMetricLabel"] p {{
        color: {COR_SECUNDARIA} !important;
    }}
    [data-testid="stMetricValue"] {{
        color: {COR_TEXTO} !important;
    }}
    .titulo-pagina {{
        font-size: 2rem;
        font-weight: 800;
        letter-spacing: -0.04em;
        color: {COR_TEXTO};
        margin-bottom: 0.15rem;
    }}
    .subtitulo {{
        color: {COR_SECUNDARIA};
        margin-bottom: 1.3rem;
    }}
    .cartao-info {{
        background: {COR_CARD};
        border: 1px solid #263750;
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 12px;
    }}
    div[data-testid="stDataFrame"] {{
        border: 1px solid #263750;
        border-radius: 12px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Carregando e preparando os dados...")
def carregar_dados(caminho_arquivo: str) -> pd.DataFrame:
    """Lê o CSV e prepara as colunas usadas no dashboard."""
    caminho = Path(caminho_arquivo)
    if not caminho.exists():
        raise FileNotFoundError(
            "O arquivo jogadores_reais.csv não foi encontrado. "
            "Coloque o CSV na mesma pasta deste app.py."
        )

    # Mantém o padrão usado no projeto original.
    try:
        df = pd.read_csv(caminho, sep=";", encoding="cp1252")
        if len(df.columns) <= 1:
            raise ValueError("O separador ; não produziu as colunas esperadas.")
    except (UnicodeDecodeError, ValueError, pd.errors.ParserError):
        # Alternativas para versões do CSV com outra codificação/separador.
        df = pd.read_csv(caminho, sep=None, engine="python", encoding="utf-8-sig")

    df.columns = df.columns.astype(str).str.strip()

    obrigatorias = ["Player", "Squad", "MP", "Goals", "Assists", "90s"]
    ausentes = [c for c in obrigatorias if c not in df.columns]
    if ausentes:
        raise ValueError(
            "O CSV não possui todas as colunas necessárias: "
            + ", ".join(ausentes)
        )

    def corrigir_nome(nome):
        nome = str(nome)
        minusculo = nome.lower()
        if "mbapp" in minusculo:
            return "Kylian Mbappé"
        if "llkrug" in minusculo:
            return "Niclas Füllkrug"
        return nome

    df["Player"] = df["Player"].apply(corrigir_nome)

    for coluna in ["Goals", "Assists", "MP", "90s", "Age"]:
        if coluna in df.columns:
            df[coluna] = pd.to_numeric(df[coluna], errors="coerce")

    df = df.dropna(subset=["Player", "Squad", "Goals", "MP"]).copy()
    df = df[df["MP"] > 0].copy()

    # A base usada no projeto registra Assists como taxa por 90 minutos.
    # A multiplicação por 90s produz uma estimativa, não um total oficial.
    df["Assists_estimadas"] = (
        df["Assists"].fillna(0) * df["90s"].fillna(0)
    ).round(1)

    df["Gols_por_partida"] = (
        df["Goals"] / df["MP"].replace(0, np.nan)
    ).fillna(0)

    return df


def estilo_grafico(fig, altura=390):
    fig.update_layout(
        height=altura,
        paper_bgcolor=COR_CARD,
        plot_bgcolor=COR_CARD,
        font=dict(color=COR_TEXTO, family="Arial"),
        margin=dict(l=18, r=18, t=55, b=18),
        title=dict(font=dict(size=16, color=COR_TEXTO), x=0.02),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=COR_SECUNDARIA),
        ),
        hoverlabel=dict(
            bgcolor="#17263B",
            font_color=COR_TEXTO,
        ),
    )
    fig.update_xaxes(
        gridcolor="#263750",
        zerolinecolor="#263750",
        tickfont=dict(color=COR_SECUNDARIA),
        title_font=dict(color=COR_SECUNDARIA),
    )
    fig.update_yaxes(
        gridcolor="#263750",
        zerolinecolor="#263750",
        tickfont=dict(color=COR_SECUNDARIA),
        title_font=dict(color=COR_SECUNDARIA),
    )
    return fig


def titulo(texto, descricao):
    st.markdown(f'<div class="titulo-pagina">{texto}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="subtitulo">{descricao}</div>', unsafe_allow_html=True)


def grafico_barras(df, x, y, titulo_grafico, cor, rotulo_x, rotulo_y):
    fig = px.bar(
        df,
        x=x,
        y=y,
        orientation="h",
        text=x,
        title=titulo_grafico,
        color_discrete_sequence=[cor],
        hover_data={x: ":.2f"},
    )
    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
    )
    fig.update_layout(xaxis_title=rotulo_x, yaxis_title=rotulo_y)
    return estilo_grafico(fig)


# ------------------------- CARREGAMENTO -------------------------

try:
    dados_completos = carregar_dados(str(ARQUIVO_CSV))
except Exception as erro:
    st.error(f"Não foi possível carregar os dados: {erro}")
    st.info(
        "Confira se jogadores_reais.csv está na mesma pasta de app.py "
        "e se o arquivo é o dataset da temporada 2022–2023."
    )
    st.stop()

if dados_completos.empty:
    st.warning("O arquivo foi lido, mas não contém registros válidos.")
    st.stop()


# ------------------------- NAVEGAÇÃO -------------------------

st.sidebar.markdown("## ⚽ Futebol Analytics")
st.sidebar.caption("Painel de análise estatística | 2022–2023")
st.sidebar.divider()

pagina = st.sidebar.radio(
    "NAVEGAÇÃO",
    [
        "Visão geral",
        "Jogadores",
        "Clubes",
        "Comparar jogadores",
        "Sobre o projeto",
    ],
    label_visibility="visible",
)

st.sidebar.divider()
st.sidebar.markdown("### Filtros gerais")

# Filtros opcionais disponíveis no CSV
dados_filtrados = dados_completos.copy()

if "Comp" in dados_filtrados.columns:
    competicoes = sorted(dados_filtrados["Comp"].dropna().astype(str).unique())
    competicoes_escolhidas = st.sidebar.multiselect(
        "Competição",
        competicoes,
        default=competicoes,
        help="Selecione uma ou mais competições para filtrar os dados.",
    )
    if competicoes_escolhidas:
        dados_filtrados = dados_filtrados[
            dados_filtrados["Comp"].astype(str).isin(competicoes_escolhidas)
        ]
    else:
        dados_filtrados = dados_filtrados.iloc[0:0]

if "Pos" in dados_filtrados.columns:
    posicoes = sorted(dados_filtrados["Pos"].dropna().astype(str).unique())
    posicoes_escolhidas = st.sidebar.multiselect(
        "Posição",
        posicoes,
        default=posicoes,
    )
    if posicoes_escolhidas:
        dados_filtrados = dados_filtrados[
            dados_filtrados["Pos"].astype(str).isin(posicoes_escolhidas)
        ]
    else:
        dados_filtrados = dados_filtrados.iloc[0:0]

if dados_filtrados.empty:
    st.warning("Nenhum jogador corresponde aos filtros selecionados.")
    st.stop()

quantidade_top = st.sidebar.slider(
    "Quantidade no ranking",
    min_value=5,
    max_value=30,
    value=10,
    step=5,
)

st.sidebar.caption(
    f"Registros disponíveis após filtros: **{len(dados_filtrados)}**"
)

# Para preservar o recorte metodológico original, o painel trabalha com
# os 30 maiores goleadores do conjunto filtrado.
base_top30 = dados_filtrados.nlargest(30, "Goals").copy()
base_analise = base_top30


# ------------------------- PÁGINA: VISÃO GERAL -------------------------

if pagina == "Visão geral":
    titulo(
        "Visão geral",
        "Resumo estatístico dos jogadores selecionados na temporada 2022–2023.",
    )

    artilheiro = base_analise.loc[base_analise["Goals"].idxmax()]
    media_gols = base_analise["Goals"].mean()
    mediana_gols = base_analise["Goals"].median()
    total_clubes = base_analise["Squad"].nunique()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Jogadores analisados", f"{len(base_analise)}")
    c2.metric("Média de gols", f"{media_gols:.2f}")
    c3.metric("Mediana de gols", f"{mediana_gols:.1f}")
    c4.metric("Clubes representados", f"{total_clubes}")

    st.markdown("### Destaque da análise")
    st.markdown(
        f"""
        <div class="cartao-info">
            <span style="color:{COR_SECUNDARIA};font-size:0.9rem;">ARTILHEIRO DO RECORTE</span>
            <div style="font-size:1.65rem;font-weight:800;color:{COR_TEXTO};">
                {artilheiro['Player']}
            </div>
            <div style="color:{COR_SECUNDARIA};">
                {artilheiro['Squad']} · {int(artilheiro['Goals'])} gols
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns(2)
    top_gols = base_analise.nlargest(quantidade_top, "Goals").sort_values("Goals")
    fig = grafico_barras(
        top_gols, "Goals", "Player",
        f"Top {quantidade_top} — gols marcados",
        PALETA[0], "Gols", "Jogador"
    )
    col_a.plotly_chart(fig, use_container_width=True)

    top_assists = base_analise.nlargest(
        quantidade_top, "Assists_estimadas"
    ).sort_values("Assists_estimadas")
    fig = grafico_barras(
        top_assists, "Assists_estimadas", "Player",
        f"Top {quantidade_top} — assistências estimadas",
        PALETA[1], "Assistências estimadas", "Jogador"
    )
    col_b.plotly_chart(fig, use_container_width=True)

    col_c, col_d = st.columns(2)
    top_media = base_analise.nlargest(
        quantidade_top, "Gols_por_partida"
    ).sort_values("Gols_por_partida")
    fig = grafico_barras(
        top_media, "Gols_por_partida", "Player",
        f"Top {quantidade_top} — gols por partida",
        PALETA[2], "Gols por partida", "Jogador"
    )
    col_c.plotly_chart(fig, use_container_width=True)

    clubes = (
        base_analise.groupby("Squad", as_index=False)["Goals"]
        .sum()
        .nlargest(quantidade_top, "Goals")
        .sort_values("Goals")
    )
    fig = grafico_barras(
        clubes, "Goals", "Squad",
        f"Top {quantidade_top} — gols dos jogadores por clube",
        PALETA[3], "Gols somados no recorte", "Clube"
    )
    col_d.plotly_chart(fig, use_container_width=True)

    st.caption(
        "Nota: o painel considera os 30 maiores goleadores do conjunto filtrado. "
        "Assistências são estimadas pela taxa por 90 minutos multiplicada por 90s. "
        "O gráfico por clube soma somente os gols desses jogadores selecionados."
    )


# ------------------------- PÁGINA: JOGADORES -------------------------

elif pagina == "Jogadores":
    titulo(
        "Explorar jogadores",
        "Pesquise atletas, filtre por clube e consulte os indicadores individuais.",
    )

    busca = st.text_input("Pesquisar jogador", placeholder="Digite o nome do jogador...")
    clubes_disponiveis = sorted(base_analise["Squad"].dropna().unique())
    clube_escolhido = st.selectbox("Filtrar por clube", ["Todos"] + clubes_disponiveis)

    tabela_jogadores = base_analise.copy()
    if busca:
        tabela_jogadores = tabela_jogadores[
            tabela_jogadores["Player"].str.contains(busca, case=False, na=False)
        ]
    if clube_escolhido != "Todos":
        tabela_jogadores = tabela_jogadores[
            tabela_jogadores["Squad"] == clube_escolhido
        ]

    colunas_exibir = ["Player", "Squad", "MP", "Goals", "Assists_estimadas", "Gols_por_partida"]
    nomes_exibir = {
        "Player": "Jogador",
        "Squad": "Clube",
        "MP": "Partidas",
        "Goals": "Gols",
        "Assists_estimadas": "Assistências estimadas",
        "Gols_por_partida": "Gols por partida",
    }
    st.dataframe(
        tabela_jogadores[colunas_exibir]
        .rename(columns=nomes_exibir)
        .sort_values("Gols", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

    if not tabela_jogadores.empty:
        jogador_selecionado = st.selectbox(
            "Ver detalhes de um jogador",
            sorted(tabela_jogadores["Player"].unique()),
        )
        jogador = tabela_jogadores[
            tabela_jogadores["Player"] == jogador_selecionado
        ].iloc[0]

        st.markdown("### Perfil estatístico")
        a, b, c, d = st.columns(4)
        a.metric("Gols", f"{jogador['Goals']:.0f}")
        b.metric("Partidas", f"{jogador['MP']:.0f}")
        c.metric("Assistências estimadas", f"{jogador['Assists_estimadas']:.0f}")
        d.metric("Gols por partida", f"{jogador['Gols_por_partida']:.2f}")

        st.info(
            f"Clube: **{jogador['Squad']}**. "
            "Os indicadores são calculados a partir das colunas disponíveis no dataset."
        )


# ------------------------- PÁGINA: CLUBES -------------------------

elif pagina == "Clubes":
    titulo(
        "Análise por clubes",
        "Compare a soma de gols dos jogadores selecionados em cada equipe.",
    )

    resumo_clubes = (
        base_analise.groupby("Squad", as_index=False)
        .agg(
            Gols=("Goals", "sum"),
            Jogadores=("Player", "count"),
            Media_gols=("Goals", "mean"),
        )
        .sort_values("Gols", ascending=False)
    )

    limite_clubes = st.slider(
        "Quantidade de clubes exibidos",
        min_value=5,
        max_value=max(5, min(20, len(resumo_clubes))),
        value=min(10, max(5, len(resumo_clubes))),
    )
    exibidos = resumo_clubes.head(limite_clubes).sort_values("Gols")
    fig = px.bar(
        exibidos,
        x="Gols",
        y="Squad",
        orientation="h",
        text="Gols",
        color="Gols",
        color_continuous_scale=["#243B5A", "#39A0ED", "#20C997"],
        hover_data={"Jogadores": True, "Media_gols": ":.2f"},
        title="Gols dos jogadores selecionados por clube",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(xaxis_title="Gols somados", yaxis_title="Clube", coloraxis_showscale=False)
    st.plotly_chart(estilo_grafico(fig, 500), use_container_width=True)

    st.markdown("### Tabela de clubes")
    st.dataframe(
        resumo_clubes.rename(
            columns={
                "Squad": "Clube",
                "Gols": "Gols somados",
                "Jogadores": "Jogadores no recorte",
                "Media_gols": "Média de gols",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.caption(
        "Este resultado não representa o total oficial de gols de cada equipe. "
        "É a soma dos gols dos jogadores presentes no recorte analisado."
    )


# ------------------------- PÁGINA: COMPARAR JOGADORES -------------------------

elif pagina == "Comparar jogadores":
    titulo(
        "Comparar jogadores",
        "Selecione atletas para comparar gols, partidas, assistências estimadas e eficiência.",
    )

    nomes = sorted(base_analise["Player"].unique())
    selecao = st.multiselect(
        "Escolha de 2 a 6 jogadores",
        nomes,
        default=nomes[:min(3, len(nomes))],
        max_selections=6,
    )

    if len(selecao) < 2:
        st.info("Selecione pelo menos dois jogadores para gerar a comparação.")
    else:
        comparacao = base_analise[base_analise["Player"].isin(selecao)].copy()
        metricas = st.selectbox(
            "Indicador para comparar",
            ["Goals", "Assists_estimadas", "Gols_por_partida", "MP"],
            format_func=lambda x: {
                "Goals": "Gols",
                "Assists_estimadas": "Assistências estimadas",
                "Gols_por_partida": "Gols por partida",
                "MP": "Partidas disputadas",
            }[x],
        )

        fig = px.bar(
            comparacao.sort_values(metricas, ascending=True),
            x=metricas,
            y="Player",
            orientation="h",
            color="Player",
            text=metricas,
            hover_data=["Squad", "Goals", "MP", "Gols_por_partida"],
            title="Comparação entre jogadores",
            color_discrete_sequence=PALETA,
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(xaxis_title="Valor", yaxis_title="Jogador", showlegend=False)
        st.plotly_chart(estilo_grafico(fig, 430), use_container_width=True)

        st.dataframe(
            comparacao[
                ["Player", "Squad", "MP", "Goals", "Assists_estimadas", "Gols_por_partida"]
            ].rename(
                columns={
                    "Player": "Jogador",
                    "Squad": "Clube",
                    "MP": "Partidas",
                    "Goals": "Gols",
                    "Assists_estimadas": "Assistências estimadas",
                    "Gols_por_partida": "Gols por partida",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )


# ------------------------- PÁGINA: SOBRE -------------------------

elif pagina == "Sobre o projeto":
    titulo(
        "Sobre o projeto",
        "Contexto, metodologia, tecnologias e limites da análise.",
    )

    st.markdown(
        """
        <div class="cartao-info">
            <h3>Objetivo</h3>
            Analisar estatísticas de jogadores de futebol da temporada 2022–2023,
            organizando os dados em indicadores, rankings e gráficos interativos.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Tecnologias utilizadas")
    st.markdown(
        """
        - **Python:** linguagem utilizada para desenvolver a aplicação.
        - **Pandas:** leitura, limpeza, filtragem, ordenação e agrupamento dos dados.
        - **NumPy:** operações numéricas e tratamento de valores.
        - **Plotly:** criação de gráficos interativos.
        - **Streamlit:** criação do site/dashboard, menus, filtros e navegação.
        """
    )

    st.markdown("### Metodologia")
    st.markdown(
        """
        1. Leitura do arquivo CSV.
        2. Tratamento dos nomes e das colunas numéricas.
        3. Remoção de registros incompletos.
        4. Seleção dos 30 maiores goleadores.
        5. Cálculo da média, mediana, gols por partida e assistências estimadas.
        6. Agrupamento por clube e construção das visualizações.
        """
    )

    st.markdown("### Limitações importantes")
    st.warning(
        "A análise é limitada aos 30 maiores goleadores do conjunto filtrado. "
        "O indicador de assistências é uma estimativa calculada pela taxa por 90 "
        "minutos multiplicada pela coluna 90s. O gráfico por clube soma apenas "
        "os gols desses jogadores selecionados."
    )

    st.markdown("### Fonte dos dados")
    st.markdown(
        "[2022–2023 Football Player Stats — Kaggle]"
        "(https://www.kaggle.com/datasets/vivovinco/20222023-football-player-stats)"
    )

st.sidebar.divider()
st.sidebar.caption("Projeto acadêmico • Temporada 2022–2023")
