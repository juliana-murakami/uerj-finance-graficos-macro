"""
coleta_extra.py — coletas que dependem de scraping (v3). Nada é digitado: se algo falhar, levanta erro.
Fontes NÃO oficiais (privadas): ISM, S&P Global PMI (Brasil e RatingDog China).
Fonte oficial por scraping de PDF: Novo CAGED (MTE).
Requisitos: pip install requests pandas pdfplumber
"""
import io
import re
import time as _time
import datetime as _dt
from urllib.parse import urljoin as _urljoin
import requests
from coleta import fred, MESES_PT, MESES_COMPLETO

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
       "Accept-Language": "en-US,en;q=0.9,pt-BR;q=0.8"}
_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
_EN3 = [m[:3] for m in _EN]
_PT = ["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def _get(url, **kw):
    r = requests.get(url, headers=_UA, timeout=60, **kw)
    r.raise_for_status()
    return r


def _texto_html(html):
    html = re.sub(r"(?is)<(script|style).*?</\1>", " ", html)
    html = re.sub(r"(?s)<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", html.replace("&nbsp;", " "))


# ---------------------------------------------------------------- ISM (privado) ----
def ism_manufatura(ano, mes_ref, n=6):
    """ISM Manufacturing PMI, via TradingEconomics.

    O ismworld.org passou a derrubar a conexão (RemoteDisconnected) mesmo com intervalo entre
    requisições, então a raspagem direta foi abandonada.
    """
    # business-confidence, e não manufacturing-pmi: no TradingEconomics esse segundo slug é o PMI
    # da S&P Global, outro índice. O ISM fica sob o rótulo genérico de confiança industrial.
    return _pmi_tradingeconomics("united-states/business-confidence", ano, mes_ref, n)


# ---------------------------------------------------------------- China: NBS (press releases) ----
# data.stats.gov.cn devolve 403 para acesso automatizado. Os press releases em inglês do mesmo
# instituto são HTML comum e trazem o número na frase de abertura. O índice é paginado
# (index.html, index_1.html, index_2.html, ...) e o título completo do release fica no atributo title= da
# tag <a> — o texto visível vem truncado.

_NBS_BASE = "https://www.stats.gov.cn/english/PressRelease/"
_NBS_SOBE = r"increased|rose|grew|went\s+up|climbed|was\s+up|an?\s+increase|an?\s+rise|growth|up"
_NBS_DESCE = r"decreased|fell|declined|dropped|went\s+down|was\s+down|an?\s+decrease|an?\s+decline|an?\s+drop|an?\s+fall|down"


def _nbs_lista_releases(pagina):
    """Uma página do índice: [(titulo, url, data_publicacao), ...], mais recentes primeiro."""
    url = _NBS_BASE if pagina == 1 else f"{_NBS_BASE}index_{pagina - 1}.html"  # 2ª página = index_1.html
    html = _get(url).text
    saida = []
    for m in re.finditer(r"<a\s([^>]*?)>(.*?)</a>", html, re.S | re.I):
        attrs, texto = m.group(1), _texto_html(m.group(2)).strip()
        href = re.search(r"""href=["']([^"']+)["']""", attrs, re.I)
        if not href or not href.group(1).endswith(".html"):
            continue
        titulo_attr = re.search(r"""title=["']([^"']*)["']""", attrs, re.I)
        titulo = (titulo_attr.group(1).strip() if titulo_attr and titulo_attr.group(1).strip() else texto)
        if not titulo or "chinese" in titulo.lower():
            continue
        link = _urljoin(url, href.group(1))
        d = re.search(r"/t(\d{4})(\d{2})(\d{2})_", link)
        data_pub = _dt.date(int(d.group(1)), int(d.group(2)), int(d.group(3))) if d else None
        saida.append((titulo, link, data_pub))
    return saida


def _nbs_mes_de_referencia(titulo, data_pub):
    """(ano, mes) a que o release se refere. Usa o título ('... for October 2026', e no caso de
    acumulados '... from January to October 2026' -> pega o último mês citado). Se o título vier
    truncado sem o ano, usa o nome do mês + a data de publicação."""
    com_ano = re.findall(r"(" + "|".join(_EN) + r")\s+(20\d\d)", titulo, re.I)
    if com_ano:
        mes, ano = com_ano[-1]
        return int(ano), [e.lower() for e in _EN].index(mes.lower()) + 1
    so_mes = [i + 1 for i, nome in enumerate(_EN) if re.search(rf"\b{nome[:4]}", titulo, re.I)]
    if so_mes and data_pub:
        mes = so_mes[-1]
        return (data_pub.year if mes <= data_pub.month else data_pub.year - 1), mes
    return None


def _nbs_buscar(padrao_titulo, meses_alvo, max_paginas=40):
    """Varre o índice UMA vez e devolve ({(ano, mes): url}, diagnóstico) para os releases cujo
    título bata com padrao_titulo e cujo mês de referência esteja em meses_alvo."""
    alvo, achados, vistos, paginas_ok, exemplos, erro = set(meses_alvo), {}, 0, 0, [], None
    for pagina in range(1, max_paginas + 1):
        if pagina > 1:
            _time.sleep(0.6)
        try:
            lista = _nbs_lista_releases(pagina)
        except Exception as e:
            erro = f"pág. {pagina}: {type(e).__name__}"
            break
        if not lista:
            erro = f"pág. {pagina} sem links reconhecidos"
            break
        paginas_ok += 1
        vistos += len(lista)
        for titulo, url, data_pub in lista:
            if not re.search(padrao_titulo, titulo, re.I):
                continue
            if len(exemplos) < 4:
                exemplos.append(titulo[:70])
            ref = _nbs_mes_de_referencia(titulo, data_pub)
            if ref in alvo:
                achados.setdefault(ref, url)
        if alvo <= set(achados):
            break
    diag = (f"{paginas_ok} págs, {vistos} releases; títulos que bateram: {exemplos or 'NENHUM'}; "
            f"achei {sorted(achados)} de {sorted(alvo)}" + (f"; parou em {erro}" if erro else ""))
    faltando = sorted(alvo - set(achados))
    if faltando:
        raise RuntimeError(f"NBS: faltaram os releases de {faltando} ({diag})")
    return achados


def _nbs_variacao(txt, assunto, fecho, contexto):
    """Variação percentual com sinal a partir da frase de abertura do release.
    Ex.: assunto='CPI', fecho='year on year' -> 'o CPI increased by 0.7% year on year' = +0,7.
    Trata 'remained unchanged' como 0,0 (o NBS usa isso quando a variação é nula)."""
    meio = r"[^.]{0,200}?"
    if re.search(rf"{assunto}{meio}unchanged{meio}{fecho}", txt, re.I):
        return 0.0
    m = re.search(rf"{assunto}{meio}({_NBS_SOBE}|{_NBS_DESCE})(?:\s+by|\s+of)?\s+(\d+(?:\.\d+)?)\s*(?:%|percent){meio}{fecho}",
                  txt, re.I)
    if not m:
        m = re.search(rf"{fecho}[,\s]{{0,3}}{meio}({_NBS_SOBE}|{_NBS_DESCE})(?:\s+by|\s+of)?\s+(\d+(?:\.\d+)?)\s*(?:%|percent)",
                      txt, re.I)
    if not m:
        trecho = re.search(rf"{assunto}.{{0,260}}", txt, re.I | re.S)
        raise RuntimeError(f"NBS: não achei a variação ({assunto} / {fecho}) em {contexto}; "
                           f"texto: {(trecho.group(0) if trecho else txt[:260])!r}")
    sinal = -1.0 if re.match(_NBS_DESCE, m.group(1), re.I) else 1.0
    return round(sinal * float(m.group(2)), 2)


def _nbs_texto(url):
    return _texto_html(_get(url).text)


# --- indicadores ---------------------------------------------------------------------------
def china_pmi_oficial(ano, mes_ref):
    """CN-03: PMI industrial oficial (NBS), 2 últimos meses, ano atual x ano anterior."""
    meses = [mes_ref - 1, mes_ref]
    alvos = [(a, m) for a in (ano - 1, ano) for m in meses]
    urls = _nbs_buscar(r"Purchasing Managers", alvos)
    series = {}
    for a in (ano - 1, ano):
        vals = []
        for m in meses:
            txt = _nbs_texto(urls[(a, m)])
            achou = re.search(r"manufacturing industry\s+(?:was|came in at|stood at)\s*(\d{2}\.\d)\s*(?:percent|%)", txt, re.I) \
                or re.search(r"\(PMI\)[^.]{0,100}?(\d{2}\.\d)\s*(?:percent|%)", txt, re.I)
            if not achou:
                raise RuntimeError(f"NBS: não li o PMI de {m}/{a} ({urls[(a, m)]})")
            vals.append(float(achou.group(1)))
            _time.sleep(0.6)
        series[str(a)] = vals
    return [MESES_COMPLETO[m - 1] for m in meses], series


def china_ipc_oficial(ano, mes_ref):
    """CN-01: IPC da China, variação anual (%), 2 últimos meses, ano atual x ano anterior."""
    meses = [mes_ref - 1, mes_ref]
    alvos = [(a, m) for a in (ano - 1, ano) for m in meses]
    urls = _nbs_buscar(r"Consumer Price Index", alvos)
    series = {}
    for a in (ano - 1, ano):
        vals = []
        for m in meses:
            vals.append(_nbs_variacao(_nbs_texto(urls[(a, m)]), r"CPI", r"year\s+on\s+year", f"IPC {m}/{a}"))
            _time.sleep(0.6)
        series[str(a)] = vals
    return [MESES_COMPLETO[m - 1] for m in meses], series


def china_ipc_mensal_oficial(ano, mes_ref, n=6):
    """BL-08: IPC da China, variação mensal (%), últimos n meses."""
    alvos, a, m = [], ano, mes_ref
    for _ in range(n):
        alvos.append((a, m))
        m -= 1
        if m == 0:
            a, m = a - 1, 12
    urls = _nbs_buscar(r"Consumer Price Index", alvos)
    chaves = sorted(alvos)
    vals = []
    for k in chaves:
        vals.append(_nbs_variacao(_nbs_texto(urls[k]), r"CPI", r"month\s+on\s+month", f"IPC mensal {k[1]}/{k[0]}"))
        _time.sleep(0.6)
    return [MESES_PT[k[1] - 1] for k in chaves], vals


def china_ipp_oficial(ano, mes_ref):
    """CN-02: IPP (preços ao produtor industrial), variação anual (%), 2 meses x 2 anos."""
    meses = [mes_ref - 1, mes_ref]
    alvos = [(a, m) for a in (ano - 1, ano) for m in meses]
    urls = _nbs_buscar(r"Producer Price", alvos)
    series = {}
    for a in (ano - 1, ano):
        vals = []
        for m in meses:
            vals.append(_nbs_variacao(_nbs_texto(urls[(a, m)]), r"(?:PPI|producer price)",
                                      r"year\s+on\s+year", f"IPP {m}/{a}"))
            _time.sleep(0.6)
        series[str(a)] = vals
    return [MESES_COMPLETO[m - 1] for m in meses], series


def china_varejo_oficial(ano, mes_ref, anos=3):
    """CN-04: vendas no varejo, variação anual (%) no mesmo mês de cada ano."""
    alvos = [(a, mes_ref) for a in range(ano - anos + 1, ano + 1)]
    urls = _nbs_buscar(r"Retail Sales", alvos)
    cats, vals = [], []
    for a, m in alvos:
        txt = _nbs_texto(urls[(a, m)])
        # o número do mês está na tabela do release (1ª coluna de variação, a do mês; a 2ª é o acumulado)
        linha = re.search(r"Total retail sales of consumer goods\W+\d[\d,]*\W+(-?\d+(?:\.\d+)?)\W+\d[\d,]*\W+-?\d",
                          txt, re.I)
        if linha:
            vals.append(float(linha.group(1)))
        else:
            vals.append(_nbs_variacao(txt, r"retail sales", r"year[\s-]on[\s-]year", f"varejo {m}/{a}"))
        cats.append(str(a))
        _time.sleep(0.6)
    return cats, vals


# ---------------------------------------------------------------- PMI (S&P Global, via TradingEconomics) ----
# A listagem de releases do pmi.spglobal.com mudou de formato e o link de cada release virou um
# hash, o que inviabilizou raspar de lá. O TradingEconomics republica os mesmos números em texto
# corrido, com vários meses numa página só.

def _pmi_tradingeconomics(slug, ano, mes_ref, n=6):
    """Série mensal de PMI a partir do News Stream do TradingEconomics."""
    url = f"https://tradingeconomics.com/{slug}"
    txt = _texto_html(_get(url).text)
    achados = {}
    meses_re = "|".join(_EN)
    padrao = r"(\d{2}\.\d)\s+in\s+(" + meses_re + r")(?:\s+of)?\s+(20\d\d)\b"
    for v, mes, a in re.findall(padrao, txt):
        achados[(int(a), _EN.index(mes) + 1)] = float(v)
    # "rose to 55.5 in October 2026 from 54.5 in September": o mês de comparação vem sem ano, mas
    # é sempre o anterior. Capturá-lo dobra o histórico em páginas de News Stream curto.
    padrao2 = (r"(?:\d{2}\.\d)\s+in\s+(" + meses_re + r")(?:\s+of)?\s+(20\d\d)\b[^.]{0,60}?"
               r"from\s+(\d{2}\.\d)\s+in\s+(" + meses_re + r")\b")
    for mes1, a1, v2, mes2 in re.findall(padrao2, txt):
        m1, m2, a2 = _EN.index(mes1) + 1, _EN.index(mes2) + 1, int(a1)
        if m2 > m1:          # virada de ano: "January 2026 from ... December"
            a2 -= 1
        achados.setdefault((a2, m2), float(v2))
    if (ano, mes_ref) not in achados:
        raise RuntimeError(f"TradingEconomics PMI ({slug}): {mes_ref}/{ano} não encontrado; achei {sorted(achados)}")
    chaves = sorted(k for k in achados if k <= (ano, mes_ref))[-n:]
    return [MESES_PT[m - 1] for (_, m) in chaves], [achados[k] for k in chaves]


def pmi_brasil(ano, mes_ref, n=6):
    return _pmi_tradingeconomics("brazil/manufacturing-pmi", ano, mes_ref, n)


def pmi_china_ratingdog(ano, mes_ref, n=3):
    """Industrial e Serviços (RatingDog, antigo Caixin). Retorna (cats, {'Industrial': [...], 'Serviços': [...]})"""
    ind = _pmi_tradingeconomics("china/manufacturing-pmi", ano, mes_ref, n)
    ser = _pmi_tradingeconomics("china/services-pmi", ano, mes_ref, n)
    cats = [c for c in ind[0] if c in ser[0]]
    return cats, {"Industrial": [dict(zip(*ind))[c] for c in cats], "Serviços": [dict(zip(*ser))[c] for c in cats]}


# ---------------------------------------------------------------- Novo CAGED (MTE, oficial) ----
_BASE_CAGED = "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/estatisticas-trabalho/novo-caged"
# O gov.br migrou a página do Novo CAGED pra um caminho novo em algum momento entre abr/2026
# e set/2026 (confirmado funcionando em set/2026); meses mais antigos continuam no caminho
# antigo. Tentamos as duas bases pra não depender de saber a data exata da migração.
_BASE_CAGED_NOVO = "https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/acoes-e-programas/programas-projetos-acoes-obras-e-atividades/estatisticas-trabalho/novo-caged"


def _saldo_caged(ano, mes):
    import pdfplumber  # pip install pdfplumber
    nome = _PT[mes - 1]
    candidatos = []
    for base in (_BASE_CAGED_NOVO, _BASE_CAGED):
        for sep in ("_", "-"):
            for suf in ("", "-1"):
                candidatos.append(f"{base}/{ano}/{nome}/sumario-executivo{sep}{nome}-de-{ano}{suf}.pdf")
    ultimo = None
    for url in candidatos:
        try:
            r = _get(url)
            with pdfplumber.open(io.BytesIO(r.content)) as pdf:
                txt = " ".join((p.extract_text() or "") for p in pdf.pages[:2])
            m = re.search(r"saldo\s+de\s+([+\-−]?\s?[\d.]+)\s+postos", txt, re.I)
            if m:
                return int(re.sub(r"[^\d\-]", "", m.group(1).replace("−", "-")))
            m = re.search(r"Total de movimenta\S+\s+[\d.]+\s+[\d.]+\s+(-?[\d.]+)", txt)  # tabela 'Total ... Saldo'
            if m:
                return int(m.group(1).replace(".", ""))
            ultimo = f"PDF abriu mas não achei o saldo ({url})"
        except Exception as e:
            ultimo = f"{type(e).__name__} em {url}"
    raise RuntimeError(ultimo)


def caged_saldo(ano, mes_ref, n=6):
    """Saldo mensal de empregos formais (mil postos) — sumário executivo do Novo CAGED (dados sem ajuste)."""
    cats, vals, falhas = [], [], []
    a, m = ano, mes_ref
    meses = []
    for _ in range(n):
        meses.append((a, m))
        m -= 1
        if m == 0:
            a, m = a - 1, 12
    for (a, m) in reversed(meses):
        try:
            vals.append(round(_saldo_caged(a, m) / 1000, 1)); cats.append(MESES_PT[m - 1])
        except Exception as e:
            falhas.append(f"{m}/{a}: {e}")
    if not vals:
        raise RuntimeError("CAGED: nenhum mês coletado. " + " | ".join(falhas[:3]))
    if cats[-1] != MESES_PT[mes_ref - 1]:
        # O CAGED sai no fim do mês seguinte, então o mês de referência costuma faltar na
        # primeira quinzena. Seguimos com o que existe em vez de derrubar o gráfico.
        print(f"   [info] CAGED do mês de referência ({mes_ref}/{ano}) ainda não publicado; "
              f"último mês disponível: {cats[-1]}")
    if falhas:
        print("   [aviso] meses do CAGED não coletados:", " | ".join(falhas)[:300])
    return cats, vals


# ---------------------------------------------------------------- China: balança (FRED/OCDE) ----
def china_balanca_oecd(n=3):
    """Saldo = exportações - importações (US$ bi), OCDE MEI via FRED, dessazonalizado. Atraso de ~1 mês."""
    inicio = f"{_dt.date.today().year - 1}-01-01"
    exp = fred("XTEXVA01CNM667S", inicio)
    imp = fred("XTIMVA01CNM667S", inicio)
    s = (exp - imp).dropna().tail(n)
    if s.empty:
        raise RuntimeError("FRED/OCDE sem dados de balança da China")
    print("   [info] último mês disponível no FRED/OCDE:", s.index[-1].strftime("%m/%Y"), "(dessazonalizado)")
    return [MESES_PT[d.month - 1] for d in s.index], [round(float(v) / 1e9, 1) for v in s.values]
