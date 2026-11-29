"""Tema visual UERJ Finance para gráficos de matplotlib.

Uso:
    from tema_uerj import aplicar_tema, grafico_barras, grafico_linha
"""
from pathlib import Path
import matplotlib as mpl
import math
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib import font_manager as fm

# Paleta institucional (manual de marca)
CORES = {
    "marinho_escuro": "#19202f",
    "marinho":        "#242840",
    "petroleo":       "#19293b",
    "azul_escuro":    "#143e6e",
    "azul":           "#004aad",
    "amarelo":        "#f9b53f",
    "laranja":        "#ff995b",
}
# Ordem de uso das séries (azul escuro primeiro, amarelo como contraste)
CICLO = [CORES["azul_escuro"], CORES["amarelo"], CORES["marinho"], CORES["laranja"], CORES["azul"]]
TEXTO = CORES["marinho_escuro"]
GRADE = "#e3e6ec"
SECUNDARIO = "#6b7280"

_FONTES = Path(__file__).parent / "fonts"


def aplicar_tema():
    """Registra a Rubik (arquivos em ./fonts) e configura os padrões do matplotlib."""
    for f in _FONTES.glob("Rubik-*.ttf"):
        fm.fontManager.addfont(str(f))
    mpl.rcParams.update({
        "font.family": "Rubik",
        "font.size": 8,
        "text.color": TEXTO,
        "axes.edgecolor": GRADE,
        "axes.labelcolor": SECUNDARIO,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "grid.color": GRADE,
        "grid.linewidth": 0.6,
        "xtick.color": SECUNDARIO,
        "ytick.color": SECUNDARIO,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "savefig.facecolor": "white",
    })


def _moldura(fig, ax, titulo, subtitulo, fonte):
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
    ax.set_title(titulo, fontsize=10, fontweight="bold", color=TEXTO, pad=16 if subtitulo else 10)
    if subtitulo:
        ax.text(0.5, 1.03, subtitulo, transform=ax.transAxes, ha="center", va="bottom",
                fontsize=7, color=SECUNDARIO)
    if fonte:
        fig.text(0.02, 0.012, f"Fonte: {fonte} | Elaboração Própria", fontsize=6,
                 style="italic", color=SECUNDARIO, ha="left", va="bottom")


def _rotulo(valor, casas, sufixo):
    return f"{valor:.{casas}f}".replace(".", ",") + sufixo


def grafico_barras(categorias, series, titulo, fonte, subtitulo=None, casas=2, sufixo="",
                   tamanho=(4.2, 3.0), arquivo=None, destacar_ultimo=False,
                   linha_ref=None, cores_barras=None):
    """linha_ref: valor de referência desenhado como linha tracejada (ex.: 50 nos PMIs).
    cores_barras: lista de cores, uma por categoria (só para 1 série)."""
    """Barras verticais. series = {"nome": [valores]}; várias séries viram barras agrupadas."""
    aplicar_tema()
    fig, ax = plt.subplots(figsize=tamanho)
    n = len(series)
    largura = 0.7 / n
    for i, (nome, valores) in enumerate(series.items()):
        cor = CICLO[i % len(CICLO)]
        x = [j + (i - (n - 1) / 2) * largura for j in range(len(categorias))]
        cores = [cor] * len(valores)
        if destacar_ultimo and n == 1:
            cores[-1] = CORES["amarelo"]
        if cores_barras and n == 1:
            cores = list(cores_barras)
        barras = ax.bar(x, valores, width=largura * 0.92, color=cores, zorder=3, label=nome)
        for b, v in zip(barras, valores):
            desloc = 3 if v >= 0 else -3
            ax.annotate(_rotulo(v, casas, sufixo), (b.get_x() + b.get_width() / 2, v),
                        xytext=(0, desloc), textcoords="offset points", ha="center",
                        va="bottom" if v >= 0 else "top", fontsize=6.5, fontweight="medium", color=TEXTO)
    ax.set_xticks(range(len(categorias)), categorias)
    if _precisa_girar(categorias):
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right", fontsize=6.5)
    ax.axhline(0, color=SECUNDARIO, linewidth=0.8, zorder=4)
    if linha_ref is not None:
        ax.axhline(linha_ref, color=CORES["laranja"], linewidth=1, linestyle="--", zorder=2)
        ax.text(1.0, linha_ref, f" {linha_ref:g}".replace(".", ","), transform=ax.get_yaxis_transform(),
                ha="left", va="center", fontsize=6.5, color=CORES["laranja"])
    ax.margins(y=0.15)
    ax.grid(False)                                   # sem listras de fundo
    ax.spines['left'].set_visible(True)              # mantém só os eixos X e Y
    ax.spines['left'].set_color(SECUNDARIO)
    ax.spines['bottom'].set_color(SECUNDARIO)
    if n > 1:
        ax.legend(frameon=False, ncol=n, loc="upper center", bbox_to_anchor=(0.5, -0.1),
                  fontsize=7, handlelength=0.8, handleheight=0.8)
    _moldura(fig, ax, titulo, subtitulo, fonte)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    if arquivo:
        fig.savefig(arquivo)
    return fig


def _passo_bonito(amplitude):
    """Menor passo de grade "redondo" (1, 2, 2,5 ou 5 vezes uma potência de 10) que divide a
    amplitude em cerca de 5 intervalos."""
    import math
    if amplitude <= 0:
        return 1.0
    bruto = amplitude / 5
    potencia = 10 ** math.floor(math.log10(bruto))
    for m in (1, 2, 5, 10):
        if bruto <= m * potencia:
            return m * potencia
    return 10 * potencia


def limites_y(valores, fator=2.0):
    """Limites do eixo Y em múltiplos de um passo redondo, cobrindo cerca de `fator` vezes a
    amplitude dos dados.

    O padrão do matplotlib aperta a escala em torno dos dados: num gráfico de Selic que varia de
    13,50 a 13,75 o eixo vira 13,45-13,80, o que exagera a variação e faz duas séries próximas se
    encavalarem. Nos gráficos publicados o eixo cobre cerca do dobro da variação (13,0-14,0 nesse
    mesmo caso), que é o que `fator=2` reproduz.
    """
    vals = [v for s in valores for v in s] if isinstance(valores[0], (list, tuple)) else list(valores)
    vmin, vmax = min(vals), max(vals)
    # piso: série quase plana (duas leituras de Selic iguais) não pode virar um eixo microscópico
    amplitude = max(vmax - vmin, abs((vmin + vmax) / 2) * 0.03, 1e-9)
    alvo = amplitude * fator
    passo = _passo_bonito(alvo)
    centro = (vmin + vmax) / 2
    baixo = math.floor((centro - alvo / 2) / passo) * passo
    alto = math.ceil((centro + alvo / 2) / passo) * passo
    if vmin >= 0 > baixo:
        baixo = 0.0
    return round(baixo, 6), round(alto, 6)


def _precisa_girar(categorias):
    """Gira os rótulos do eixo X só quando eles não cabem na horizontal. A carta e o boletim
    oficiais usam rótulos curtos na horizontal (Jan, Fev, ...) mesmo com 10-12 meses; girar
    nesses casos afasta do padrão. O critério é o comprimento total, não a quantidade."""
    if not categorias:
        return False
    maior = max(len(str(c)) for c in categorias)
    return len(categorias) * maior > 48


def grafico_linha(categorias, series, titulo, fonte, subtitulo=None, casas=2, sufixo="",
                  tamanho=(4.2, 3.0), arquivo=None, rotular_pontas=True, suavizar=False,
                  cores=None, ylim=None, folga_y=None):
    """Linhas. series = {"nome": [valores]}. Rotula primeiro e último ponto.
    cores: lista opcional de cores na ordem das séries (default: CICLO)."""
    aplicar_tema()
    fig, ax = plt.subplots(figsize=tamanho)
    x = list(range(len(categorias)))
    for i, (nome, valores) in enumerate(series.items()):
        cor = (cores[i % len(cores)] if cores else CICLO[i % len(CICLO)])
        if suavizar and len(valores) > 3:
            import numpy as np
            from scipy.interpolate import PchipInterpolator
            xs = np.linspace(0, len(valores) - 1, 120)
            ax.plot(xs, PchipInterpolator(x, valores)(xs), color=cor, linewidth=2, label=nome, zorder=3)
            ax.scatter(x, valores, color=cor, s=10, zorder=4)
        else:
            ax.plot(x, valores, color=cor, linewidth=2, marker="o", markersize=3.5, label=nome, zorder=3)
        if rotular_pontas:
            for idx in (0, len(valores) - 1):
                ax.annotate(_rotulo(valores[idx], casas, sufixo), (x[idx], valores[idx]),
                            xytext=(0, 7), textcoords="offset points", ha="center",
                            fontsize=6.5, fontweight="medium", color=cor)
    ax.set_xticks(x, categorias)
    if _precisa_girar(categorias):
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right", fontsize=6.5)
    if ylim:
        ax.set_ylim(*ylim)
    elif folga_y == 0:
        ax.margins(y=0.2)                      # escala automática do matplotlib
    else:
        ax.set_ylim(*limites_y(list(series.values()), folga_y or 2.0))
    if len(series) > 1:
        ax.legend(frameon=False, ncol=len(series), loc="upper center", bbox_to_anchor=(0.5, -0.1),
                  fontsize=7)
    _moldura(fig, ax, titulo, subtitulo, fonte)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    if arquivo:
        fig.savefig(arquivo)
    return fig
