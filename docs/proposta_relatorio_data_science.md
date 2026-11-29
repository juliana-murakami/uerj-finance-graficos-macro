# Proposta: relatório da área de Data Science

O documento *Estruturação: Área de Data Science* pede, no Épico 3, "scripts de análise
(correlações, médias móveis, projeções simples e decomposição sazonal)" e, no Épico 4, um
relatório automatizado. A lista *Projetos de Data Science 2026* também traz "criação de análises
da área".

Hoje existe a coleta funcionando para quatro regiões. Essa é a base do relatório: é o mesmo
encanamento de dados, com outro uso. A diferença é que aqui o conteúdo é nosso — não estamos
reproduzindo o gráfico de outra área, estamos produzindo análise própria.

---

## 1. O que precisa mudar na coleta

A coleta atual foi feita para alimentar os relatórios do Macro, e por isso é curta: puxa só os
meses que aparecem em cada gráfico, geralmente de 3 a 12.

Para qualquer projeção isso não serve. O mínimo útil:

- **Séries longas.** Dez anos ou mais, onde a fonte permitir. A API do Banco Central e o FRED
  entregam isso sem custo adicional — é só mudar a data inicial.
- **Mais variáveis que as publicadas.** Para projetar inflação não basta o IPCA: entram câmbio,
  preços administrados, expectativas do Focus para horizontes diferentes, hiato do produto.
- **Armazenamento.** Hoje cada execução refaz todas as chamadas. Com séries longas isso fica
  lento e frágil. Vale guardar o que já foi baixado (um arquivo por série, ou um banco local) e
  só buscar o que falta — é o "repositório padronizado" do Épico 2.

### Sobre scraping

Algumas fontes relevantes não têm API aberta. Nesses casos o caminho é raspar a página — foi o
que já foi feito para o CAGED (PDF do Ministério do Trabalho) e para os PMIs.

Duas lições do que já aconteceu, que valem para qualquer scraping novo:

1. **Quebra sozinho.** Cinco fontes mudaram de formato ou de endereço durante o desenvolvimento
   deste projeto. Scraping exige manutenção, e isso precisa estar no planejamento, não ser
   surpresa.
2. **Preferir a porta mais estável.** Entre raspar o site do próprio instituto e usar um
   agregador que já republica aquele dado de forma estruturada (FRED, DBnomics), o agregador
   costuma durar mais — desde que a fonte original seja citada.

---

## 2. Benchmark antes de escolher o modelo

Já temos baixadas as cartas de três casas: **ARX** (14 relatórios de gestão e cartas macro),
**Galápagos** (5 cartas macro) e **GAMA** (3 cartas de conjuntura).

Antes de decidir o que modelar, vale ler esse material procurando responder:

- O que elas efetivamente projetam, e o que só descrevem.
- Com que horizonte (próximo trimestre, fim do ano, dois anos).
- Como comunicam incerteza: intervalo, cenários alternativos, ou nada.
- Quanto do relatório é número e quanto é texto.
- Se mostram o erro das projeções anteriores — poucas casas fazem, e é o que separa relatório
  sério de chute bem diagramado.

Esse levantamento é rápido e evita o erro de escolher uma técnica antes de saber o que o
relatório precisa dizer.

---

## 3. Por onde começar nos modelos

O próprio Épico 3 dá a ordem certa, do mais simples para o mais complexo:

1. **Médias móveis e decomposição sazonal.** Separar tendência, sazonalidade e ruído de uma
   série. Resolve metade das perguntas que um relatório macro faz ("a inflação está
   desacelerando ou é efeito de agosto?") e é fácil de explicar para quem lê.
2. **Correlações e defasagens.** Qual indicador antecede qual, e em quantos meses. Material
   direto para o texto do relatório.
3. **Projeções simples.** Modelo univariado (ARIMA ou suavização exponencial) para as séries
   principais, sempre acompanhado do erro histórico do próprio modelo.
4. **Econometria.** Modelos multivariados, VAR, regressões com variáveis explicativas. Isso é
   fase seguinte, não primeiro relatório.

O critério para publicar uma projeção deveria ser poder responder "qual o erro médio desse
modelo nos últimos doze meses?". Enquanto não houver essa resposta, a projeção fica como estudo
interno.

---

## 4. Formato

Decisões em aberto, para discutir na área:

- **Periodicidade.** Mensal acompanha a carta; trimestral dá tempo de produzir análise de
  verdade. Começar trimestral e acelerar depois parece mais realista.
- **Saída.** PDF (como o Macro faz), notebook executável (quem abre consegue reproduzir) ou
  painel. Um PDF gerado a partir de notebook atende os dois primeiros casos.
- **Visual.** Diferente dos gráficos da carta, aqui o padrão visual é nosso. Dá para definir
  desde o começo, aproveitando a biblioteca `tema_uerj.py` que já existe, e usando as
  referências visuais que já foram levantadas.

---

## 5. Primeiro passo concreto

Escolher **um** indicador — IPCA é o candidato natural — e fazer o ciclo inteiro para ele:
série longa, decomposição sazonal, uma projeção simples e a medição do erro dessa projeção.
Isso vira uma página de relatório e serve de molde para os demais. É também a forma mais rápida
de descobrir o que falta na coleta.
