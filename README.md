# Vida Plena Saúde — Data Warehouse de uma operadora de plano de saúde

[![ci](https://github.com/Heberson-Vinhote/dw-plano-saude/actions/workflows/ci.yml/badge.svg)](https://github.com/Heberson-Vinhote/dw-plano-saude/actions/workflows/ci.yml)

> **Todos os dados deste projeto são fictícios.** A operadora, as pessoas, as empresas, os prestadores e os códigos
> de procedimento foram gerados por um script Python com semente fixa. Padrões públicos do setor (ANS, TISS, TUSS,
> RN 63) serviram só de inspiração para que o modelo pareça real.

Data warehouse ponta a ponta, do dado bruto à resposta de negócio: **gerador de dados em Python → dbt + DuckDB
(staging, intermediate, marts em estrela, auditoria) → 12 perguntas de negócio respondidas em SQL**, com contratos de
dados, 318 testes no dbt, 28 testes no gerador, 76 testes nos scripts de apoio e reconciliação automática contra um
manifesto de erros injetados. Tudo roda com **um comando** (`make all`), sem internet.

**Sumário:** [Problema](#problema-de-negócio) · [Resultados em destaque](#resultados-em-destaque) ·
[As 12 perguntas](#as-12-perguntas-respondidas) · [Arquitetura](#arquitetura) ·
[Modelo dimensional](#modelo-dimensional) · [Como rodar](#como-rodar) · [Decisões](#decisões-técnicas-e-trade-offs) ·
[Qualidade de dados](#qualidade-de-dados) · [Números da execução](#números-da-execução) ·
[Como foi construído](#como-o-projeto-foi-construído) · [Próximos passos](#próximos-passos)

## Problema de negócio

A **Vida Plena Saúde** é uma operadora de plano de saúde de médio porte do Norte do país (cerca de 4 mil vidas,
70% no Amazonas). A diretoria quer saber, com números confiáveis, **se a operação dá lucro e onde está o custo**:
sinistralidade (despesa assistencial ÷ receita de mensalidades) por plano, faixa etária e tipo de contratação, custo
por vida, quem mais glosa e quem mais custa, quanto se perde com inadimplência e com pagamentos indevidos. Os dados
vêm de três sistemas que não conversam bem (cadastro, contas médicas e financeiro) e chegam com duplicidades, datas
impossíveis, dependentes sem titular e valores inconsistentes. O projeto entrega um DW em estrela, auditável, que
separa o dado confiável do que foi rejeitado ou corrigido, e responde a 12 perguntas para 2024 e 2025.

## Resultados em destaque

| Indicador (2024–2025) | Valor |
|---|---:|
| Sinistralidade da operadora | **76,5%** (78,4% em 2024; 74,8% em 2025) |
| Custo assistencial per capita | **R$ 387,42** por vida-mês |
| Taxa de glosa | **7,1%** do valor apresentado |
| Inadimplência | **5,0%** do valor emitido |
| Carteira ativa | **3.808 a 4.068** vidas por mês (4.068 em dez/2025) |
| Internação + honorários | **36,4%** da despesa |
| Testes | **318 no dbt** (309 de dados + 9 unit tests), **28 no gerador** e **76 nos scripts**, todos verdes |

- **A sinistralidade sobe com a idade.** Em 2025 vai de 69,4% (0 a 18 anos) e 67,1% (19 a 23, a menor) a 79,5%
  (59 ou mais). O custo per capita de 59+ é 6,9 vezes o de 0–18, e a mensalidade média, 6,1 vezes
  maior (efeito da mistura de planos; dentro de cada plano o preço respeita o teto de 6× da RN 63) ([Q02](docs/resultados.md#q02)).
- **O VPE01, plano empresarial com a maior carteira, tem a maior sinistralidade de 2025: 87,9%**
  ([Q01](docs/resultados.md#q01)).
- **5% dos beneficiários concentram 34,3% da despesa de 2025**, e 38 guias foram pagas sem cobertura ou fora da
  vigência, somando R$ 90.172,25 a recuperar ([Q09](docs/resultados.md#q09), [Q12](docs/resultados.md#q12)).

## As 12 perguntas respondidas

Cada consulta está em `dbt_vida_plena/analyses/` (usa `ref()`), é compilada pelo dbt e executada por
`scripts/responder_perguntas.py`, que grava **[docs/resultados.md](docs/resultados.md)** com a tabela completa e o SQL
de cada pergunta. As leituras abaixo citam só o que essas tabelas mostram.

**Definições.** Receita = mensalidades emitidas na competência. Despesa = valor aprovado (apresentado − glosado) dos
itens válidos, pela competência do atendimento (pago ou a pagar). Sinistralidade = despesa ÷ receita no mesmo recorte.
Saída do mês = beneficiário ativo no mês anterior que não está mais na carteira; assim, ativos(m) = ativos(m−1) +
entradas − saídas. Vidas-mês = linhas da `fct_carteira_mensal`; per capita = despesa ÷ vidas-mês. As perguntas e o
agregado usam a despesa total da `fct_utilizacao`; a coluna `valor_despesa_assistencial` da `fct_carteira_mensal` exclui
os atendimentos fora da vigência (R$ 10.477,35, 0,03% da despesa), porque nesses meses a pessoa não está na carteira.

| # | Pergunta | Resposta em uma frase |
|---|---|---|
| [Q01](docs/resultados.md#q01) | Sinistralidade mensal da operadora e por plano | 78,4% em 2024 e 74,8% em 2025 (meses de 2025 entre 62,2% e 85,0%); em 2025 o VPE01 tem a maior (87,9%) e o VPE03 a menor (55,0%). |
| [Q02](docs/resultados.md#q02) | Sinistralidade por faixa etária (RN 63, 2025) | Sobe de 67,1–69,4% até 23 anos para 79,5% em 59+, com oscilações entre faixas vizinhas (72,8% a 78,4% de 39 a 58); o custo per capita cresce 6,9× (R$ 164,56 → R$ 1.143,27) e a receita per capita, 6,1×; internação e honorários somam 29,5% da despesa em 0–18 e 41,6% em 59+. |
| [Q03](docs/resultados.md#q03) | Custo per capita por plano e tipo de contratação | R$ 387,42 por vida-mês; o coletivo por adesão é o mais caro (R$ 517,53) e o empresarial o mais barato (R$ 337,42); o VPI01, único ambulatorial (sem internação), custa R$ 309,85, contra R$ 524,48 e R$ 647,82 dos individuais hospitalares. |
| [Q04](docs/resultados.md#q04) | Evolução da carteira (entradas, saídas, churn) | A carteira cresceu 5,7% em 2025 (3.850 → 4.068 vidas), com churn mensal entre 0,75% e 1,30% e saldo positivo em todos os meses. |
| [Q05](docs/resultados.md#q05) | Prestadores com maior taxa de glosa | Clínicas ocupam 8 das 10 posições (até 24,3% do apresentado); o maior valor glosado da lista é de um hospital (R$ 103,6 mil, 15,8%). |
| [Q06](docs/resultados.md#q06) | Procedimentos e grupos de maior custo | Exames são o maior grupo (35,5%); internação e cirurgia somam 36,0%; o procedimento de maior despesa total é a consulta de pronto-socorro adulto (2,5% da despesa); os grupos somam 99,9% e o resto, 0,11% (R$ 39,6 mil), são itens com código TUSS inexistente (erro injetado de propósito). |
| [Q07](docs/resultados.md#q07) | Utilização do plano | Cerca de 4,0 consultas por beneficiário-ano e 3,6–3,7 exames por consulta; 97% usam o plano no ano, nível alto para o mercado que vem da calibração dos dados fictícios. |
| [Q08](docs/resultados.md#q08) | Inadimplência por trimestre e contratação | Entre 4,60% e 5,34% do emitido por trimestre; o empresarial é o mais estável (4,82%–5,39%); individual e adesão variam mais, e são carteiras menores (19% e 12% das vidas), em que poucas mensalidades mudam o percentual. |
| [Q09](docs/resultados.md#q09) | Concentração do custo (Pareto) | Top 1% = 10,2% da despesa de 2025, top 5% = 34,3%, top 20% = 68,1%; os ativos de 2025 somam 99,99% (o resto, R$ 1.770,32, são atendimentos de quem não esteve ativo no ano). |
| [Q10](docs/resultados.md#q10) | Ticket médio por guia e taxa de internação | Uma internação custa R$ 10,9 mil (eletiva) a R$ 11,4 mil (urgência), mais de 70 consultas eletivas; são 122 internações por 1.000 vidas-ano, e internação + honorários respondem por 36,4% da despesa. |
| [Q11](docs/resultados.md#q11) | Prazo de pagamento por tipo de prestador | Hospitais recebem em 45,2 dias em média (2,7% em até 30 dias); médicos, em 20,1 dias. |
| [Q12](docs/resultados.md#q12) | Qualidade dos dados de origem | Nenhum motivo de rejeição passa de 0,26% da sua fonte; 38 guias foram pagas indevidamente (R$ 90.172,25). |

## Arquitetura

```mermaid
flowchart LR
    subgraph G["Gerador Python (seed 42)"]
        PY["gerador/gerar_dados.py<br/>Faker + pandas"]
    end
    subgraph R["data/raw (CSV)"]
        CSV["11 arquivos de origem<br/>+ 2 manifestos de controle"]
    end
    subgraph DBT["dbt-duckdb: warehouse/vida_plena.duckdb"]
        SEED["seeds<br/>faixas RN 63, UFs, glosas, feriados,<br/>restrições de procedimento"]
        SRC["sources (raw)<br/>read_csv all_varchar"]
        STG["staging (stg_)<br/>views: tipos, padronização, dedupe"]
        INT["intermediate (int_)<br/>views: vigências, SCD 2, validações, flags"]
        MARTS["marts (dim_, fct_, agg_)<br/>tabelas com contrato"]
        AUD["audit (audit_)<br/>rejeitados e ajustes"]
        TST["testes: genéricos, customizados,<br/>singulares, unit tests, reconciliação"]
    end
    subgraph OUT["Consumo"]
        AN["analyses/q01..q12.sql"]
        RES["scripts/responder_perguntas.py<br/>docs/resultados.md"]
        DOCS["dbt docs"]
    end
    PY --> CSV --> SRC --> STG --> INT --> MARTS
    SEED --> INT
    INT --> AUD
    MARTS --> TST
    AUD --> TST
    CSV -.->|manifestos| TST
    MARTS --> AN --> RES
    MARTS --> DOCS
```

| Camada | Materialização | O que faz |
|---|---|---|
| `raw` (sources + 5 seeds) | leitura de CSV / tabela | Lê os 13 CSVs como texto (`all_varchar`); nenhuma conversão aqui. |
| `staging` (13 modelos) | view | Um `stg_` por fonte: `try_cast`, padronização de texto (E17), deduplicação (E01–E03), CPF mascarado. |
| `intermediate` (7 modelos) | view | Regras de negócio: vigência e R03, SCD 2 por vigência, validação com motivo de rejeição, flags, carteira mês a mês. |
| `marts` (11 modelos) | tabela com **contrato** | Estrela: 7 dimensões, 3 fatos e 1 agregado, com `contract: enforced`. |
| `audit` (2 modelos) | tabela | Tudo que foi rejeitado (fonte e motivo) e tudo que foi ajustado. |

As views de staging e intermediate leem os CSVs de `data/raw` pelo caminho absoluto da execução: se a pasta mudar de
lugar, rode `make all` de novo. Para consumo (BI, consultas), use os marts, que são tabelas.

## Modelo dimensional

```mermaid
erDiagram
    DIM_TEMPO ||--o{ FCT_UTILIZACAO : "data_atendimento_sk"
    DIM_TEMPO ||--o{ FCT_MENSALIDADES : "competencia_sk"
    DIM_TEMPO ||--o{ FCT_CARTEIRA_MENSAL : "competencia_sk"
    DIM_BENEFICIARIO ||--o{ FCT_UTILIZACAO : "beneficiario_sk"
    DIM_BENEFICIARIO ||--o{ FCT_MENSALIDADES : "beneficiario_sk"
    DIM_BENEFICIARIO ||--o{ FCT_CARTEIRA_MENSAL : "beneficiario_sk"
    DIM_PLANO ||--o{ FCT_UTILIZACAO : "plano_sk"
    DIM_PLANO ||--o{ FCT_MENSALIDADES : "plano_sk"
    DIM_PLANO ||--o{ FCT_CARTEIRA_MENSAL : "plano_sk"
    DIM_CONTRATO ||--o{ FCT_UTILIZACAO : "contrato_sk"
    DIM_CONTRATO ||--o{ FCT_MENSALIDADES : "contrato_sk"
    DIM_CONTRATO ||--o{ FCT_CARTEIRA_MENSAL : "contrato_sk"
    DIM_FAIXA_ETARIA ||--o{ FCT_UTILIZACAO : "faixa_etaria_sk"
    DIM_FAIXA_ETARIA ||--o{ FCT_MENSALIDADES : "faixa_etaria_sk"
    DIM_FAIXA_ETARIA ||--o{ FCT_CARTEIRA_MENSAL : "faixa_etaria_sk"
    DIM_PRESTADOR ||--o{ FCT_UTILIZACAO : "prestador_sk"
    DIM_PROCEDIMENTO ||--o{ FCT_UTILIZACAO : "procedimento_sk"

    FCT_UTILIZACAO {
        string utilizacao_sk PK
        string numero_guia "degenerada"
        decimal valor_apresentado
        decimal valor_glosado
        decimal valor_aprovado
        boolean fl_pagamento_indevido
    }
    FCT_MENSALIDADES {
        string mensalidade_sk PK
        decimal valor_emitido
        decimal valor_em_aberto
        boolean fl_inadimplente
    }
    FCT_CARTEIRA_MENSAL {
        string id_beneficiario PK
        int competencia_sk PK
        int qtd_vidas "semiaditiva"
        decimal valor_despesa_assistencial
    }
    DIM_BENEFICIARIO {
        string beneficiario_sk PK
        string cpf_mascarado
        string cod_plano "SCD 2"
        date valido_de
        date valido_ate
    }
```

As dimensões de apoio (`dim_plano`, `dim_contrato`, `dim_prestador`, `dim_procedimento`, `dim_faixa_etaria`,
`dim_tempo`) têm a chave substituta e os atributos descritivos; todas as colunas estão documentadas no `dbt docs`.
O agregado `agg_sinistralidade_mensal` (competência × plano × faixa × contratação) é derivado dos fatos e serve de
camada de consumo para BI.

| Fato | Tipo | Grão | Medidas |
|---|---|---|---|
| `fct_utilizacao` | transacional | 1 item de guia válido (`numero_guia + seq_item`) | aditivas: quantidade, apresentado, glosado, aprovado, pago; não aditivas: valor unitário, dias até pagamento |
| `fct_mensalidades` | transacional | 1 mensalidade válida por beneficiário e competência | aditivas: emitido, pago, em aberto; não aditiva: dias de atraso |
| `fct_carteira_mensal` | snapshot periódico | 1 beneficiário ativo (R02) por competência | `qtd_vidas` **semiaditiva** (soma entre beneficiários, não entre meses); receita e despesa do mês |
| `agg_sinistralidade_mensal` | agregado | competência × plano × faixa × contratação | vidas, receita, despesa; razões recalculadas ao agregar |

| Dimensão | SCD |
|---|---|
| `dim_beneficiario` | **Tipo 2** em `cod_plano` (`valido_de`/`valido_ate`/`fl_versao_atual`); `id_contrato` vai na versão, mas a origem não traz troca de contrato; tipo 1 no restante |
| `dim_plano` · `dim_contrato` · `dim_prestador` · `dim_procedimento` | Tipo 1 (as três últimas com membro desconhecido `-1`) |
| `dim_faixa_etaria` (seed) · `dim_tempo` (2023–2026, feriados nacionais) | Tipo 0 |

## Como rodar

**Pré-requisitos**: Python 3.13 e GNU Make. Nenhum pacote externo do dbt (`dbt deps` não é usado) e nenhum acesso à
internet durante a execução. Em Ubuntu 23.04+ e Debian 12+ o `pip` do sistema é bloqueado (PEP 668), então use um
ambiente virtual:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt  # ou: make instalar (cria .venv e instala nele)
make all                             # do zero: limpar → gerar → dbt build → análises → docs
make verificar                       # ruff + auditoria da CI + pytest + reprodutibilidade dos CSVs e das análises
```

O `requirements.txt` tem só o necessário para `make all` (é o que a imagem Docker instala); o `requirements-dev.txt`
inclui o `requirements.txt` e acrescenta pytest, ruff, actionlint e zizmor, usados por `make verificar`.

O Makefile usa as ferramentas de `.venv` quando ela existe. Outros alvos (`make help` lista todos):
`make instalar-execucao` (cria `.venv` só com o `requirements.txt`), `make gerar`, `make dbt-build`, `make analises`
(reescreve `docs/resultados.md`), `make docs`, `make testar-scripts` (só os testes dos scripts, sem precisar do DW),
`make auditar-ci` (só a auditoria dos workflows) e `make limpar`.

**Integração contínua**: a cada push na `main` e a cada pull request, o GitHub Actions roda, numa máquina limpa,
`make instalar-execucao` e `make all` só com as dependências de execução (as mesmas da imagem Docker), depois
`make instalar`, que acrescenta as de desenvolvimento, e `make verificar`, e falha se algum arquivo versionado mudar
(por exemplo, `docs/resultados.md` desatualizado) ou se aparecer arquivo novo fora do `.gitignore`. Os logs ficam na aba
[Actions](https://github.com/Heberson-Vinhote/dw-plano-saude/actions/workflows/ci.yml). As actions do workflow rodam em
Node 24 e estão fixadas pelo SHA completo do commit, com a versão em comentário (`@<sha> # vX.Y.Z`); `make verificar`
audita os workflows com actionlint e zizmor (`make auditar-ci`, sem rede), então uma tag móvel ou um erro de sintaxe
falha na CI.

**Com Docker** (`python:3.13-slim` rodando `make all`). Os volumes guardam o banco e os resultados na sua máquina:

```bash
docker build -t vida-plena .
docker run --rm -v "$PWD/warehouse:/app/warehouse" -v "$PWD/docs:/app/docs" vida-plena
```

**Onde fica o banco**: `warehouse/vida_plena.duckdb` (ou `make all DW_PATH=/outro/caminho.duckdb`). Para explorar, use
Python, que já vem com o `duckdb` do `requirements.txt`, ou o CLI do DuckDB, que é instalado à parte:

```bash
python -c "import duckdb; print(duckdb.connect('warehouse/vida_plena.duckdb', read_only=True).sql('show all tables'))"
duckdb warehouse/vida_plena.duckdb -c "select competencia, sum(despesa_assistencial)/sum(receita_emitida) as sinistralidade
                                       from marts.agg_sinistralidade_mensal group by 1 order by 1"
```

A documentação do dbt (linhagem, descrições, testes) fica em `dbt_vida_plena/target/index.html` depois de `make docs`.

## Decisões técnicas e trade-offs

| Decisão | Por quê | O que se perde |
|---|---|---|
| **DuckDB local** em vez de BigQuery/Snowflake | Roda em qualquer máquina, sem nuvem nem custo; o dbt isola o adaptador. | Sem concorrência nem volume de produção; migrar exige trocar `read_csv` por tabelas externas e revisar funções de data. |
| **SCD 2 por vigência**, não `dbt snapshot` | A origem já traz o histórico de planos e o período é retroativo: um snapshot só captaria mudanças a partir da 1ª execução. | Não detecta mudanças que a origem não registra (ex.: troca de contrato). |
| **Faixa etária no fato** | A idade muda sem que o cadastro mude; calcular a faixa na data de cada evento (R06) evita versões SCD 2 por aniversário. | A faixa é recalculada em cada fato (macro única, testada nas fronteiras). |
| **Membro `-1`** para prestador/procedimento inexistente; **rejeição** para beneficiário inexistente | Código desconhecido ainda é custo real; sem beneficiário não há a quem atribuir custo nem receita. | O `-1` precisa ser filtrado em rankings (Q05). |
| **Regime de competência** | Despesa entra pelo mês do atendimento, pago ou não (critério de gestão e da ANS). | Meses recentes ficam com despesa "a pagar" e, na vida real, sem IBNR (fora do escopo). |
| **Dados fictícios com casos de borda e manifesto** | O gerador grava quantos erros injetou e quantas vidas deviam estar ativas; os testes comparam o pipeline com essa verdade. | Os dados seguem as distribuições escolhidas no gerador (ex.: ~97% da carteira usa o plano no ano). |
| **Plausibilidade clínica no gerador** | Procedimento sorteado só para quem pode recebê-lo (sexo e idade, regra no seed `seed_restricoes_procedimento`); frequência e gravidade crescem com a idade, em curva em J. | Regras simplificadas (sem CID, sem diretrizes de utilização). |
| **Contratos de dados** e **testes genéricos próprios** | Nome e tipo de cada coluna garantidos; sem `dbt_utils`, por rodar sem pacotes externos. | Mais YAML e código próprio para manter. |
| **CPF só no staging** | O mart expõe apenas `cpf_mascarado`; um teste falha se aparecer CPF em claro. | Cruzamentos por CPF ficam no staging. |

## Qualidade de dados

O gerador injeta 20 tipos de problema (E01–E20) em quantidade conhecida. Cada um tem um tratamento — **REJEITAR**
(vai para `audit_registros_rejeitados`), **AJUSTAR** (regra explícita, registrado em `audit_ajustes`), **SINALIZAR**
(fica no fato com flag) ou **PADRONIZAR** (limpeza no staging) — e um teste que prova que o pipeline chegou à
quantidade injetada.

| # | Caso (qtd. injetada) | Tratamento | Teste que cobre |
|---|---|---|---|
| E01 | Beneficiário duplicado com `data_atualizacao` diferente (51) | AJUSTAR: fica a mais recente | unit test de dedupe; reconciliação |
| E02 / E03 | Item de guia (796) / guia (210) duplicados exatos | AJUSTAR: mantém 1 | `unique` em `fct_utilizacao`; reconciliação |
| E04 | Dependente com titular cancelado e cancelamento nulo (20) | AJUSTAR por R03 | unit test de vigência; `assert_dependente_nao_sobrevive_ao_titular` |
| E05 | Dependente órfão (5) e, em cascata, 85 guias, 120 mensalidades e 5 movimentações | REJEITAR | reconciliação |
| E06 | Mensalidade depois do fim da cobertura (240) | REJEITAR | reconciliação |
| E07 / E08 | Atendimento fora da vigência com glosa total (692 guias) / pago (30) | SINALIZAR (+ pagamento indevido) | sinalizações; pagamentos indevidos; unit test de pagamento indevido |
| E09 | Internação em plano ambulatorial: 32 glosadas, 8 pagas | SINALIZAR (R14) | sinalizações; pagamentos indevidos; unit test de pagamento indevido |
| E10 / E11 | Glosa > apresentado (315 itens) / apresentado ≤ 0 (157) | REJEITAR | reconciliação; `assert_r10_...`; `valor_entre`; unit test de rejeição |
| E12 | Data fora do período (104) ou impossível, como `2025-02-30` (35) | REJEITAR | reconciliação |
| E13 / E14 | Apresentação antes do atendimento (69) / beneficiário inexistente (69) | REJEITAR | reconciliação |
| E15 | TUSS inexistente (157 itens) e prestador inexistente (69 guias) | SINALIZAR: membro `-1` | `relationships`; sinalizações |
| E16 | Atendimento em prestador descredenciado (138 guias) | SINALIZAR | sinalizações |
| E17 | Texto sujo em beneficiários (256), empresas (6) e prestadores (30) | PADRONIZAR | unit test; `accepted_values` de sexo; `relationships` de UF com o seed de UFs |
| E18 | Data de nascimento nula (10) | SINALIZAR: faixa `NAO_INFORMADA` | sinalizações; fronteiras da faixa |
| E19 / E20 | Mensalidade parcial (1.874), atrasada (7.518), em duplicidade (210) / nunca paga (3.807) | SINALIZAR / R09 | unit test de inadimplência; sinalizações |

Além dos erros injetados, o DW confere a **plausibilidade clínica**: o teste singular
`assert_procedimento_compativel_com_sexo_e_idade` cruza cada item do fato com `seed_restricoes_procedimento` (68 regras:
parto e ginecologia só em mulheres em idade compatível, próstata e PSA só em homens adultos, pediatria só de 0 a 18
anos, UTI neonatal só antes de 1 ano etc.) e exige zero violações; o `pytest` do gerador exige o mesmo nos CSVs.

| Testes no dbt (318, todos verdes) | Qtd. |
|---|---:|
| `not_null` / `unique` / `relationships` / `accepted_values` | 126 / 43 / 36 / 33 |
| Genéricos próprios: `valor_entre`, `expressao_verdadeira`, `combinacao_unica`, `vigencias_sem_sobreposicao`, `uma_versao_atual` | 17 / 14 / 10 / 2 / 2 |
| Singulares: R10, R11, dependente × titular, RN 63, reconciliações, agregado × fatos, fluxo × estoque da carteira, *point-in-time* da SCD 2 nos três fatos, sinistralidade em faixa, LGPD, plausibilidade clínica, coerência interna dos fatos (chaves de data e colunas derivadas) | 26 |
| Unit tests: dedupe, padronização, vigência, motivos da movimentação de plano (R05), faixa nas fronteiras, *point-in-time*, inadimplência, rejeição do item (R10/R11), pagamento indevido (R13/R14) | 9 |

No gerador: 28 testes `pytest` (RN 63, documentos, R01/R03/R05, volumes, calibração, curva de custo por idade, zero
procedimento incompatível com sexo ou idade, R10/R11, manifesto, reprodutibilidade), `ruff` sem erros e `sha256`
idêntico em duas gerações. `make verificar` também roda as 12 análises duas vezes e confere que a saída é idêntica a
`docs/resultados.md` (ordenação determinística).

Nos scripts de apoio: 76 testes `pytest` em `tests_scripts/` (rodam sem o DW construído) cobrem a formatação
no padrão brasileiro de `docs/resultados.md`, o modo `--conferir` e os portões de documentação e de reprodutibilidade,
provando também que cada portão falha quando deve (descrição faltando, CSV diferente, resultado desatualizado). Outros
testes conferem que as respostas publicadas fecham entre si: a operadora é a soma dos planos e das faixas, a Q03, a Q06
e a Q10 partem do mesmo total, as vidas-mês batem com a Q07, a Q06 não traz o membro desconhecido como grupo e a
variação da carteira é entradas − saídas.

## Números da execução

Última execução do zero (`make limpar && make all`, seed 42): `make all` em **42 s**, com
`dbt build` em 18,8 s e `PASS=356 WARN=0 ERROR=0` (5 seeds, 33 modelos, 309 testes de dados, 9 unit tests).

| Origem (CSV) | Linhas | | Mart / auditoria | Linhas |
|---|---:|---|---|---:|
| beneficiarios | 5.181 | | `dim_beneficiario` (versões SCD 2) | 5.533 |
| movimentacoes_plano | 5.538 | | `dim_contrato` / `dim_prestador` / `dim_procedimento` (+ `-1`) | 521 / 601 / 242 |
| contratos / empresas | 520 / 120 | | `dim_plano` / `dim_faixa_etaria` / `dim_tempo` | 8 / 11 / 1.461 |
| prestadores / procedimentos | 600 / 241 | | `fct_utilizacao` | 157.819 |
| guias | 70.183 | | `fct_mensalidades` | 93.634 |
| guia_itens | 159.942 | | `fct_carteira_mensal` (vidas-mês) | 93.634 |
| mensalidades | 93.994 | | `agg_sinistralidade_mensal` | 2.043 |
| tabela_precos / planos | 240 / 8 | | `audit_registros_rejeitados` / `audit_ajustes` | 1.204 / 1.077 |

## Como o projeto foi construído

Este projeto foi construído por uma **equipe de agentes de IA** — gerente de projeto, engenheiro de dados e revisor,
com os prompts em [`docs/equipe-de-agentes.md`](docs/equipe-de-agentes.md) — dirigida pelo autor, que definiu o objetivo
e a stack.

- **Gerente de projeto**: escreveu o plano (`docs/plano.md`: perguntas, regras, casos de borda, modelo, backlog e
  definição de pronto) e aprova ou reprova a entrega contra ele.
- **Engenheiro de dados**: implementou o backlog e registrou o que fez e os desvios em `docs/entrega.md`.
- **Revisor**: conferiu a entrega contra o plano (`docs/revisao.md`) e devolveu achados para correção.

## Próximos passos

- Orquestração com Airflow (uma DAG chamando cada etapa do `make`).
- Carga incremental de `fct_utilizacao` (`materialized: incremental` por data de apresentação).
- Versão em BigQuery/GCP com o mesmo projeto dbt.
- Painel no Power BI sobre `agg_sinistralidade_mensal`.
- Provisão de IBNR (sinistros ocorridos e não avisados) para fechar a sinistralidade dos meses recentes.

> Lembrete: **todos os dados são fictícios**, gerados com seed 42. Qualquer semelhança com pessoas, empresas ou
> prestadores reais é coincidência.
