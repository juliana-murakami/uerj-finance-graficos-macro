"""Coleta de dados. Cada função devolve (categorias, valores) prontos para o gráfico.

Funcionam com internet (não rodam neste ambiente de desenvolvimento, que bloqueia as APIs).
Se uma coleta falhar, o notebook usa dados_exemplo.py e avisa na tela.

Fontes abertas e sem chave: BCB/SGS (JSON) e FRED (CSV público).
"""
import io
import pandas as pd
import requests

MESES_PT = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def sgs(codigo, inicio, fim=None):
    """Série do BCB/SGS. inicio/fim no formato 'dd/mm/aaaa'."""
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
    params = {"formato": "json", "dataInicial": inicio}
    if fim:
        params["dataFinal"] = fim
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    df = pd.DataFrame(r.json())
    df["data"] = pd.to_datetime(df["data"], dayfirst=True)
    df["valor"] = pd.to_numeric(df["valor"])
    return df.set_index("data")["valor"]


def fred(serie, inicio="2020-01-01"):
    """Série do FRED via CSV público (sem chave)."""
    r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv",
                     params={"id": serie, "cosd": inicio}, timeout=30)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), index_col=0, parse_dates=True)
    return pd.to_numeric(df.iloc[:, 0], errors="coerce").dropna()


def _mensal_do_ano(serie, ano, ultimo=True, mes_ref=None):
    """Último (ou soma) valor de cada mês do ano. mes_ref corta no mês da edição: sem isso a
    meta Selic aparece até dezembro, porque a série registra a meta vigente até a próxima
    reunião do Copom."""
    s = serie[serie.index.year == ano]
    if mes_ref:
        s = s[s.index.month <= mes_ref]
    s = s.groupby(s.index.month).last() if ultimo else s.groupby(s.index.month).sum()
    return [MESES_PT[m - 1] for m in s.index], [round(v, 2) for v in s.values]


def selic_meta_mensal(ano, mes_ref=None):
    """Selic meta (SGS 432), último valor de cada mês, de janeiro até mes_ref."""
    return _mensal_do_ano(sgs(432, f"01/01/{ano}"), ano, mes_ref=mes_ref)


def ipca_mensal(ano):
    """IPCA variação mensal (SGS 433)."""
    return _mensal_do_ano(sgs(433, f"01/01/{ano}"), ano)


def desemprego_pnad(ano):
    """Taxa de desocupação, PNAD Contínua (SGS 24369)."""
    return _mensal_do_ano(sgs(24369, f"01/01/{ano}"), ano)


def ipc_eua_mensal(ano):
    """CPI EUA, variação mensal calculada a partir do índice (FRED CPIAUCSL)."""
    s = fred("CPIAUCSL", f"{ano - 1}-12-01").pct_change() * 100
    return _mensal_do_ano(s.dropna(), ano)


def ipc_eua_anual(ano):
    """CPI EUA, variação em 12 meses (FRED CPIAUCSL)."""
    s = fred("CPIAUCSL", f"{ano - 2}-01-01").pct_change(12) * 100
    return _mensal_do_ano(s.dropna(), ano)


# --- Bolsas europeias (yfinance = Yahoo Finance, FONTE NÃO OFICIAL; uso depende do OK da diretoria) ---
# Conferido em 28/11/2026 contra a carta de out/26: DAX e FTSE batem; STOXX difere 0,13 p.p.
TICKERS_BOLSA = {"FTSE 100": "^FTSE", "STOXX Europe 600": "^STOXX", "DAX": "^GDAXI"}
_MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def bolsa_mensal(nome, inicio="2026-05-01", fim=None):
    """Fechamento mensal de um índice europeu. Retorna (categorias, valores).
    Atenção: o último mês pode ser parcial; passe fim= (exclusivo) para cortar no mês fechado."""
    import yfinance as yf
    d = yf.download(TICKERS_BOLSA[nome], start=inicio, end=fim, interval="1mo",
                    progress=False, auto_adjust=False)["Close"].squeeze().dropna()
    return [_MESES[i.month - 1] for i in d.index], [round(float(v), 2) for v in d.values]


# =====================================================================================
# v2 — coleta para TODOS os gráficos. Regra do projeto: nada digitado da publicação.
# Se uma coleta falhar, a função levanta erro e o notebook marca "[pendente]".
# =====================================================================================
import datetime as _dt
import json as _json
from pathlib import Path as _Path

MESES_COMPLETO = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto",
                  "Setembro", "Outubro", "Novembro", "Dezembro"]
_UA = {"User-Agent": "Mozilla/5.0 (UERJ Finance - coleta macro)"}


def _ym_label(periodo):
    """'2026-05' ou '202605' -> 'Mai'."""
    p = str(periodo).replace("-", "")
    return MESES_PT[int(p[4:6]) - 1]


# ---------- Brasil (BCB/SGS) ----------
def desemprego_pnad_meses(mes_ref, n=3):
    """Últimos n meses até mes_ref da taxa de desocupação (SGS 24369, trimestre móvel)."""
    ano = _dt.date.today().year
    s = sgs(24369, f"01/01/{ano - 1}")
    s = s[(s.index.year < ano) | (s.index.month <= mes_ref)]
    s = s.groupby([s.index.year, s.index.month]).last().tail(n)
    return [MESES_COMPLETO[m - 1] for (_, m) in s.index], [round(float(v), 1) for v in s.values]


def desemprego_trimestral(ano):
    """Desocupação ao fim de cada trimestre do ano (mar, jun, set, dez) — SGS 24369."""
    s = sgs(24369, f"01/01/{ano}")
    por_mes = s.groupby(s.index.month).last()
    cats, vals = [], []
    for i, m in enumerate([3, 6, 9, 12], 1):
        if m in por_mes.index:
            cats.append(f"{i}º tri")
            vals.append(round(float(por_mes[m]), 1))
    if not cats:
        raise RuntimeError("SGS 24369 sem dado no ano")
    return cats, vals


def selic_por_reuniao(ano):
    """Meta Selic em vigor no começo do ano e após cada mudança (SGS 432)."""
    s = sgs(432, f"01/12/{ano - 1}").resample("D").ffill()
    dd = s[s.index.year == ano]
    mudou = dd[dd.diff().fillna(0) != 0]
    cats, vals = [], []
    if mudou.empty or mudou.index[0].month != 1:
        cats.append("Jan"); vals.append(float(dd.iloc[0]))
    for data, v in mudou.items():
        cats.append(MESES_PT[data.month - 1]); vals.append(float(v))
    return cats, vals


# ---------- Brasil: balança comercial (MDIC / Comex Stat) ----------
def balanca_comercial_mdic(ano, mes_ref, n=7):
    """Saldo mensal da balança comercial, US$ bi — SGS 22707.

    A API do Comex Stat (MDIC) devolvia erro interno de banco de dados de forma recorrente. O
    Banco Central publica o mesmo saldo (conceito de Balanço de Pagamentos, origem
    MDIC/Siscomex) na SGS, que é estável.
    """
    ano_corrente = _dt.date.today().year
    s = sgs(22707, f"01/01/{ano_corrente - 1}")
    s = s[(s.index.year < ano) | ((s.index.year == ano) & (s.index.month <= mes_ref))]
    s = s.groupby([s.index.year, s.index.month]).last().tail(n)
    if s.empty:
        raise RuntimeError("SGS 22707 (balança comercial) devolveu vazio")
    return [MESES_COMPLETO[m - 1] for (_, m) in s.index], [round(float(v) / 1000, 3) for v in s.values]


# ---------- Brasil: Focus (BCB, Olinda) ----------
_OLINDA = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"


def _focus(entidade, filtro, top=60):
    """Consulta o Olinda montando a URL na mão (o Olinda recusa o '+' no lugar de %20 nos filtros)."""
    from urllib.parse import quote
    url = (_OLINDA + entidade + "?$top=" + str(top) + "&$format=json&$filter=" + quote(filtro, safe="")
           + "&$orderby=" + quote("Data desc", safe=""))
    r = requests.get(url, timeout=40)
    if r.status_code != 200:
        raise RuntimeError(f"Olinda HTTP {r.status_code}: {r.text[:200]!r} | {url[-160:]}")
    df = pd.DataFrame(r.json()["value"])
    if df.empty:
        raise RuntimeError(f"Focus sem dados para: {filtro}")
    df["Data"] = pd.to_datetime(df["Data"])
    return df


def _focus_anual(indicador, ano):
    base = f"Indicador eq '{indicador}' and DataReferencia eq '{ano}'"
    erros = []
    for extra in (" and baseCalculo eq 0", " and baseCalculo eq '0'", ""):
        try:
            df = _focus("ExpectativasMercadoAnuais", base + extra)
            if "baseCalculo" in df.columns and not extra:
                df = df[df["baseCalculo"].astype(str) == "0"]
            if not df.empty:
                return df
        except Exception as e:
            erros.append(str(e)[:150])
    raise RuntimeError(f"Focus '{indicador}' {ano}: " + " || ".join(erros))


def focus_semana(ano):
    """Mediana do Focus para o ano: semana anterior x semana atual (IPCA, PIB, Câmbio, Selic)."""
    # Sem a Selic: na mesma escala que IPCA (~5) e PIB (~1,8) ela achata as outras barras, e o
    # boletim publicado também não a traz aqui. Ela tem os gráficos BL-02 e BL-03.
    rotulos = {"IPCA": "IPCA", "PIB Total": "PIB", "Câmbio": "Dólar"}
    cats, ant, atu = [], [], []
    for ind, rot in rotulos.items():
        df = _focus_anual(ind, ano)
        por_data = df.groupby("Data")["Mediana"].last().sort_index()
        d0 = por_data.index[-1]
        antes = por_data[por_data.index <= d0 - pd.Timedelta(days=7)]
        if antes.empty:
            raise RuntimeError(f"Focus sem a semana anterior para {ind}")
        cats.append(rot); ant.append(round(float(antes.iloc[-1]), 2)); atu.append(round(float(por_data.iloc[-1]), 2))
    return cats, {"Semana anterior": ant, "Semana atual": atu}


def focus_selic_historico(ano, n=4):
    """Mediana do Focus para a Selic de fim de ano nas últimas n semanas, com a Selic vigente
    como referência. Semana fecha na sexta porque é a data-base do Focus."""
    df = _focus_anual("Selic", ano)
    s = df.groupby("Data")["Mediana"].last().sort_index()
    s = s.resample("W-FRI").last().dropna().tail(n)   # 1 ponto por semana p/ a linha ter movimento
    atual = float(sgs(432, f"01/{_dt.date.today().month:02d}/{_dt.date.today().year}").iloc[-1])
    cats = [f"{d.day} de {MESES_PT[d.month - 1].lower()}." for d in s.index]
    return cats, {f"Focus: Selic fim de {ano}": [round(float(v), 2) for v in s.values],
                  "Selic atual": [round(atual, 2)] * len(cats)}


# ---------- EUA ----------
def casas_novas_eua(n=7):
    """Vendas de casas novas, mil unidades SAAR (FRED HSN1F, Census Bureau)."""
    s = fred("HSN1F", f"{_dt.date.today().year - 1}-01-01").tail(n)
    return [MESES_PT[d.month - 1] for d in s.index], [round(float(v), 0) for v in s.values]


def estoque_petroleo_variacao(n=6):
    """Variação semanal dos estoques de petróleo bruto (ex-SPR), milhões de barris — EIA WCESTUS1."""
    r = requests.get("https://www.eia.gov/dnav/pet/hist_xls/WCESTUS1w.xls", timeout=60, headers=_UA)
    r.raise_for_status()
    df = pd.read_excel(io.BytesIO(r.content), sheet_name="Data 1", skiprows=2)  # precisa de: pip install xlrd
    s = df.set_index(df.columns[0]).iloc[:, 0].astype(float).dropna()
    var = (s.diff() / 1000).dropna().tail(n)
    return [pd.Timestamp(d).strftime("%d/%m") for d in var.index], [round(float(v), 2) for v in var.values]


# ---------- Europa (Eurostat) ----------
def _eurostat(dataset, **filtros):
    url = f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"
    r = requests.get(url, params={"format": "JSON", "lang": "EN", **filtros}, timeout=40)
    r.raise_for_status()
    j = r.json()
    valores = j.get("value") or {}
    if not valores:
        raise RuntimeError(f"Eurostat {dataset} devolveu vazio para {filtros}")
    pos = {v: k for k, v in j["dimension"]["time"]["category"]["index"].items()}
    return {pos[int(p)]: float(v) for p, v in valores.items()}


def hicp_zona_euro(ano, mes_ref, n=6):
    """HICP, variação anual (%) — Eurostat prc_hicp_minr (o prc_hicp_manr foi descontinuado)."""
    d = _eurostat("prc_hicp_minr", geo="EA", coicop18="TOTAL", unit="RCH_A", sinceTimePeriod=f"{ano - 1}-01")
    chaves = sorted(k for k in d if k <= f"{ano}-{mes_ref:02d}")[-n:]
    return [_ym_label(k) for k in chaves], [round(d[k], 1) for k in chaves]


def comercio_zona_euro():
    """Exportações e importações extra-UE27, € bi, último mês (Eurostat ext_st_eu27_2020sitc).

    Dataset antigo (ei_eteu27_2020_m) parece ter sido descontinuado/renomeado;
    ext_st_eu27_2020sitc é o dataset atual de comércio extra-UE por grupo SITC (TOTAL = todos os produtos).
    """
    v = {}
    for fluxo in ("EXP", "IMP"):
        d = _eurostat("ext_st_eu27_2020sitc", geo="EU27_2020", partner="EXT_EU27_2020",
                      sitc06="TOTAL", indic_et="TRD_VAL", stk_flow=fluxo,
                      sinceTimePeriod=f"{_dt.date.today().year - 1}-01")
        v[fluxo] = d
    ultimo = max(set(v["EXP"]) & set(v["IMP"]))
    return ["Exportações", "Importações"], [round(v["EXP"][ultimo] / 1000, 1), round(v["IMP"][ultimo] / 1000, 1)], ultimo


# ---------- DBnomics ----------
# Agregador institucional (CEPREMAP) que republica séries de institutos oficiais por API aberta,
# sem chave. Previsto no Épico 1 como fonte para China e Zona do Euro.
_DBNOMICS = "https://api.db.nomics.world/v22"


def dbnomics_buscar(termo, provider=None, limite=20):
    """Procura séries no DBnomics. Use pra DESCOBRIR o código antes de fixar no código final.
    Ex.: dbnomics_buscar("china consumer price index", provider="NBS")
    Devolve lista de (codigo_completo, nome)."""
    params = {"q": termo, "limit": limite}
    if provider:
        params["providers"] = provider
    r = requests.get(f"{_DBNOMICS}/search", params=params, timeout=40)
    r.raise_for_status()
    docs = r.json().get("results", {}).get("docs", [])
    return [(d.get("code") or f"{d.get('provider_code')}/{d.get('code')}", d.get("name", "")) for d in docs]


def dbnomics_serie(caminho):
    """Série do DBnomics: caminho = 'PROVIDER/DATASET/SERIE'. Devolve {'AAAA-MM': valor}."""
    r = requests.get(f"{_DBNOMICS}/series/{caminho}", params={"observations": "true"}, timeout=40)
    r.raise_for_status()
    docs = r.json().get("series", {}).get("docs", [])
    if not docs:
        raise RuntimeError(f"DBnomics: série {caminho} não encontrada")
    d = docs[0]
    saida = {p: float(v) for p, v in zip(d["period"], d["value"]) if v is not None and v != "NA"}
    if not saida:
        raise RuntimeError(f"DBnomics: série {caminho} veio vazia")
    return saida


# ---------- China (NBS, base de dados oficial data.stats.gov.cn) ----------
_NBS = "https://data.stats.gov.cn/english/easyquery.htm"
_NBS_CACHE = _Path(__file__).parent / "nbs_arvore_cache.json"


def _nbs_get(params):
    r = requests.get(_NBS, params=params, timeout=40, headers=_UA)
    r.raise_for_status()
    return r.json()


def nbs_serie(codigo, n_meses=40):
    """Série mensal da base do NBS: {'AAAAMM': valor}."""
    dfwds = _json.dumps([{"wdcode": "zb", "valuecode": codigo}, {"wdcode": "sj", "valuecode": f"LAST{n_meses}"}])
    j = _nbs_get({"m": "QueryData", "dbcode": "hgyd", "rowcode": "zb", "colcode": "sj", "wds": "[]", "dfwds": dfwds})
    nos = j["returndata"]["datanodes"]
    saida = {}
    for no in nos:
        sj = next(w["valuecode"] for w in no["wds"] if w["wdcode"] == "sj")
        if no["data"].get("hasdata"):
            saida[sj] = float(no["data"]["data"])
    if not saida:
        raise RuntimeError(f"NBS sem dados para {codigo}")
    return saida


def _nbs_arvore(limite=400):
    """Nomes e códigos dos indicadores mensais (hgyd), com cache em arquivo."""
    if _NBS_CACHE.exists():
        return _json.loads(_NBS_CACHE.read_text(encoding="utf8"))
    nos, fila, chamadas = {}, ["zb"], 0
    while fila and chamadas < limite:
        pai = fila.pop(0)
        chamadas += 1
        for f in _nbs_get({"id": pai, "dbcode": "hgyd", "wdcode": "zb", "m": "getTree"}):
            nos[f["id"]] = f["name"]
            if f.get("isParent"):
                fila.append(f["id"])
    _NBS_CACHE.write_text(_json.dumps(nos, ensure_ascii=False), encoding="utf8")
    return nos


def nbs_achar(candidatos):
    """candidatos: lista de (palavras_que_devem_aparecer, palavras_proibidas). Devolve (codigo, nome)."""
    nos = _nbs_arvore()
    for inclui, exclui in candidatos:
        for cod, nome in nos.items():
            n = nome.lower()
            if all(p in n for p in inclui) and not any(p in n for p in exclui):
                return cod, nome
    termos = {p for inc, _ in candidatos for p in inc}
    parecidos = [f"{c}: {n}" for c, n in nos.items() if any(t in n.lower() for t in termos)][:12]
    raise RuntimeError("código do NBS não encontrado. Parecidos: " + " | ".join(parecidos))


_NBS_INDICADORES = {
    "ipc": {"codigo": "A01010101"},   # CPI, mesmo mês do ano anterior = 100 (confirmado na documentação do pacote nbsc)
    "ipc_mensal": {"codigo": "A01030101"},   # CPI, mês anterior = 100
    "ipp": {"buscar": [(["producer price", "same month last year"], ["purchasing"]),
                       (["producer price", "last year"], ["purchasing", "accumulat"])]},
    "pmi": {"buscar": [(["purchasing manager", "manufactur"], ["non"]), (["manufacturing", "pmi"], ["non"])]},
    "varejo": {"buscar": [(["retail sales", "same month last year"], []),
                          (["retail sales", "consumer goods", "growth"], ["accumul"])]},
}


def _nbs_indicador(chave, n_meses=40):
    cfg = _NBS_INDICADORES[chave]
    cod = cfg.get("codigo") or nbs_achar(cfg["buscar"])[0]
    nome = _nbs_arvore().get(cod, "") if "buscar" in cfg else ""
    s = nbs_serie(cod, n_meses)
    subtrair = 100.0 if (chave in ("ipc", "ipc_mensal") or "=100" in nome.replace(" ", "")) else 0.0
    if chave == "pmi":
        subtrair = 0.0
    return {k: round(v - subtrair, 2) for k, v in s.items()}


def china_comparativo(chave, ano, mes_ref):
    """Últimos dois meses até mes_ref, ano anterior x ano atual (IPC, IPP, PMI)."""
    s = _nbs_indicador(chave)
    meses = [mes_ref - 1, mes_ref]
    cats = [MESES_COMPLETO[m - 1] for m in meses]
    series = {}
    for a in (ano - 1, ano):
        vals = [s.get(f"{a}{m:02d}") for m in meses]
        if None in vals:
            raise RuntimeError(f"NBS sem {chave} para {a}: {dict(zip(cats, vals))}")
        series[str(a)] = vals
    return cats, series


def china_varejo_mesmo_mes(ano, mes_ref, anos=3):
    """Vendas no varejo, variação anual no mesmo mês de cada ano."""
    s = _nbs_indicador("varejo", 80)
    cats, vals = [], []
    for a in range(ano - anos + 1, ano + 1):
        v = s.get(f"{a}{mes_ref:02d}")
        if v is None:
            raise RuntimeError(f"NBS sem varejo de {a}-{mes_ref:02d}")
        cats.append(str(a)); vals.append(v)
    return cats, vals


def china_ipc_mensal(ano, mes_ref, n=6):
    """IPC China, variação mensal (%) — NBS, mês anterior = 100."""
    s = _nbs_indicador("ipc_mensal")
    chaves = sorted(k for k in s if k <= f"{ano}{mes_ref:02d}")[-n:]
    return [MESES_PT[int(k[4:]) - 1] for k in chaves], [s[k] for k in chaves]
