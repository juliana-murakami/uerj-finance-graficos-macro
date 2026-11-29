# Gráficos da Carta Macro e do Boletim Semanal

Geração automática dos gráficos publicados na **Carta Macro** (mensal) e no **Boletim Macro**
(semanal) da UERJ Finance.

Atende aos Épicos 1, 3 e 4 do documento *Estruturação: Área de Data Science*, e ao primeiro item
da lista *Projetos de Data Science 2026* ("Códigos de todas as regiões rodando").

## Regra principal

**Nenhum número é digitado à mão.** Todo valor vem de uma API ou de uma página pública da fonte,
lido na hora em que o notebook roda. Se uma fonte sai do ar, a função levanta erro, o gráfico
**não é gerado**, e o item aparece como `[pendente]` na tabela de status no fim do notebook.
Nunca entra dado de exemplo, estimado ou de execução anterior no lugar.

## Como rodar

```bash
pip install -r requirements.txt
```

Abra `carta_macro.ipynb` (mensal) ou `boletim_semanal.ipynb` (semanal), ajuste `ANO` e `MES`
na primeira célula de configuração e rode tudo ("Restart & Run All").

Os PNGs saem em `saida/carta/` e `saida/boletim/`, nomeados pelo código do gráfico
(`BR-01_selic.png`, `BL-02_selic_focus.png`, ...). A última célula imprime a tabela de fontes:
cada gráfico, de onde veio, se a fonte é oficial e se a coleta funcionou.

## Arquivos

| Arquivo | O que é |
|---|---|
| `carta_macro.ipynb` | Carta mensal — 19 gráficos (BR-01 a BR-06, US-01 a US-03, EU-01 a EU-05, CN-01 a CN-05) |
| `boletim_semanal.ipynb` | Boletim semanal — 8 gráficos (BL-01 a BL-08) |
| `coleta.py` | Coleta das fontes com API oficial (BCB/SGS, BCB Olinda/Focus, FRED, Eurostat, EIA) |
| `coleta_extra.py` | Coleta das fontes que exigem scraping (CAGED em PDF, NBS China, PMIs) |
| `tema_uerj.py` | Paleta, fontes e funções de gráfico padronizadas da liga |
| `fonts/` | Rubik (fonte da identidade visual) |
| `_backups_edicoes/` | Versões anteriores dos arquivos, guardadas a cada alteração. Não é necessário pra rodar |

## Fontes por indicador

### Oficiais
| Fonte | Gráficos |
|---|---|
| Banco Central — SGS | Selic (BR-01, BL-03), IPCA (BR-02), desemprego (BR-03, BL-04), balança comercial (BR-06, série 22707) |
| Banco Central — Olinda / Focus | Expectativas (BL-01), Selic Focus x atual (BL-02) |
| Ministério do Trabalho — Novo CAGED | Emprego formal (BR-04), via PDF do sumário executivo |
| FRED (BLS / Census) | Inflação EUA (US-01, US-03), casas novas (BL-05) |
| EIA | Estoque de petróleo (BL-06) |
| Eurostat | HICP (EU-01), balança comercial (EU-02) |
| OCDE via FRED | Balança comercial da China (CN-05) — dessazonalizada, ~1 mês de atraso |
| NBS China | IPC, IPP, PMI e varejo (CN-01 a CN-04) e IPC mensal (BL-08) |

### Não oficiais (declaradas como tal na tabela de status)
| Fonte | Gráficos | Por quê |
|---|---|---|
| S&P Global via TradingEconomics | PMI Brasil (BR-05), PMI RatingDog China (BL-07) | Índice privado, sem API pública gratuita |
| ISM via TradingEconomics | ISM industrial (US-02) | Índice privado; o site do ISM bloqueia acesso automatizado |
| Yahoo Finance (yfinance) | FTSE, STOXX, DAX (EU-03 a EU-05) | Cotações de bolsa |

## Pendência conhecida: China

A base de dados do NBS (`data.stats.gov.cn`) responde **403** ao nosso acesso — é bloqueio de
rede do lado deles, não erro de parâmetro. Nenhuma tentativa de contornar o bloqueio foi feita.

Em teste, dois caminhos que usam portas públicas da mesma informação:

1. **Press releases em inglês do NBS** (`stats.gov.cn/english/PressRelease/`) — páginas HTML
   estáticas, fora do bloqueio. Implementado em `coleta_extra.py`.
2. **DBnomics** — agregador institucional que republica séries oficiais via API aberta, já
   previsto no Épico 1 do documento da área. Helpers em `coleta.py`
   (`dbnomics_buscar` e `dbnomics_serie`); use `dbnomics_buscar` para descobrir o código da série
   antes de fixá-lo no código.

## Observações sobre defasagem das fontes

Alguns indicadores saem depois do fechamento do mês de referência. O código segue com os meses
já publicados e avisa com `[info]` qual é o último disponível, em vez de derrubar o gráfico:

- **CAGED**: divulgado no fim do mês seguinte (o de outubro/2026 saiu em 30/11/2026).
- **Balança comercial da China (OCDE via FRED)**: cerca de 1 mês de atraso.
