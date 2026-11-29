# Pendências e próximas fases

Documento de apoio para a conversa com a diretoria de Data Science e com a equipe de Macro.
Escrito em novembro de 2026, a partir do estado atual do código.

---

## 1. Onde o projeto está

27 gráficos mapeados nos dois relatórios: 19 na Carta Macro (mensal) e 8 no Boletim (semanal).
Desses, 22 já são coletados e desenhados automaticamente. Os 5 restantes são todos da China.

21 dos 27 vêm de fonte oficial. Os outros 6 dependem de índices que pertencem a empresas
(S&P Global, ISM) ou de cotações de bolsa, que não têm API pública gratuita — e estão
identificados como fonte privada na tabela que cada execução imprime.

---

## 2. A pendência da China

### O problema

A base de dados do instituto de estatística chinês (`data.stats.gov.cn`) responde **403 —
acesso proibido** às nossas requisições. É restrição de rede do lado deles, não erro de
parâmetro nosso: a mesma requisição falha para qualquer cliente automatizado a partir daqui.
Não foi feita nenhuma tentativa de contornar o bloqueio.

Afeta cinco gráficos: inflação ao consumidor, inflação ao produtor, PMI industrial e vendas
no varejo (na carta), e inflação mensal (no boletim). A balança comercial da China não é
afetada porque já vinha pela OCDE.

### Saída 1 — comunicados de imprensa do próprio NBS

O instituto publica os mesmos números em comunicados em inglês
(`stats.gov.cn/english/PressRelease/`). São páginas HTML comuns, servidas normalmente, com o
número na frase de abertura de cada comunicado.

- Continua sendo a fonte oficial: é o mesmo instituto, publicando o mesmo dado.
- Está implementado em `coleta_extra.py`, aguardando validação.
- Limitação: cada comunicado traz um mês, então montar seis meses de série exige varrer o
  índice de comunicados, que é paginado. É mais lento que uma API.

### Saída 2 — DBnomics

Agregador institucional (CEPREMAP, França) que republica séries de institutos oficiais por API
aberta, sem chave.

- **Já está previsto no Épico 1 do nosso documento de estruturação**, como opção para a China e
  para a Zona do Euro. Não é fonte nova.
- Helpers prontos em `coleta.py` (`dbnomics_buscar` e `dbnomics_serie`). Falta mapear os códigos
  das séries, o que se faz rodando a busca.

### Saída 3 — manter manual

Deixar os cinco fora da automação. Custo: cinco gráficos preenchidos à mão por edição,
indefinidamente.

### O que precisa ser decidido

Se a diretoria aceita as saídas 1 e 2 como fonte oficial para efeito de citação no relatório.
É uma decisão de critério, não técnica: o dado é o mesmo do NBS nos dois casos, muda a porta
por onde ele chega.

---

## 3. Próximas fases

### Fase 1 — fechar o que está aberto

- Validar a coleta da China pelas duas saídas acima.
- Rodar uma edição inteira da carta e do boletim, de ponta a ponta, e conferir cada gráfico
  contra o publicado.
- Fechar as diferenças listadas em `comparacao_graficos.md` que não dependem da Macro.

### Fase 2 — estruturar o repositório

- Separar a coleta em módulos por região, como pede o Épico 1 (`coleta_brasil.py`,
  `coleta_eua.py`, `coleta_europa.py`, `coleta_china.py`). Hoje está dividido por tipo de acesso
  (API x scraping), o que funciona mas não é o que o documento prevê.
- Testes que avisem quando uma fonte mudar de formato ou sair do ar — o Épico 2. Cinco fontes
  mudaram durante o desenvolvimento; sem teste, a descoberta acontece na véspera da publicação.
- Versionamento no Git, com README e `requirements.txt` (já prontos).

### Fase 3 — refinamento visual

**Depende de uma reunião com a equipe de Macro.** As diferenças de acabamento listadas em
`comparacao_graficos.md` na seção "a decidir" são escolha de padrão, não erro: só a Macro pode
dizer qual formato vale.

Pauta sugerida para essa reunião:

1. Quantos meses cada tipo de gráfico mostra.
2. Quando usar linha e quando usar barra.
3. Se o valor vai rotulado em cima da barra ou não.
4. Onde fica a legenda e quando ela aparece.
5. Cor fixa por indicador (as bolsas europeias, por exemplo, têm cor própria no publicado).
6. Casas decimais por tipo de indicador.

**Proposta de divisão de escopo:** a área de Data Science entrega o gráfico pronto — dado
correto, atualizado e no padrão visual acordado. A diagramação da carta, os textos, a capa e a
escolha editorial de quais indicadores entram seguem com quem já faz hoje.

### Fase 4 — relatório da própria área

Ver `proposta_relatorio_data_science.md`.
