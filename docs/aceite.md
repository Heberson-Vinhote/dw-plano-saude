# Aceite do gerente de projeto — DW "Vida Plena Saúde"

> 12/12/2026. A entrega (`docs/entrega.md`, incluindo a rodada de correções) e a revisão (`docs/revisao.md`, revalidação
> **APROVADO**) foram conferidas contra `docs/plano.md`. Os desvios justificados na §4 da entrega foram aceitos. Fiz uma
> conferência própria, só de leitura, no banco atual: as contagens dos marts e da auditoria e a sinistralidade de 76,46%
> batem com o README. A única coluna de CPF nos marts é `cpf_mascarado`.

## Backlog

| Item | Situação | Observação |
|---|---|---|
| B01 Esqueleto | Atendido com desvio | Arquivos a mais na árvore (desvio 1) |
| B02 dbt configurado | Atendido | 5 schemas, `generate_schema_name`, `DW_PATH` |
| B03 Referências | Atendido com desvio | 241 procedimentos em vez de ~250 (desvio 9) |
| B04 Cadastro | Atendido | 7,0% mudam de plano (meta 8% ± 3 p.p.) |
| B05 Assistencial | Atendido com desvio | Honorário só em internação cirúrgica (desvio 10); restrições clínicas (desvio 22) |
| B06 Financeiro | Atendido | |
| B07 Casos de borda e manifestos | Atendido com desvio | Manifesto mais rico, com linhas SINALIZAR/PADRONIZAR (desvio 3) |
| B08 Sources e seeds | Atendido com desvio | 5 seeds em vez de 4 (seed de restrições clínicas, desvio 22) |
| B09 Staging | Atendido com desvio | 13 `stg_`, inclusive os 2 dos manifestos (desvio 2) |
| B10 Unit tests do staging | Atendido | 2 verdes |
| B11 Vigência | Atendido | |
| B12 SCD 2 | Atendido com desvio | `int_movimentacoes__validada` separado (desvio 2) |
| B13 Macro `faixa_etaria` | Atendido | Unit test cobre as fronteiras |
| B14 Utilização validada | Atendido com desvio | *Point-in-time* testado em `int_guias__enriquecida` (desvio 6) |
| B15 Mensalidades validadas | Atendido com desvio | Interpretação da R09 documentada (desvio 5) |
| B16 Carteira beneficiário-mês | Atendido | |
| B17 `dim_tempo` | Atendido | 1.461 dias; Natal de 2025 é feriado |
| B18 Dimensões tipo 1 e 0 | Atendido com desvio | Colunas a mais (desvio 12) |
| B19 `dim_beneficiario` | Atendido | 5.533 versões; CPF só mascarado |
| B20 `fct_utilizacao` | Atendido | 157.819 linhas |
| B21 `fct_mensalidades` | Atendido | 93.634 linhas |
| B22 `fct_carteira_mensal` | Atendido | Diferença de R$ 10.477,35 explicada (RV07) |
| B23 Agregado | Atendido com desvio | Faixas em testes singulares; `warn` em plano × mês (desvio 8) |
| B24 Auditoria | Atendido com desvio | Motivos defensivos a mais, com 0 registros (desvio 4) |
| B25 Reconciliação | Atendido | 4 testes do plano + `assert_sinalizacoes_batem_com_manifesto` |
| B26 Análises Q01–Q12 | Atendido com desvio | Recortes de até 15 linhas (desvio 13); saída determinística |
| B27 Documentação dbt | Atendido | 33 modelos e 169 colunas descritos; `doc` blocks |
| B28 Make e Docker | Atendido com desvio | `make limpar && make all` em 1 min 57 s; Dockerfile não executado (desvio 18) |
| B29 README | Atendido com desvio | README enxuto, tabelas em `docs/resultados.md` (desvio 21, aprovado) |
| B30 Registro do engenheiro | Atendido | 22 desvios listados |

## Definição de pronto (§7)

| # | Critério | Situação |
|---|---|---|
| 1 | Pipeline com código 0 e `ERROR=0` | Atendido: `PASS=349 WARN=0 ERROR=0` (entrega e revisor) |
| 2 | Testes dbt (≥ 80) | Atendido: 311 (305 de dados + 6 unit tests), todas as categorias exigidas |
| 3 | pytest, ruff, sha256 | Atendido: 28 passaram; ruff sem erros; 13 CSVs idênticos |
| 4 | Documentação dbt | Atendido |
| 5 | README de portfólio | Atendido com desvio (21). RV15, RV16 e RV18 já aplicados |
| 6 | Script único | Atendido (`make all`, sem internet) |
| 7 | Registros sem bloqueante aberto | Atendido: revisão aprovada; RV17 é sugestão |
| 8 | Higiene | Atendido: `.gitignore` cobre os artefatos; CPF mascarado; `final` sem `select *` |

## Pendências conhecidas (não bloqueiam)

- Dockerfile e instalação via `.venv` não foram executados aqui: o ambiente não tem Docker e o brief proíbe instalar pacotes.
- As views de `raw` gravam o caminho absoluto dos CSVs. Isso está documentado no README; o consumo deve ser feito pelos marts.
- RV17 (sugestão): explicar na Q04 que a saída conta no último mês de cobertura, então a variação de m = entradas(m) − saídas(m−1).
- O README não descreve o teste `warn` de plano × mês. Hoje há 0 avisos; se aparecer algum, explicar no README (§7, item 1).
- 97% de utilização no ano (Q07) é um nível alto, que vem da calibração dos dados fictícios. O README já avisa.
- A execução final do zero vai ser feita por outra sessão. Se `docs/resultados.md` mudar, os números do README precisam ser conferidos de novo.
- Antes de publicar, o autor deve revisar e aprovar a versão final (RV18).

## Veredito

**APROVADO.** A entrega cumpre B01–B30 e a definição de pronto, com desvios justificados e aceitos. Não há bloqueante aberto.
