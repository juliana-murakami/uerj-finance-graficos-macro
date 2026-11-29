# Comparação: gráficos gerados x gráficos publicados

Base da comparação: Carta Macro de **outubro/2026** e Boletim Semanal de **01–07/11/2026**
(as edições mais recentes, já no layout atual). Edições anteriores seguiam outro design e foram
descartadas de propósito.

Cada linha abaixo é uma diferença real encontrada ao abrir os dois lado a lado. As marcadas como
**corrigido** já estão no código; as marcadas como **a decidir** dependem de alinhamento com a
equipe de Macro, porque são escolha de padrão e não erro.

---

## Corrigido

| Gráfico | Diferença encontrada | Correção |
|---|---|---|
| BL-02 Selic Focus x atual | Eixo Y de 13,45 a 13,80. A escala apertada exagerava a variação e fazia as duas linhas se encavalarem. O publicado usa 13,0 a 14,0 | Eixo passou a usar limites arredondados cobrindo ~2x a variação dos dados (`limites_y` em `tema_uerj.py`), que é a proporção do publicado |
| BL-02 Selic Focus x atual | 13 semanas no eixo X; o publicado mostra 4 | Reduzido para 4 semanas |
| BL-02 Selic Focus x atual | Cores trocadas: Focus em azul, Selic atual em amarelo | Invertido — Focus em amarelo, Selic atual em azul, como no publicado |
| BL-02 Selic Focus x atual | Datas de domingo (01/11); o Focus tem data-base de **sexta** | Semana passou a fechar na sexta, e o rótulo virou "30 de out." |
| BR-01 Selic meta | Ia até dezembro. A série do SGS registra a meta vigente até a próxima reunião do Copom, então aparecia mês futuro | Corta no mês de referência da edição |
| BR-01 Selic meta | Rótulos nos pontos extremos; o publicado não rotula | Rótulos desligados |
| BR-02 IPCA | Última barra destacada em amarelo; no publicado todas são azuis | Destaque removido |
| BL-01 Boletim Focus | Incluía a Selic junto de IPCA, PIB e Dólar. Com a Selic em ~13,75 na mesma escala, as outras três barras ficavam achatadas. O publicado não traz a Selic nesse gráfico | Selic removida (ela tem os gráficos BL-02 e BL-03) |
| Todos | Rótulos do eixo X girados a 45° sempre que havia mais de 8 categorias. O publicado mantém Jan/Fev/Mar na horizontal mesmo com 10 meses | Passou a girar só quando os rótulos realmente não cabem |

---

## A decidir com a equipe de Macro

| Gráfico | Como está hoje | Como aparece no publicado | Pergunta |
|---|---|---|---|
| BR-03 Desemprego | Uma série de 3 barras, com rótulo de valor em cima | Três séries (Agosto, Setembro, Outubro), com legenda no topo e cores alternadas | Qual formato vale como padrão? O publicado trata cada mês como série própria |
| BR-05 PMI industrial | Uma série de 6 barras | Três séries por mês, mesma estrutura do desemprego | Mesma pergunta |
| EU-02 Balança Zona do Euro | Duas barras (Exportações e Importações) | As mesmas duas barras, mais uma linha de texto abaixo: "Saldo comercial: −€10,3 bilhões" | Incluir o saldo calculado como legenda? |
| BR-01 Selic meta | Linha de janeiro ao mês da edição | Mesmo recorte | Confirmar se é sempre o ano corrente ou se em janeiro deve puxar os meses do ano anterior |
| Bolsas (EU-03/04/05) | Três gráficos separados, cada um com sua cor do ciclo | Três gráficos separados: FTSE em azul, STOXX em amarelo, DAX em preto | Fixar a cor por índice? |
| Todos | Número de casas decimais definido gráfico a gráfico | Varia também no publicado | Padronizar por tipo de indicador (índice, %, US$ bi) |

---

## Observação sobre periodicidade

Dois gráficos dependem de dado que sai depois do fechamento do mês de referência:

- **BR-04 (CAGED)** — divulgado no fim do mês seguinte. O de outubro/2026 saiu em 30/11/2026.
- **CN-05 (balança da China, via OCDE)** — cerca de um mês de defasagem.

Nos dois casos o código segue com os meses já publicados e imprime um aviso dizendo qual é o
último disponível, em vez de falhar. Vale confirmar com a Macro se é esse o comportamento
desejado ou se o gráfico deve ficar de fora da edição até o dado sair.
