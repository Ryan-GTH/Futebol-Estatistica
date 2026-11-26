from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.widgets import Button

ARQUIVO = Path(__file__).with_name("jogadores_reais.csv")
UNIVERSO = 30
TOPS = [5, 10, 15, 20, 30]

VISOES = {
    "painel": "Painel",
    "gols": "Gols",
    "assist": "Assistências",
    "media": "Gols/Partida",
    "clubes": "Clubes",
    "tabela": "Tabela",
}

CORES = {
    "gols": "#2878B5",
    "assist": "#20A486",
    "media": "#E6A23C",
    "clubes": "#805AD5",
}

TEMAS = {
    "claro": {
        "fundo": "#F3F5F8",
        "painel": "#FFFFFF",
        "titulo": "#172B4D",
        "subtitulo": "#64748B",
        "texto": "#1E293B",
        "grade": "#CBD5E1",
        "botao": "#E2E8F0",
        "botao_ativo": "#2878B5",
        "texto_botao": "#172B4D",
        "texto_ativo": "#FFFFFF",
    },
    "escuro": {
        "fundo": "#0F172A",
        "painel": "#1E293B",
        "titulo": "#F8FAFC",
        "subtitulo": "#94A3B8",
        "texto": "#E2E8F0",
        "grade": "#334155",
        "botao": "#1E293B",
        "botao_ativo": "#38BDF8",
        "texto_botao": "#E2E8F0",
        "texto_ativo": "#0F172A",
    },
}


# ---------- Dados ----------

def corrigir_nome(nome):
    nome = str(nome)
    minusculo = nome.lower()
    if "mbapp" in minusculo:
        return "Kylian Mbappé"
    if "llkrug" in minusculo:
        return "Niclas Füllkrug"
    return nome


def carregar_dados():
    # O arquivo está em UTF-8 com acentos já perdidos na origem (�).
    dados = pd.read_csv(
        ARQUIVO, sep=";", encoding="utf-8", encoding_errors="replace"
    )
    dados["Player"] = dados["Player"].apply(corrigir_nome)

    for coluna in ["Goals", "Assists", "MP", "90s"]:
        dados[coluna] = pd.to_numeric(dados[coluna], errors="coerce")

    dados = dados.dropna(subset=["Player", "Goals", "MP"])
    dados = dados.nlargest(UNIVERSO, "Goals").copy()

    # Assists é taxa por 90 minutos: o total aproximado é Assists × 90s
    dados["Assistencias"] = (dados["Assists"] * dados["90s"]).round().fillna(0)
    dados["Gols_por_partida"] = (
        dados["Goals"] / dados["MP"].replace(0, np.nan)
    ).fillna(0)
    return dados


# ---------- Desenho ----------

def estilizar(ax, tema, titulo, xlabel):
    ax.set_facecolor(tema["painel"])
    ax.set_title(titulo, fontsize=13, fontweight="bold",
                 color=tema["titulo"], pad=12, loc="left")
    ax.set_xlabel(xlabel, fontsize=10, color=tema["subtitulo"])
    ax.grid(axis="x", linestyle="--", alpha=0.35, color=tema["grade"])
    ax.set_axisbelow(True)
    for lado in ["top", "right"]:
        ax.spines[lado].set_visible(False)
    for lado in ["left", "bottom"]:
        ax.spines[lado].set_color(tema["grade"])
    ax.tick_params(colors=tema["texto"], labelsize=9)


def barras(ax, nomes, valores, cor, fmt, tema):
    valores = list(valores)
    barras_desenhadas = ax.barh(list(nomes), valores, color=cor, height=0.7)
    maximo = max(valores) if valores else 1
    ax.set_xlim(0, maximo * 1.15 if maximo > 0 else 1)
    ax.bar_label(barras_desenhadas, fmt=fmt, padding=4,
                 fontsize=9, color=tema["texto"])


def grafico_gols(ax, dados, n, tema):
    top = dados.nlargest(n, "Goals").sort_values("Goals")
    barras(ax, top["Player"], top["Goals"], CORES["gols"], "%.0f", tema)
    estilizar(ax, tema, f"Top {n} jogadores por gols", "Gols")


def grafico_assistencias(ax, dados, n, tema):
    top = dados.nlargest(n, "Assistencias").sort_values("Assistencias")
    barras(ax, top["Player"], top["Assistencias"], CORES["assist"], "%.0f", tema)
    estilizar(ax, tema, f"Top {n} por assistências (estimadas)", "Assistências")


def grafico_media(ax, dados, n, tema):
    top = dados.nlargest(n, "Gols_por_partida").sort_values("Gols_por_partida")
    barras(ax, top["Player"], top["Gols_por_partida"], CORES["media"], "%.2f", tema)
    estilizar(ax, tema, f"Top {n} por média de gols por partida", "Gols por partida")


def grafico_clubes(ax, dados, n, tema):
    clubes = dados.groupby("Squad")["Goals"].sum().nlargest(n).sort_values()
    barras(ax, clubes.index, clubes.values, CORES["clubes"], "%.0f", tema)
    estilizar(ax, tema, f"Top {n} clubes em gols", "Gols dos jogadores analisados")


def grafico_tabela(ax, dados, n, tema):
    top = dados.nlargest(n, "Goals")
    linhas = [
        [r.Player, r.Squad, int(r.MP), int(r.Goals),
         int(r.Assistencias), f"{r.Gols_por_partida:.2f}"]
        for r in top.itertuples()
    ]
    colunas = ["Jogador", "Clube", "Partidas", "Gols", "Assistências", "Gols/partida"]

    ax.axis("off")
    ax.set_title(f"Top {n} jogadores: tabela de desempenho",
                 fontsize=13, fontweight="bold", color=tema["titulo"], pad=12)
    tabela = ax.table(cellText=linhas, colLabels=colunas,
                      loc="center", cellLoc="center")
    tabela.auto_set_font_size(False)
    tabela.set_fontsize(10)
    tabela.scale(1, 1.5 if n <= 15 else 1.1)

    for (linha, _), celula in tabela.get_celld().items():
        celula.set_edgecolor(tema["grade"])
        texto = celula.get_text()
        if linha == 0:
            celula.set_facecolor(tema["botao_ativo"])
            texto.set_color(tema["texto_ativo"])
            texto.set_fontweight("bold")
        else:
            celula.set_facecolor(tema["painel"] if linha % 2 else tema["fundo"])
            texto.set_color(tema["texto"])


FUNCOES = {
    "gols": grafico_gols,
    "assist": grafico_assistencias,
    "media": grafico_media,
    "clubes": grafico_clubes,
    "tabela": grafico_tabela,
}


def criar_eixos(fig, visao):
    if visao == "painel":
        grade = fig.add_gridspec(
            2, 2, left=0.07, right=0.97, top=0.77, bottom=0.07,
            hspace=0.45, wspace=0.28,
        )
        return [fig.add_subplot(grade[i, j]) for i in range(2) for j in range(2)]
    grade = fig.add_gridspec(1, 1, left=0.07, right=0.97, top=0.77, bottom=0.07)
    return [fig.add_subplot(grade[0, 0])]


# ---------- Interface ----------

class PainelFutebol:
    def __init__(self, dados):
        self.dados = dados
        self.visao = "painel"
        self.n = 10
        self.tema_nome = "claro"
        self.eixos = []
        self.botoes = {}

        self.fig = plt.figure(figsize=(18, 11))
        try:
            self.fig.canvas.manager.set_window_title("Análise estatística de futebol")
        except Exception:
            pass

        self.titulo = self.fig.text(
            0.5, 0.975, "ANÁLISE ESTATÍSTICA DO DESEMPENHO DE JOGADORES",
            ha="center", va="top", fontsize=18, fontweight="bold",
        )
        self.subtitulo = self.fig.text(
            0.5, 0.94, "", ha="center", va="top", fontsize=10,
        )
        self.rotulo_top = self.fig.text(
            0.02, 0.8375, "Top N:", fontsize=10, va="center", fontweight="bold",
        )

        self._criar_menus()
        self.fig.canvas.mpl_connect("key_press_event", self._tecla)
        self.atualizar()

    def _botao(self, rect, texto, acao, chave):
        eixo = self.fig.add_axes(rect)
        for spine in eixo.spines.values():
            spine.set_visible(False)
        botao = Button(eixo, texto)
        botao.on_clicked(acao)
        self.botoes[chave] = botao

    def _criar_menus(self):
        largura, espaco = 0.10, 0.0125
        for i, (chave, rotulo) in enumerate(VISOES.items()):
            x = 0.02 + i * (largura + espaco)
            self._botao([x, 0.875, largura, 0.045], rotulo,
                        lambda _e, v=chave: self.mudar_visao(v), f"visao_{chave}")

        x = 0.02 + len(VISOES) * (largura + espaco)
        self._botao([x, 0.875, largura, 0.045], "Tema",
                    lambda _e: self.alternar_tema(), "tema")
        self._botao([x + largura + espaco, 0.875, largura, 0.045], "Salvar PNG",
                    lambda _e: self.salvar(), "png")

        for i, n in enumerate(TOPS):
            x = 0.10 + i * 0.09
            self._botao([x, 0.815, 0.08, 0.045], f"Top {n}",
                        lambda _e, t=n: self.mudar_top(t), f"top_{n}")

    @staticmethod
    def _estilo_botao(botao, tema, ativo):
        cor = tema["botao_ativo"] if ativo else tema["botao"]
        botao.color = cor
        botao.hovercolor = tema["botao_ativo"] if ativo else tema["grade"]
        botao.ax.set_facecolor(cor)
        botao.label.set_color(tema["texto_ativo"] if ativo else tema["texto_botao"])
        botao.label.set_fontweight("bold" if ativo else "normal")

    def atualizar(self):
        tema = TEMAS[self.tema_nome]
        self.fig.patch.set_facecolor(tema["fundo"])
        self.titulo.set_color(tema["titulo"])
        self.subtitulo.set_text(
            f"Base: jogadores_reais.csv · {len(self.dados)} jogadores com mais gols · "
            f"exibindo Top {self.n}"
        )
        self.subtitulo.set_color(tema["subtitulo"])
        self.rotulo_top.set_color(tema["titulo"])

        for ax in self.eixos:
            ax.remove()
        self.eixos = criar_eixos(self.fig, self.visao)

        if self.visao == "painel":
            desenhos = [grafico_gols, grafico_assistencias,
                        grafico_media, grafico_clubes]
        else:
            desenhos = [FUNCOES[self.visao]]
        for ax, funcao in zip(self.eixos, desenhos):
            funcao(ax, self.dados, self.n, tema)

        for chave, botao in self.botoes.items():
            if chave.startswith("visao_"):
                ativo = chave == f"visao_{self.visao}"
            elif chave.startswith("top_"):
                ativo = chave == f"top_{self.n}"
            else:
                ativo = False
            self._estilo_botao(botao, tema, ativo)

        self.botoes["tema"].label.set_text(
            "Tema escuro" if self.tema_nome == "claro" else "Tema claro"
        )
        self.fig.canvas.draw_idle()

    def mudar_visao(self, visao):
        self.visao = visao
        self.atualizar()

    def mudar_top(self, n):
        self.n = n
        self.atualizar()

    def alternar_tema(self):
        self.tema_nome = "escuro" if self.tema_nome == "claro" else "claro"
        self.atualizar()

    def salvar(self):
        for botao in self.botoes.values():
            botao.ax.set_visible(False)
        nome = f"futebol_{self.visao}_top{self.n}.png"
        self.fig.savefig(nome, dpi=150, facecolor=self.fig.get_facecolor())
        for botao in self.botoes.values():
            botao.ax.set_visible(True)
        self.fig.canvas.draw_idle()
        print(f"Imagem salva como {nome}")

    def _tecla(self, evento):
        tecla = evento.key or ""
        visoes = list(VISOES)
        if tecla.isdigit() and 1 <= int(tecla) <= len(visoes):
            self.mudar_visao(visoes[int(tecla) - 1])
        elif tecla == "t":
            self.alternar_tema()
        elif tecla == "s":
            self.salvar()
        elif tecla in ("+", "-"):
            i = TOPS.index(self.n)
            i = min(i + 1, len(TOPS) - 1) if tecla == "+" else max(i - 1, 0)
            self.mudar_top(TOPS[i])


def main():
    dados = carregar_dados()
    janela = PainelFutebol(dados)  # noqa: F841 (mantém a referência viva)
    plt.show()


if __name__ == "__main__":
    main()