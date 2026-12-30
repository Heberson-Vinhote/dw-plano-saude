# Registro do engenheiro de dados (B30)

> Entrega do backlog B01–B30 de `docs/plano.md`. Todos os números abaixo são da **última execução real do zero**
> (`make limpar && make all`, seguida de `make verificar`), no ambiente de construção: Python 3.13, dbt-core 1.12.8,
> dbt-duckdb 1.11.1, duckdb 2.0.1, Faker 40.69.0, pandas 3.0.5, pytest 9.1.1, ruff 0.16.9, GNU Make 4.3.

## 1. Resultado da execução

Números da rodada de correções (§6), na última execução do zero:

```
$ make limpar && make all
...
Natural: 69211 guias, 157383 itens, 93754 mensalidades; sinistralidade 76.8%, glosa 5.9%, internação 36.1% da despesa
Geração concluída em 7.6 s (seed 42) em data/raw
Found 33 models, 12 analyses, 305 data tests, 5 seeds, 13 sources, 528 macros, 6 unit tests
Finished running 5 seeds, 13 table models, 305 data tests, 6 unit tests, 20 view models in 0 hours 0 minutes and 19.91 seconds
Done. PASS=349 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=349
Escrito docs/resultados.md
Modelos verificados: 33; colunas de marts/audit verificadas: 169
Documentação completa.
make all concluído em 52 s

real    1m56.855s   (make limpar + make all)

$ make verificar
All checks passed!                    (ruff check)
21 files already formatted            (ruff format --check)
28 passed in 16.76s                   (pytest)
Reprodutível: 13 CSVs com sha256 idêntico nas duas gerações (seed 42).
Resultados determinísticos: duas execuções idênticas e iguais a resultados.md.
```

| Item | Número real |
|---|---|
| Modelos dbt | 33 (13 staging, 7 intermediate, 11 marts, 2 audit) + 5 seeds + 13 sources + 12 análises |
| Testes de dados dbt | 305 verdes: 283 genéricos (`not_null` 126, `unique` 43, `relationships` 36, `accepted_values` 33, `valor_entre` 17, `expressao_verdadeira` 14, `combinacao_unica` 10, `vigencias_sem_sobreposicao` 2, `uma_versao_atual` 2) + 22 singulares |
| Unit tests dbt | 6 verdes |
| **Total de testes dbt** | **311** (meta do plano: ≥ 80), `WARN=0`, `ERROR=0` |
| Testes do gerador | 28 `pytest` verdes; `ruff check` e `ruff format --check` sem erros |
| Reprodutibilidade | sha256 idêntico nos 13 CSVs, em dois processos com `PYTHONHASHSEED` diferentes; as 12 análises dão a mesma saída em duas execuções |
| Tempo | gerador 7,6 s; `dbt build` 19,9 s; **`make all` 52 s**; `make limpar && make all` 1 min 57 s (meta: < 3 min) |
| Indicadores | sinistralidade 76,46% (2024 78,4%; 2025 74,8%); glosa 7,13%; inadimplência 4,98%; internação + honorários 36,4% da despesa |

Sobre o tempo: na pasta compartilhada onde o projeto foi construído, apagar arquivos é lento (cerca de 60 ms por
arquivo), e o `make limpar` gasta cerca de 60 s só em `dbt_vida_plena/target/`. Num disco local essa etapa leva menos
de 1 s. O banco fica em `warehouse/vida_plena.duckdb` (configurável por `DW_PATH`).

## 2. Comandos

```bash
make help                        # lista os alvos
make all                         # limpar → gerar → dbt build → análises → docs (com tempo total)
make verificar                   # ruff + pytest + reprodutibilidade dos CSVs + determinismo das análises
make gerar | dbt-debug | dbt-seed | dbt-build | analises | docs | lint | testar-gerador | verificar-reprodutibilidade | verificar-resultados | instalar | limpar
make all DW_PATH=/outro/disco/vida_plena.duckdb   # banco fora da pasta do projeto
```

O Makefile exporta `DBT_PROFILES_DIR`, `DW_PATH` e `DW_RAW_PATH` com caminhos absolutos. Usa `python`, `dbt` e `ruff`
de `.venv` quando essa pasta existe (`make instalar` a cria); senão, os do `PATH` (o `dbt` cai em `~/.local/bin/dbt`).

## 3. O que foi feito por item do backlog

| Item | Entrega | Aceite verificado |
|---|---|---|
| B01 Esqueleto | Árvore da §5.2, `.gitignore`, `requirements.txt` com versões fixadas, `pyproject.toml` (ruff/pytest) | `make help` lista 14 alvos com descrição |
| B02 dbt | `dbt_project.yml`, `profiles.yml` (DuckDB via `DW_PATH`), schemas `raw/staging/intermediate/marts/audit`, macro `generate_schema_name` | `dbt build` conecta e cria os 5 schemas |
| B03 Referências | 8 planos, 240 preços (3 vigências, reajuste 6–9%), 120 empresas, 600 prestadores, 241 procedimentos (com restrição de sexo e idade lida do seed `seed_restricoes_procedimento`) | pytest: RN 63 em 24 combinações plano × vigência; CNPJ 14 / CPF 11 dígitos |
| B04 Cadastro | 520 contratos, 5.130 beneficiários (+51 duplicatas na saída), 5.538 movimentações | pytest: dia 1 / último dia, dependente segue titular (contrato, plano, fim), R05; 7,0% mudam de plano |
| B05 Assistencial | 69.211 guias e 157.383 itens naturais; procedimento sorteado só entre os elegíveis para o sexo e a idade; frequência e gravidade por idade; glosas com os 6 motivos de rotina; prazos por tipo de prestador | pytest: volumes; sinistralidade natural 76,8%; glosa 5,9%; internação 36,1%; nenhum item viola R10/R11; plausibilidade clínica (§6) |
| B06 Financeiro | 93.754 mensalidades naturais com 5 comportamentos de pagamento | pytest: 1 por mês ativo; valor = tabela (R08); vencimento dia 10 |
| B07 Casos de borda | E01–E20 + `casos_borda_esperados.csv` (30 linhas) + `controle_carteira_esperada.csv` (24 competências) | pytest: os 20 casos com quantidade > 0; sha256 idêntico; gerador em 8 s |
| B08 Sources/seeds | 13 sources com descrição; 5 seeds com `_seeds.yml` | `seed_faixas_etarias_rn63` com 11 linhas (teste singular) |
| B09 Staging | 13 `stg_` com `try_cast`, padronização E17, dedupe E01–E03, `cpf_mascarado` | `unique`/`not_null` nas chaves; `accepted_values` nos domínios; sem `select *` no `final` |
| B10 Unit tests staging | Dedupe pela `data_atualizacao` mais recente; padronização de sexo e UF | 2 verdes |
| B11 Vigência | `int_beneficiarios__vigencia`: R03, órfãos (E05), ajuste E04 | `assert_dependente_nao_sobrevive_ao_titular` verde |
| B12 SCD 2 | `int_beneficiarios__historico_plano` por vigência (`lead − 1 dia`, `9999-12-31`) | `vigencias_sem_sobreposicao` (com continuidade) e `uma_versao_atual` verdes |
| B13 Guias | `int_guias__enriquecida`: R12, *point-in-time* (R04), faixa na data, flags E07/E15/E16 | unit tests de faixa nas fronteiras e de *point-in-time* |
| B14 Utilização | `int_utilizacao__validada`: R10–R15, motivo e fonte da rejeição, flags E07–E09 | reconciliações verdes |
| B15 Mensalidades | `int_mensalidades__validada`: R08, R09, E06, E19, E20, dias de atraso | unit test de inadimplência e atraso |
| B16 Carteira | `int_carteira__beneficiario_mes` (R02) | `assert_carteira_bate_com_controle` verde em todas as 24 competências, inclusive dez/2025 |
| B17 `dim_tempo` | 1.461 dias com feriados do seed | `assert_dim_tempo_completa` (Natal de 2025 é feriado) |
| B18 Dimensões 1/0 | plano, contrato, prestador, procedimento (membros `-1`), faixa etária | `unique`/`not_null`; contratos aplicados |
| B19 `dim_beneficiario` | 5.533 versões (408 versões extras de 357 beneficiários) | sem CPF completo (`assert_marts_sem_cpf_completo`); `assert_historico_cobre_beneficiarios_validos` |
| B20 `fct_utilizacao` | 157.819 itens | `relationships` de todas as `_sk` e datas; `valor_entre`; R10/R11 singulares |
| B21 `fct_mensalidades` | 93.634 mensalidades | unicidade beneficiário × competência; R08 contra a tabela |
| B22 `fct_carteira_mensal` | 93.634 vidas-mês | unicidade; dependente ativo tem titular ativo; despesa = utilização |
| B23 Agregado | `agg_sinistralidade_mensal`, 2.043 linhas | `assert_agregado_bate_com_fatos`; sinistralidade mensal entre 40% e 130% |
| B24 Auditoria | `audit_registros_rejeitados` (1.204) e `audit_ajustes` (1.077) | reconciliação com o manifesto: diferença 0 em todas as fontes e motivos |
| B25 Reconciliação | 4 testes do plano + `assert_sinalizacoes_batem_com_manifesto` | todos verdes, severidade `error` |
| B26 Análises | `analyses/q01..q12` com `ref()`; `scripts/responder_perguntas.py` | `docs/resultados.md` com 12 tabelas de no máximo 15 linhas, o SQL de cada uma e saída determinística |
| B27 Documentação | descrição em 33 modelos, 5 seeds, 13 sources e 169 colunas de marts/audit; `models/docs.md` com R01–R15, `decisao_scd2` e 4 fórmulas | `checar_documentacao.py` termina com 0; `dbt docs generate` sem erros |
| B28 Make/Docker | Makefile com os alvos do plano + `verificar`, `dbt-seed`; `Dockerfile` `python:3.13-slim` com `CMD make all` | `make limpar && make all` com código 0 em 1 min 57 s |
| B29 README | README de portfólio em português, enxuto (desvio 21) | números conferidos com `docs/resultados.md` desta execução |
| B30 Registro | este arquivo | — |

## 4. Desvios do plano e justificativas

1. **Arquivos a mais na árvore da §5.2**:
   - `gerador/util.py` concentra funções de data, idade e faixa, sorteio, dinheiro em centavos e máscaras, usadas por
     vários módulos;
   - `scripts/verificar_reprodutibilidade.py` implementa o alvo do Makefile. Ele gera duas vezes, em processos com
     `PYTHONHASHSEED` diferentes, e apaga a pasta temporária ao final;
   - `pyproject.toml` guarda a configuração do ruff e do pytest;
   - `.dockerignore`;
   - `dbt_vida_plena/models/docs.md` guarda os doc blocks.
2. **Modelos a mais**:
   - `int_movimentacoes__validada` separa a validação das movimentações (cascata do E05) da construção da SCD 2;
   - `stg_controle__casos_borda_esperados` e `stg_controle__carteira_esperada` tipam os dois manifestos usados nos
     testes de reconciliação. Há um `stg_` por source, e são 13 sources.
3. **Manifesto mais rico que o da §2.4**:
   - tem as colunas `caso` e `tratamento` além de `fonte`, `motivo` e `qtd_esperada`;
   - além das linhas REJEITAR/AJUSTAR, registra linhas SINALIZAR/PADRONIZAR com rótulos próprios. Exemplos:
     `ATENDIMENTO_FORA_VIGENCIA_GLOSADO`, `SEM_COBERTURA_PAGO_INDEVIDAMENTE`, `PRESTADOR_DESCREDENCIADO`,
     `NASCIMENTO_NULO`, `TEXTO_PADRONIZADO`, `PAGAMENTO_PARCIAL`, `NUNCA_PAGA`;
   - assim os 20 casos são reconciliados, não só os que vão para a auditoria. O teste extra
     `assert_sinalizacoes_batem_com_manifesto` cobre essas linhas. `assert_rejeitados_batem_com_manifesto` olha só
     REJEITAR/AJUSTAR, como no plano.
4. **Motivos de rejeição além da §2.4**:
   - `QUANTIDADE_INVALIDA`, `VALOR_GLOSADO_INVALIDO`, `PAGAMENTO_INCONSISTENTE` (R10/R11), `GUIA_INEXISTENTE`
     (item sem guia) e `PLANO_INCOMPATIVEL_CONTRATO` (R05) existem como regras defensivas e têm 0 registros nestes
     dados;
   - `PLANO_INCOMPATIVEL_CONTRATO` continua com 0 registros, mas desde 30/12/2026 é exercitada pelo unit test
     `ut_movimentacoes_motivos_e_r05`; a comparação é nula-segura (`is distinct from`), então contrato sem tipo de
     contratação conta como incompatível;
   - `DATA_INVALIDA` também cobre a data de alta inválida ou anterior ao atendimento na internação (R12) e a adesão
     ou vigência nula;
   - `DATA_FORA_DO_PERIODO` também cobre apresentação depois da data de corte.
5. **Interpretação da R09**:
   - `fl_inadimplente = valor_pago < valor_emitido` na data de corte (31/01/2026);
   - como os pagamentos só se acumulam e todas as competências já passaram de vencimento + 30 dias no corte (a de
     dez/2025 vence em 10/12/2025), "não quitada no corte" implica "sem pagamento integral até vencimento + 30";
   - a mensalidade parcial é inadimplente mesmo que o pagamento parcial tenha sido feito em dia, como diz o E19;
   - pagamentos atrasados do gerador acontecem entre 1 e 50 dias depois do vencimento, sempre antes do corte, e
     contam como `fl_pago_com_atraso`, não como inadimplência.
6. **Unit test de *point-in-time* em `int_guias__enriquecida`** e não em `int_utilizacao__validada`: a ligação à
   versão SCD 2 vigente acontece na guia. O item herda o resultado da guia.
7. **Testes genéricos a mais**: `combinacao_unica` e `expressao_verdadeira`, além dos três do plano. Eles substituem
   `dbt_utils`, que não pode ser usado (sem pacotes externos).
8. **Sinistralidade em faixa como testes singulares**:
   - mensal da operadora: 40% a 130%, severidade `error`;
   - plano × mês com pelo menos 100 vidas: 0% a 300%, severidade `warn`, porque carteiras pequenas oscilam com uma
     única internação. Na última execução não houve nenhum aviso.
9. **241 procedimentos** em vez de "~250": a lista curada por grupo deu 241 códigos, dentro do "aproximado".
10. **Guias de honorário** só são geradas para internações cirúrgicas. Internação clínica não tem honorário de
    equipe cirúrgica.
11. **R08 e faixa 0**: `assert_mensalidade_bate_com_tabela_precos` exclui as mensalidades da faixa `NAO_INFORMADA`
    (E18). A origem cobrou pela idade verdadeira, mas o DW não conhece o nascimento dessas pessoas. São 193 mensalidades em 2024–2025.
12. **Colunas a mais**:
    - `dim_tempo` tem `nome_feriado`. `fl_feriado_nacional` considera só `FERIADO`; os pontos facultativos
      (Carnaval, Corpus Christi) não contam;
    - `dim_contrato` tem `nome_fantasia`;
    - `agg_sinistralidade_mensal` tem `competencia`, `cod_plano`, `codigo_faixa` e `valor_apresentado` para leitura
      direta.
13. **Formato dos resultados (≤ 15 linhas por pergunta)**:
    - Q04 mostra os 12 meses de 2025; o churn de jan/2025 usa dez/2024;
    - Q08 agrupa as competências por trimestre, com um tipo de contratação por coluna;
    - Q06 mostra os 5 grupos TUSS de maior custo e os 10 procedimentos;
    - Q10 dá a taxa de internação como guias de internação por 1.000 vidas-ano.
14. **Glosa no mart (7,1%) maior que a natural do gerador (5,9%)**: os casos de borda E07 e E09 acrescentam glosas
    totais. As duas ficam dentro da meta de 3% a 8%.
15. **Calibração**: 97% da carteira usa o plano no ano (Q07). É alto para o mercado, mas foi mantido porque o plano
    não fixa meta para esse indicador. Mudar exigiria recalibrar volumes, que estão dentro das faixas da §3. O README
    diz que esse nível vem da calibração dos dados fictícios.
16. **Diagrama em estrela**: o diagrama da §4.4 do plano repete `prestador_sk PK` em `DIM_PRESTADOR`. No README a
    linha duplicada foi removida e `cpf_mascarado` foi incluído em `DIM_BENEFICIARIO`.
17. **Validação do Mermaid**: o `mermaid-cli` não está instalado e não pode ser instalado (sem internet e sem pacotes
    novos). Os dois diagramas foram conferidos à mão contra a gramática de `flowchart` e `erDiagram`, e um script
    conferiu o formato de cada linha de relacionamento e de atributo.
18. **Dockerfile não executado**: não há Docker no ambiente, como o plano já previa. Na rodada de correções, o
    comando documentado passou a montar `warehouse/` e `docs/` como volumes, e `.venv/` entrou no `.dockerignore`.
19. **ruff**: as regras ficam em `pyproject.toml` (E, F, W, I, B, UP, SIM, C4, DTZ, ISC). O limite de linha `E501`
    fica a cargo do `ruff format` (120 colunas). O código do gerador foi formatado com `ruff format`. Os CSVs
    gerados antes e depois da formatação têm sha256 idêntico.
20. **`audit_ajustes`** tem uma linha por cópia descartada: uma guia com duas cópias extras gera duas linhas. Assim a
    contagem bate com a quantidade de linhas injetadas no manifesto.
21. **README enxuto, com as tabelas em `docs/resultados.md` (aprovado pelo gerente na rodada de correções)**: a §7
    do plano pede consulta e resultado de cada pergunta no README. Para caber em ~300 linhas (RV04), o README traz
    uma tabela "pergunta → resposta em uma frase → link"; a tabela completa e o SQL de cada pergunta ficam em
    `docs/resultados.md`, com âncoras `#q01`…`#q12`. O README tem 314 linhas, das quais cerca de 90 são os dois
    diagramas Mermaid.
22. **Seed de restrições clínicas** (`seed_restricoes_procedimento`, 68 regras) e **teste singular**
    `assert_procedimento_compativel_com_sexo_e_idade` não estavam no plano; vieram do RV01. O gerador lê o mesmo CSV,
    então a regra fica num lugar só.

## 5. Observações para o revisor

- O `docs/resultados.md` é gerado: não editar à mão. As frases do README usam só números dessas tabelas.
- `make limpar` apaga só `data/raw/*.csv`, o arquivo `.duckdb` apontado por `DW_PATH` e `target/`, `logs/` e
  `dbt_packages/` do projeto dbt.
- Caches (`.pytest_cache`, `.ruff_cache`, `__pycache__`), `target/`, `logs/`, os CSVs e o banco estão no
  `.gitignore`.

## 6. Rodada de correções (revisão de `docs/revisao.md`)

Formato: achado → o que mudou → evidência. Os números são da execução da §1.

| Achado | O que mudou | Evidência |
|---|---|---|
| **RV01** Procedimento sem olhar sexo e idade | Novo seed `seed_restricoes_procedimento` (68 regras: obstetrícia, ginecologia e mamografia só em mulheres de idade compatível; próstata e PSA só em homens adultos; pediatria e UTI pediátrica de 0 a 18 anos; UTI neonatal antes de 1 ano; diárias e UTI adulto a partir de 15 anos etc.). O gerador (`referencias.py`, `assistencial.py`) lê o seed e sorteia só entre os procedimentos elegíveis para o sexo e a idade na data do atendimento; parto virou papel próprio (internação obstétrica de 1 a 4 dias, 80% cesariana, sem UTI nem OPME), com taxa mensal por idade só em mulheres de 15 a 44 anos. | Teste singular `assert_procedimento_compativel_com_sexo_e_idade` verde (cruza os 19.256 itens com regra; com o seed alterado de propósito, falhou com 1.278 e 1.359 linhas). `tests_gerador/test_plausibilidade_clinica.py`: zero item incompatível nos CSVs, inclusive nos casos de borda; partos só em mulheres de 14 a 50 anos. Consultas do revisor no DW (obstetrícia/ginecologia em homens, próstata/PSA em mulheres, pediatria e neonatal fora de 0–18, obstetrícia em 59+): 0 em todas. |
| **RV03** Curva de custo por idade invertida | Multiplicadores de consulta, SP/SADT e internação em curva em J (mínimo em 19–23, subida contínua até 79+, diferença por sexo de 19 a 48 anos) e gravidade por idade (permanência, UTI, terapia e exame de alto custo). Um gerador aleatório por beneficiário (`utilizacao:{seed}:{id}`), para que calibrar uma faixa não mexa nas outras; segue determinístico. `taxa_internacao` 0,0088 → 0,0098. | Q02 (2025): custo per capita R$ 164,56 (0–18) → R$ 1.143,27 (59+), **6,9×** (antes 3,1×); receita per capita 6,1× (RN 63); sinistralidade **69,4%** em 0–18 e **79,5%** em 59+ (antes 108,9% e 56,2%). Total 2024–2025: **76,5%** (meta 75–85%). Testes pytest da curva: razão 59+/0–18 entre 5 e 7 em 2025, custo crescente da faixa 2 à 10, sinistralidade de 49+ mais de 5 p.p. acima de 19–33. |
| **RV02** Leitura falsa da Q02 | Q02 refeita: além de receita, despesa e sinistralidade, traz receita e custo per capita e a % da despesa em internação por faixa. Todas as leituras do README foram reescritas com os números desta execução, sem causa que a tabela não mostre. | README, tabela "As 12 perguntas respondidas"; `docs/resultados.md#q02`. |
| **RV11** Causa não demonstrada na Q08 | A leitura cita o tamanho das carteiras (individual 19% e adesão 12% das vidas), sem falar de administradora. | README, linha da Q08. |
| **RV04** README longo | README de 1.179 → 314 linhas: "Resultados em destaque" logo após o problema de negócio, tabela pergunta → resposta → link e tabelas completas em `docs/resultados.md`. Desvio aprovado pelo gerente, registrado no desvio 21. | `wc -l README.md` = 314 (cerca de 90 são diagramas). |
| **RV05** Ordem não determinística | Desempate explícito na Q12 (`order by 1, 3 desc, 2`) e nas que podiam empatar: Q05 (`id_prestador`), Q06 (`grupo`, `cod_tuss`, item), Q11 (`tipo_prestador`). Novo alvo `make verificar-resultados` (dentro de `make verificar`) roda as análises duas vezes e compara com `docs/resultados.md`. | "Resultados determinísticos: duas execuções idênticas e iguais a resultados.md." |
| **RV06** Instalação com PEP 668 | README com `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`; `make instalar` cria `.venv` e instala nela; o Makefile usa as ferramentas de `.venv` quando ela existe. | `make all` e `make verificar` verdes sem `.venv` (ambiente de construção); o caminho com `.venv` não foi executado aqui porque o brief proíbe instalar pacotes. |
| **RV07** Três totais de despesa | Q09 usa a despesa total de 2025 (a mesma da Q01) como denominador; a última linha virou "Todos os ativos" e mostra 99,99%, com a diferença explicada. O README explica que a coluna de despesa da `fct_carteira_mensal` exclui os atendimentos fora da vigência. | Q09: R$ 1.770,32 de quem não esteve ativo em 2025; carteira R$ 36.265.557,88 × fato R$ 36.276.035,23 (diferença R$ 10.477,35, 0,03%). |
| **RV08** Formatação numérica | `responder_perguntas.py`: colunas de valor (receita, despesa, valor, custo, ticket) com 2 casas; as demais com a mesma escala em toda a coluna (até 3 casas). | `docs/resultados.md`. |
| **RV09** SCD 2 em `id_contrato` | Comentário de `dim_beneficiario.sql`, YAML e README dizem: tipo 2 em `cod_plano`; `id_contrato` vai em cada versão, mas a origem não traz troca de contrato. | `_marts__models.yml`; README, tabela de SCD. |
| **RV10** Imprecisões no README | Números da execução sem o relato do ambiente; E17 = "`accepted_values` de sexo; `relationships` de UF com o seed de UFs"; aviso de que o CLI do DuckDB é instalado à parte, com a alternativa em Python. | README, "Como rodar" e "Qualidade de dados". |
| **RV12** `gerar_sk` com nulos | Cada coluna passa por `coalesce(cast(col as varchar), '#NULO#')` antes do `concat_ws`. | `macros/gerar_sk.sql`; os 349 nós do `dbt build` verdes, com os testes `unique` das chaves substitutas. |
| **RV13** Docker sem volume; views com caminho absoluto | README e Dockerfile com `-v "$PWD/warehouse:/app/warehouse" -v "$PWD/docs:/app/docs"`; `.venv/` no `.dockerignore`. As views continuam com caminho absoluto (o `read_csv` precisa de um caminho na criação da view); o README avisa que elas dependem de `data/raw` e que o consumo deve usar os marts. | README, "Como rodar" e fim de "Arquitetura". |
| **RV14** Papel do autor | A seção diz que o projeto foi construído por uma equipe de agentes de IA (gerente, engenheiro, revisor; prompts em `../equipe-de-agentes.md`), dirigida pelo autor, que definiu o objetivo e a stack e aprovou as decisões. | README, "Como o projeto foi construído". |

**O que ficou sem corrigir, e por quê:**

- **Views com caminho absoluto (RV13)**: só documentado. Tornar o caminho relativo dependeria do diretório de
  trabalho de quem consulta o banco, o que quebra de outro jeito.
- **Dockerfile e caminho com `.venv` não executados**: não há Docker no ambiente, e o brief proíbe instalar pacotes.
- **97% de utilização (Q07)**: mantido (desvio 15); o README diz que vem da calibração dos dados fictícios.
- **Sinistralidade por faixa não é monotônica**: entre 39 e 58 anos ela oscila (78,4%, 72,8%, 78,1%, 73,4%), porque
  o preço por faixa (RN 63) também sobe em degraus. O custo per capita é estritamente crescente a partir de 19–23, e
  o README descreve a oscilação em vez de escondê-la.

## 7. Melhorias pós-aceite

- **21/12/2026 — Integração contínua**: `.github/workflows/ci.yml` roda `make instalar`, `make all`, `make verificar`
  e confere que nada mudou no repositório (`git diff --exit-code` e `git status --porcelain` vazio, o que pega
  também arquivo novo não rastreado) no GitHub Actions a cada push na `main` e a cada PR; selo de status no README.
- **30/12/2026 — R05 nula-segura e unit test das movimentações**: em `int_movimentacoes__validada`, a R05 comparava
  os tipos com `<>`; com o tipo do contrato nulo, a comparação dava NULL e a movimentação passava como válida sem a
  checagem. Agora usa `is distinct from`. O unit test `ut_movimentacoes_motivos_e_r05` cobre os 4 motivos e a ordem
  entre eles (9 casos: válida, plano de outro tipo, plano inexistente, contrato inexistente, contrato sem tipo,
  contrato sem tipo com plano inexistente, beneficiário inexistente, beneficiário rejeitado e data nula). Sem a
  correção, ele falha no caso do contrato sem tipo. A massa gerada não tem contrato sem tipo, então nenhum número de
  `docs/resultados.md` muda; `dbt build` passa a `PASS=356` (309 testes de dados + 9 unit tests).
