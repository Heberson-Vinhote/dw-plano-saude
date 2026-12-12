# Revisão sênior — DW "Vida Plena Saúde"

> Documento do **revisor**. Régua: `docs/plano.md` (Q01–Q12, R01–R15, E01–E20, §4, backlog B01–B30, §7).
> Relato conferido: `docs/entrega.md`. Data da revisão: 12/12/2026.
> O código do projeto **não foi alterado**. Toda execução foi feita numa cópia "clonada" em `/tmp`
> (`git init` + `git add -A` + `git clone`), para simular quem baixa o repositório e não mexer na pasta compartilhada.

## 1. Resumo

O núcleo técnico está **sólido**: o pipeline roda do zero sem erro, os 303 testes do dbt e os 23 do gerador passam,
as métricas batem com uma recomputação independente feita direto nos CSVs brutos, a SCD 2 e o *point-in-time* estão
corretos e os testes pegam erros de verdade (teste de mutação abaixo). O problema está na **credibilidade de domínio
dos dados fictícios** e em uma **afirmação falsa no README**, que um recrutador do setor de saúde notaria.

| Classe | Qtd. | Achados |
|---|---:|---|
| Bloqueante | 2 | RV01, RV02 |
| Importante | 4 | RV03, RV04, RV05, RV06 |
| Sugestão | 8 | RV07–RV14 |

**Veredito: MUDANÇAS NECESSÁRIAS** (detalhe no fim).

## 2. O que foi verificado e está correto

| Item | Como verifiquei | Resultado |
|---|---|---|
| Reprodutibilidade do zero | Clone sem `data/raw`, `warehouse` nem `target`; `time make all` | código 0; `PASS=340 WARN=0 ERROR=0 SKIP=0`; `make all` em **40 s** (meta < 3 min) |
| Verificações do gerador | `make verificar` | `ruff` sem erros, 20 arquivos formatados, `23 passed`, sha256 idêntico nos 13 CSVs |
| `make dbt-debug` (B02) | rodado no clone | `All checks passed!` |
| Carteira ativa dez/2025 | Recomputação independente a partir de `beneficiarios.csv` (dedupe por `data_atualizacao`, R03, órfãos fora, R02) | **4.068** = `fct_carteira_mensal`; vidas-mês 2024–2025: **93.634** = DW |
| Sinistralidade (Q01) | Receita = mensalidades válidas recomputadas; despesa = itens válidos recomputados (R10–R12, dedupe) | 2024: **83,28%** (18.412.170,52 ÷ 22.108.449,76); 2025: **76,01%** (19.258.528,00 ÷ 25.335.670,01) — idênticos ao `agg_sinistralidade_mensal` e ao README |
| Taxa de glosa | idem | 2.953.248,37 ÷ 40.623.946,89 = **7,27%** = DW |
| Inadimplência | idem, regra do desvio 5 da entrega | 2.276.976,66 ÷ 47.444.119,77 = **4,80%** = DW |
| Indicadores do README §8 | consulta no DuckDB | 79,4%, 38,9%, 3.808–4.068 vidas, 357 beneficiários com mudança de plano: todos conferem |
| Tabelas do README × `docs/resultados.md` | script comparando as 129 linhas de tabela | 0 linhas ausentes ou diferentes |
| Grão e fan-out | contagem de linhas × chaves distintas | `fct_utilizacao` 155.984 = `utilizacao_sk` distintas = (`numero_guia`,`seq_item`) distintos; `fct_mensalidades` 93.634 = (`id_beneficiario`,`competencia_sk`) distintos; `agg` sem chave repetida; `dim_contrato` 521 = `id_contrato` distintos |
| SCD 2 de `dim_beneficiario` | consultas independentes | 5.533 versões / 5.125 beneficiários / 5.125 versões atuais; 0 sobreposições ou buracos; 1ª versão começa sempre na `data_adesao`; 0 versões consecutivas com o mesmo plano; nº de versões = movimentações válidas (5.538 − 5) |
| *Point-in-time* nos fatos | join fato × dimensão conferindo a data do evento na vigência | 0 violações em `fct_utilizacao` (inclusive regra "antes da adesão → 1ª versão; depois do fim → última"), `fct_mensalidades` e `fct_carteira_mensal`; `plano_sk` do fato = plano da versão em 100% das linhas |
| Dependente × titular | consulta | 0 dependentes com plano diferente do titular na mesma competência |
| Membros "Não informado" | consulta | uma linha `-1` em prestador, procedimento e contrato; 149 itens em prestador `-1` (69 guias) e 156 em procedimento `-1`, como no manifesto |
| `dim_tempo` | consulta | 1.461 dias, `data_sk` único; Natal, Sexta-feira Santa e 20/11 marcados; Carnaval (ponto facultativo) não, como documentado |
| Semiaditividade | consulta e docs | `qtd_vidas` documentada como semiaditiva; média 2025 = 3.960,6 vidas, coerente com Q07 |
| Testes significativos | **mutação**: (a) troquei `least(...)` da R03 pelo cancelamento do próprio dependente; (b) troquei o join *point-in-time* pela versão atual | (a) falham o unit test de vigência e, sem unit tests, 6 testes de dados (`assert_dependente_nao_sobrevive_ao_titular`, reconciliações com manifesto e controle, dependente ativo × titular); (b) falham o unit test de *point-in-time* e 2 reconciliações. Mutações revertidas no clone |
| Convenções | script sobre os 33 modelos | nenhum `select *` no CTE `final`; nenhum join no staging; contratos em todos os marts; inventário de testes bate com a entrega (123 `not_null`, 42 `unique`, 35 `relationships`, 32 `accepted_values`, 44 genéricos próprios, 21 singulares, 6 unit) |
| LGPD | consulta | `cpf_mascarado` no formato `***.126.215-**`; nenhuma coluna de CPF em claro nos marts |
| Higiene | `git status --ignored` no clone + listagem da pasta | CSVs, `.duckdb`, `target/`, `logs/`, caches e `__pycache__` ignorados; 121 arquivos versionáveis, nenhum temporário; nenhum segredo (busca por `key/secret/password/token/senha`) |
| Mermaid | conferência manual da gramática (`flowchart` e `erDiagram`); não há `mermaid-cli` no ambiente | sintaxe válida: rótulos entre aspas, `PK`/`FK`, comentários de atributo, aresta `-.->|manifestos|` |

---

## 3. Achados

### Bloqueantes

#### RV01 — O gerador sorteia procedimentos sem olhar sexo nem idade (registros clinicamente impossíveis)

- **Arquivo**: `gerador/assistencial.py`, linhas 75–76 (`Rede.procedimento` = `rng.choice(self.por_papel[papel])`).
- **Problema**: o procedimento de cada item é sorteado só pelo papel (consulta, exame, internação…). O resultado são
  cesarianas e partos em homens, mamografia e colposcopia em homens, PSA e prostatectomia em mulheres, consulta
  pediátrica para idosos e diária de UTI neonatal para adultos. Num portfólio **do setor de saúde**, qualquer pessoa
  da área que abra o DW e filtre um procedimento vê isso na hora, e a credibilidade do projeto inteiro cai. O plano
  pede utilização "calibrada por idade e sexo" (B05); hoje só o volume é calibrado, não o tipo de procedimento.
- **Evidência** (DuckDB, `fct_utilizacao` × `dim_procedimento` × `dim_beneficiario` × `dim_faixa_etaria`):

  | Combinação impossível | Itens no fato |
  |---|---:|
  | Parto, cesariana, ultrassom ou diária obstétrica em **homem** | 402 |
  | Consulta de ginecologia, mamografia ou colposcopia em **homem** | 1.721 |
  | PSA, prostatectomia ou ressecção de próstata em **mulher** | 779 |
  | Consulta de **pediatria** fora da faixa 0–18 | 2.297 |
  | Diária de **UTI neonatal** fora da faixa 0–18 | 28 |
  | Parto/cesariana/obstetrícia em mulher de **59 anos ou mais** | 81 |

- **Correção esperada**:
  1. em `procedimentos` (referência do gerador), atributos de elegibilidade: sexo permitido e idade mínima/máxima
     (obstetrícia: F, ~14–50; ginecologia/mamografia/colposcopia: F; próstata/PSA: M; pediatria: 0–18; UTI neonatal:
     0 ano), e o sorteio filtra pela elegibilidade do beneficiário na data;
  2. teste `pytest` "nenhum item natural incompatível com sexo/idade" e um teste singular dbt sobre `fct_utilizacao`
     (com lista de códigos restritos num seed, por exemplo `seed_restricoes_procedimento.csv`). Se quiser manter
     alguns como "erro da origem", transforme isso num caso de borda novo, com manifesto e flag, e não em ruído;
  3. regenerar, rodar `make all` e atualizar README e `docs/entrega.md` com os novos números (as metas da §3 do plano
     precisam continuar dentro da faixa).

#### RV02 — Afirmação falsa na leitura de Q02 do README

- **Arquivo**: `README.md`, linha 450 (leitura da Q02).
- **Problema**: o texto diz que as faixas 0–18 e 24–33 passam de 100% de sinistralidade "puxadas por pediatria e
  obstetrícia". Os dados não mostram isso: a participação desses procedimentos na despesa é baixa e parecida em
  todas as faixas, inclusive na de 59+. É uma conclusão de negócio que o próprio DW desmente.
- **Evidência** (despesa de 2025 por faixa; procedimentos com "parto", "obst", "cesar", "neonat" ou "pediatr" na
  descrição):

  | Faixa | % da despesa em pediatria/obstetrícia |
  |---|---:|
  | 0 a 18 | 5,8 |
  | 24 a 28 | 2,9 |
  | 29 a 33 | 4,0 |
  | 59 ou mais | 6,0 |

- **Correção esperada**: depois do RV01, reescrever a leitura a partir de uma decomposição real (por exemplo, despesa
  por grupo TUSS e por faixa, ou frequência × ticket por faixa) e afirmar só o que a tabela mostra. Vale como regra
  para as 12 leituras: cada frase causal precisa de um número que a sustente ou deve ser escrita como hipótese.

### Importantes

#### RV03 — Curva de custo por idade invertida em relação ao setor

- **Arquivo**: `gerador/assistencial.py`, linhas 87–102 (`multiplicadores_utilizacao`); leitura da Q02 no README.
- **Problema**: o custo per capita da faixa 59+ é só **3,1×** o da faixa 0–18 (R$ 808,60 × R$ 258,43), enquanto o
  preço pode chegar a 6× (R07). O resultado é sinistralidade de **108,9%** em 0–18 e **56,2%** em 59+, o oposto do
  padrão do setor, em que a última faixa é subsidiada justamente porque o custo dela passa do teto de 6×. A leitura
  atual usa o teto da RN 63 como explicação do padrão invertido, o que soa errado para quem conhece o mercado.
- **Evidência**: tabela Q02 em `docs/resultados.md` (custo per capita 258,43 → 808,60; sinistralidade 108,9 → 56,2).
- **Correção esperada**: recalibrar os multiplicadores (principalmente internação e SP/SADT acima de 59 anos e a
  faixa 5–18) para que o custo per capita de 59+ fique em torno de 6–8× o da faixa mais barata, mantendo as metas da
  §3 do plano; ou, se a calibração ficar como está, a leitura deve dizer que é uma característica dos dados fictícios,
  não do mercado.

#### RV04 — README longo demais para leitura rápida

- **Arquivo**: `README.md`.
- **Problema**: 1.179 linhas e 54 KB. Mesmo com as consultas SQL recolhidas em `<details>`, sobram cerca de
  **660 linhas e 5.800 palavras visíveis**. Os indicadores gerais, que são o que um recrutador quer ver primeiro,
  só aparecem na §8, no fim do arquivo.
- **Evidência**: `wc -l README.md` → 1179; contagem sem os blocos `<details>` → 661 linhas / 5.795 palavras;
  `grep -n 'Indicadores gerais' README.md` → linha 1152.
- **Correção esperada**:
  - logo após o parágrafo de abertura, um bloco "Resultados em destaque" com 4 a 6 números (sinistralidade, glosa,
    inadimplência, carteira, testes, tempo do `make all`) e 2 ou 3 achados;
  - na §7, uma tabela "pergunta → resposta em uma frase → link" e as tabelas completas em `docs/resultados.md` (que já
    é gerado), ou cada tabela também dentro de `<details>`;
  - meta: até ~300 linhas visíveis.
  
  A §7 do plano pede cada pergunta com consulta e resultado no README. Mover as tabelas para `docs/resultados.md`
  com link precisa do aceite do gerente; a alternativa de recolher tudo em `<details>` cumpre o plano ao pé da letra.

#### RV05 — `docs/resultados.md` muda a cada execução (ordem não determinística na Q12)

- **Arquivo**: `dbt_vida_plena/analyses/q12_qualidade_dados.sql`, última linha (`order by 1, 3 desc`).
- **Problema**: `APRESENTACAO_ANTES_ATENDIMENTO` e `BENEFICIARIO_INEXISTENTE` empatam em 69 na fonte `guias`, e a ordem
  entre elas varia. Como `docs/resultados.md` é versionado, cada `make all` deixa o repositório "sujo", o que contradiz
  a promessa de reprodutibilidade.
- **Evidência**: depois do `make all` no clone, `git status --short` → ` M docs/resultados.md`; 4 execuções seguidas de
  `make analises` → 3 arquivos diferentes entre si, sempre só nas linhas 199–201 (Q12).
- **Correção esperada**: desempate explícito (`order by 1, 3 desc, 2`). Depois, rodar `make analises` duas vezes e
  conferir `diff` vazio. Vale incluir essa checagem no `make verificar`.

#### RV06 — Instalação para quem clona falha no Python do sistema (PEP 668)

- **Arquivos**: `README.md` §4 (`pip install -r requirements.txt   # ou: make instalar`); `Makefile`, alvo `instalar`.
- **Problema**: em Ubuntu 23.04+ e Debian 12+, `pip install` no Python do sistema termina com
  `externally-managed-environment`. O README não fala em ambiente virtual, embora o `.gitignore` já preveja `.venv/`.
  Quem clona e segue o passo a passo para no primeiro comando.
- **Evidência**: no próprio ambiente de revisão (Ubuntu 24.04.5 LTS) existe `/usr/lib/python3.12/EXTERNALLY-MANAGED`.
  Não rodei `pip install` porque a revisão não pode instalar pacotes.
- **Correção esperada**: no README, `python3.13 -m venv .venv && source .venv/bin/activate && pip install -r
  requirements.txt`. No Makefile, `instalar` cria e usa `.venv` (ou o README avisa que o alvo espera um venv ativo).

### Sugestões

#### RV07 — "Despesa" com três totais diferentes conforme a consulta

- **Arquivos**: `analyses/q09_concentracao_custo.sql`; `models/marts/fct_carteira_mensal.sql`.
- **Problema**: a linha "Todos" da Q09 (100% da "despesa de 2025") soma **R$ 19.257.325,57**, enquanto a Q01 mostra
  **R$ 19.258.528,00** (diferença de R$ 1.202,43: atendimentos de 2025 de quem não esteve ativo em 2025).
  `fct_carteira_mensal.valor_despesa_assistencial` soma R$ 37.660.170,48 contra R$ 37.670.698,52 da `fct_utilizacao`
  (R$ 10.528,04 fora da vigência). A diferença da carteira segue a B22 e está documentada no YAML, mas um leitor atento
  da Q09 vai estranhar.
- **Correção esperada**: na Q09, usar a despesa total de 2025 como denominador ou dizer na leitura que o universo é
  "beneficiários ativos em 2025". No README, uma linha explicando que o per capita via `fct_carteira_mensal` exclui
  atendimentos fora da vigência.

#### RV08 — Formatação numérica inconsistente em `docs/resultados.md`

- **Arquivo**: `scripts/responder_perguntas.py`, linhas 35–47 (`formatar_valor`).
- **Problema**: valores abaixo de 1.000 saem com a representação crua (`808,6`, `1,0`, `0,05`, `489,5`), e valores a
  partir de 1.000 saem com duas casas (`3.509,00`, `2.606,90`). Na Q02, o per capita da faixa 59+ aparece como
  `808,6`, e o da faixa ao lado como `480,71`.
- **Correção esperada**: casas decimais fixas por coluna, por exemplo valores em R$ sempre com 2, colunas `_pct` com
  1 ou 2, e o mesmo número de casas na coluna inteira.

#### RV09 — SCD 2 "em `cod_plano` e `id_contrato`" promete mais do que entrega

- **Arquivos**: `models/intermediate/int_movimentacoes__validada.sql` (`b.id_contrato` vem do cadastro atual);
  `README.md` (tabela "Tipo de SCD das dimensões").
- **Problema**: a origem não tem histórico de contrato, então `id_contrato` é igual em todas as versões. A consulta
  "beneficiários com mais de um `id_contrato`" retorna **0**. O README já cita a limitação na tabela de trade-offs,
  mas a tabela de SCD diz "Tipo 2 em `cod_plano` e `id_contrato`".
- **Correção esperada**: "Tipo 2 em `cod_plano`; `id_contrato` é carregado na versão, mas a origem não traz troca de
  contrato".

#### RV10 — Pequenas imprecisões e ruído no README

- **Arquivo**: `README.md`.
- **Problema**:
  - §8 descreve o ambiente de construção ("pasta compartilhada lenta", "~730 arquivos de `target/`", 1 min 56 s),
    o que não interessa a quem lê o portfólio;
  - na §6, a linha E17 diz "`accepted_values` de sexo e UF", mas a UF é testada com `relationships` para
    `seed_ufs_regioes` (que é até melhor);
  - a §4 manda usar o CLI `duckdb`, que não vem com o `requirements.txt` e não existe no ambiente
    (`which duckdb` não encontra nada). A alternativa em Python funciona: testei.
- **Correção esperada**:
  - §8: só "`make all` do zero em ~1 min";
  - §6, E17: trocar por "`accepted_values` de sexo; `relationships` de UF com o seed de UFs";
  - §4: avisar que o CLI do DuckDB é instalado à parte.

#### RV11 — Leitura da Q08 com causa não demonstrada

- **Arquivo**: `README.md`, linha 838.
- **Problema**: a leitura atribui a volatilidade do coletivo por adesão à "cobrança feita pessoa a pessoa via
  administradora". O gerador não modela administradora. A oscilação vem do tamanho pequeno da carteira de adesão
  (~12% das vidas).
- **Correção esperada**: escrever como hipótese ("na vida real, costuma refletir…") ou citar o tamanho da carteira.

#### RV12 — `gerar_sk` colide quando há nulos

- **Arquivo**: `dbt_vida_plena/macros/gerar_sk.sql`.
- **Problema**: `concat_ws` ignora nulos, então `('A', null)` e `(null, 'A')` geram o mesmo md5. Hoje não acontece,
  porque todas as colunas usadas têm `not_null`, mas a macro é genérica.
- **Correção esperada**: `coalesce(cast(col as varchar), '#NULO#')` para cada coluna antes do `concat_ws`.

#### RV13 — Execução via Docker descarta o resultado; views gravam caminho absoluto

- **Arquivos**: `README.md` §4 (`docker run --rm vida-plena`); `models/staging/_sources.yml`.
- **Problema**:
  - com `--rm` e sem volume, o `.duckdb` e o `docs/resultados.md` somem quando o contêiner termina;
  - as views de staging e intermediate guardam o caminho absoluto dos CSVs. Por exemplo,
    `duckdb_views()` mostra `read_csv('/mnt/attach/project-files/.../guias.csv', ...)` dentro de `stg_origem__guias`.
    Se a pasta for movida, essas views quebram (os marts são tabelas e continuam funcionando).
- **Correção esperada**:
  - Docker: `docker run --rm -v "$PWD/warehouse:/app/warehouse" -v "$PWD/docs:/app/docs" vida-plena`;
  - views: uma frase no README de que elas dependem de `data/raw` e de que, para consumo, o certo são os marts.

#### RV14 — Seção "Como o projeto foi construído: equipe de agentes"

- **Arquivo**: `README.md` §9.
- **Problema**: a seção é transparente, o que é bom. Mas, num portfólio pessoal, quem lê vai querer saber qual foi
  o papel do autor.
- **Correção esperada**: decisão do dono do portfólio. Se a seção ficar, vale uma frase sobre o que o autor
  definiu, decidiu e revisou (escopo, regras de negócio, aprovação).

---

## 4. Observações sem achado

- **R09**: a leitura literal do parêntese do plano daria 3,91% de inadimplência, e a implementação dá 4,80%. A
  diferença são as 1.878 mensalidades pagas parcialmente dentro de 30 dias. A interpretação do engenheiro (desvio 5)
  é coerente com o E19, que manda a parcial entrar na R09, e tem unit test. Aceita.
- **Desvios 1–20 da entrega**: todos justificados e coerentes com o que verifiquei.
- **Tempos**: a entrega cita 54 s para o `make all`. No clone, em disco local, foram 40 s. Os dois cumprem a meta.

## 5. Veredito

**MUDANÇAS NECESSÁRIAS.**

O pipeline, a modelagem e as métricas estão aprovados tecnicamente. Para aprovar a entrega faltam:

- **RV01**: elegibilidade de procedimento por sexo e idade no gerador, com teste e regeneração;
- **RV02**: leitura da Q02 sustentada pelos dados.

Recomendo resolver junto:

- RV03 e RV04, que pesam muito na impressão de um recrutador da área;
- RV05 e RV06, que são correções de poucas linhas.

Depois de corrigir, rodar `make limpar && make all && make verificar` e atualizar os números do README e da
`docs/entrega.md`.

---

## 6. Revalidação (rodada de correções de `docs/entrega.md` §6)

> Data: 12/12/2026. Mesma régua e mesmo método da primeira revisão: o código **não foi alterado**. Tudo rodou numa
> cópia clonada em `/tmp` (sem `data/raw`, `warehouse` e `target`), apagada no fim. As consultas de conferência foram
> escritas pelo revisor, direto nos CSVs brutos e no DuckDB, sem reaproveitar o SQL do projeto.

### 6.1 Execução do zero

| Comando | Resultado |
|---|---|
| `make limpar && make all` | código 0; `PASS=349 WARN=0 ERROR=0 SKIP=0` (5 seeds, 33 modelos, 305 testes de dados, 6 unit tests); **43 s** |
| `make verificar` | código 0; `ruff` sem erros, 21 arquivos formatados, **28 passed**, sha256 idêntico nos 13 CSVs, "Resultados determinísticos" |
| `git status` no clone depois de `make all` | **limpo**: o `docs/resultados.md` gerado do zero é idêntico ao versionado |
| CSVs do clone × CSVs da pasta compartilhada | sha256 idêntico nos 13 arquivos |
| Inventário de testes (`manifest.json`) | 126 `not_null`, 43 `unique`, 36 `relationships`, 33 `accepted_values`, 45 genéricos próprios, 22 singulares, 6 unit = **311**, igual ao README; só `assert_sinistralidade_plano_mes_em_faixa` é `warn` (já era, desvio 8) |

Recomputação independente a partir dos CSVs brutos (dedupe, R03, órfãos, R10–R12, vigência), sem usar o dbt:

| Métrica | Revisor | DW / README |
|---|---|---|
| Sinistralidade 2024 / 2025 / total | 78,41% / 74,76% / **76,46%** | 78,4% / 74,8% / **76,5%** |
| Receita 2025 / despesa 2025 | R$ 25.335.670,01 / R$ 18.940.600,49 | idênticas (Q01) |
| Despesa 2024–2025 | R$ 36.276.035,23 | = `fct_utilizacao` = `agg_sinistralidade_mensal` |
| Glosa / inadimplência | 7,13% / 4,98% | 7,1% / 5,0% |
| `fct_carteira_mensal` × fato | diferença R$ 10.477,35 | igual ao README |
| % de vidas no AM | 70,1% | "70% no Amazonas" |

### 6.2 Status de cada achado

| Achado | Status | Evidência do revisor |
|---|---|---|
| **RV01** Procedimento sem olhar sexo/idade | **Resolvido** | Regras próprias por palavra-chave (não pelo seed do projeto) sobre **todos** os 160.417 itens brutos, inclusive duplicados e rejeitados: **0** obstetrícia/ginecologia/mamografia/colposcopia em homem, **0** próstata/PSA em mulher, **0** pediatria/neonatal acima de 18 anos, **0** UTI neonatal a partir de 1 ano, **0** obstetrícia fora de 12–54 anos. Cesariana 18–44 anos, parto normal 29–36, PSA 40+, mamografia 35+. 44 internações de parto em 2 anos, 85% cesáreas. As 68 regras do seed casam 100% com o catálogo. Mutação: troquei o sexo do PSA no seed e o teste singular falhou com 409 linhas; revertido. |
| **RV02** Leitura falsa da Q02 | **Resolvido** | Todas as frases da Q02 (README e destaques) conferem com a tabela: 69,4% / 67,1% / 79,5%; 72,8–78,4% de 39 a 58; custo 6,9× (164,56 → 1.143,27); receita 6,1×; internação 29,5% e 41,6%. |
| **RV03** Curva de custo invertida | **Resolvido** | Recomputação própria por faixa (2025): custo per capita 164 → 1.155 (**7,0×**), crescente a partir de 19–23; sinistralidade 69% em 0–18 e 80% em 59+. A tabela de preços respeita o teto: razão máxima faixa 10 ÷ faixa 1 = **5,9×** por plano. |
| **RV04** README longo | **Resolvido** | 315 linhas (sem `<details>`), "Resultados em destaque" na linha 28, tabela pergunta → resposta → link; tabelas completas em `docs/resultados.md` (desvio aprovado pelo gerente). |
| **RV05** Ordem não determinística | **Resolvido** | 4 × `make analises` → md5 idêntico; clone do zero não suja o repositório; `verificar-resultados` dentro de `make verificar`. Desempates conferidos em Q05, Q06, Q09, Q11 e Q12. |
| **RV06** PEP 668 | **Resolvido** | README com `venv`; `make instalar` cria `.venv`; Makefile prefere `.venv`. O caminho com `.venv` não foi executado (proibido instalar pacotes), como na entrega. |
| **RV07** Três totais de despesa | **Resolvido** | Q09 com denominador = despesa de 2025 da Q01; "Todos os ativos" = 99,99% (R$ 1.770,32 explicados). |
| **RV08** Formatação numérica | **Resolvido** | Casas decimais constantes em cada coluna das 12 tabelas. |
| **RV09** SCD 2 em `id_contrato` | **Resolvido** | README, YAML e comentário do modelo dizem "tipo 2 em `cod_plano`". |
| **RV10** Imprecisões no README | **Resolvido** | Sem relato do ambiente; E17 corrigido; aviso do CLI do DuckDB; os dois comandos de exploração do README rodam (testados em Python). |
| **RV11** Causa não demonstrada na Q08 | **Resolvido** | Leitura cita o tamanho das carteiras (2025: individual 19,5% e adesão 12,4% das vidas-ano). |
| **RV12** `gerar_sk` com nulos | **Resolvido** | `coalesce(cast(col as varchar), '#NULO#')`; chaves únicas nos fatos e dimensões. |
| **RV13** Docker sem volume; views com caminho absoluto | **Resolvido** (views só documentadas, aceito) | Volumes no README e no Dockerfile; README avisa que as views dependem de `data/raw` e que o consumo é pelos marts. |
| **RV14** Papel do autor | **Resolvido**, com ressalvas em RV15 e RV18 | Seção diz o que o autor fez. |

**Regressões**: nenhuma. Sem fan-out (`fct_utilizacao` 157.819 = chaves substitutas = (`numero_guia`,`seq_item`) distintos;
`fct_mensalidades` e `fct_carteira_mensal` 93.634 = (`id_beneficiario`,`competencia_sk`) distintos; `agg` sem chave
repetida); 0 violações de *point-in-time* e 0 itens com plano diferente da versão SCD 2; soma do agregado = soma dos
fatos. Nenhum teste foi removido ou enfraquecido: todas as categorias aumentaram ou ficaram iguais, os testes
singulares antigos não foram tocados e a faixa da sinistralidade mensal continua 40–130% com `error`.

### 6.3 Novos achados

#### RV15 (Importante) — Link para os prompts dos agentes aponta para fora do repositório

- **Arquivo**: `README.md`, linha 298 (`[../equipe-de-agentes.md](../equipe-de-agentes.md)`).
- **Problema**: o arquivo fica em `portfolio/`, fora da pasta do projeto. No clone (raiz = `dw-plano-saude`, 125
  arquivos versionáveis) ele não existe. No GitHub, o link dá 404 justamente na seção de transparência sobre o uso de IA.
- **Correção esperada**: copiar o arquivo para `docs/equipe-de-agentes.md` e apontar o link para ele, ou tirar o link.

#### RV16 (Sugestão) — Três frases do README que um leitor do setor vai ler errado

- **Arquivo**: `README.md`, destaques e tabela das 12 perguntas.
- **Problema e correção esperada**:
  - "a mensalidade, **limitada pela RN 63**, é 6,1 vezes maior": quem conhece a RN 63 lê "6,1× passa do teto de 6×".
    Por plano a razão é 5,9×; os 6,1× vêm da receita per capita, que mistura planos. Sugestão: "a receita per capita é
    6,1× maior (o preço de tabela de cada plano respeita o teto de 6× da RN 63; a diferença vem do mix de planos)";
  - Q06, "o **item mais caro** é a consulta de pronto-socorro adulto": é o procedimento com a **maior despesa total**,
    e não o de maior preço unitário. Sugestão: "o procedimento que mais pesa na despesa";
  - Q02, "a internação é 29,5%…": a coluna inclui honorários. Sugestão: "internação (com honorários)".

#### RV17 (Sugestão) — Q04: "entradas − saídas" não bate com a "variação líquida" da mesma linha

- **Arquivo**: `analyses/q04_evolucao_carteira.sql`; tabela Q04 em `docs/resultados.md`.
- **Problema**: em jan/2025, 59 − 35 = 24, mas a variação é +15. Não é erro: a saída é contada no último mês de
  cobertura, então vale `ativos(m) = ativos(m−1) + entradas(m) − saídas(m−1)`. Conferi essa identidade nos 12 meses
  de 2025 e ela fecha em todos. Mesmo assim, quem olha a tabela vai achar que a conta não fecha.
- **Correção esperada**: uma linha no comentário da análise e na leitura (ou no cabeçalho da Q04 em
  `docs/resultados.md`): "saída = último mês com cobertura; a variação de m é entradas de m − saídas de m−1".

#### RV18 (Sugestão) — Garantir que a frase sobre o papel do autor seja literalmente verdadeira

- **Arquivo**: `README.md`, "Como o projeto foi construído".
- **Problema**: o texto diz que o autor "definiu o objetivo, a stack e **aprovou as decisões**". Nesta rodada, as
  aprovações registradas (por exemplo, o desvio 21) são do agente gerente. Numa entrevista, o recrutador vai perguntar
  exatamente isso.
- **Correção esperada**: o autor revisa e aprova a versão publicada antes de subir o repositório. Se não for assim,
  ajustar a frase ao que ele de fato fez.

**Observação sem achado**: 10 colonoscopias em crianças de 2 a 10 anos e alguns exames de laboratório de adulto em
menores de 1 ano. São raros, mas clinicamente possíveis; não são incompatibilidades.

### 6.4 Leitura como recrutador

O README agora funciona numa leitura de 2 minutos. A abertura diz o que é, com que stack e com um comando. Os
destaques trazem 7 números e 3 achados logo no começo, e a tabela das 12 perguntas responde cada uma em uma frase,
com link para a evidência. Tudo o que conferi nos destaques, na tabela das perguntas, na tabela de qualidade (E01–E20 =
manifesto) e nos números da execução bate com os dados. O aviso de dados fictícios aparece no topo e no fim, e o uso
de agentes de IA está declarado. Os únicos pontos que um leitor atento pegaria são os de RV15–RV18.

### 6.5 Veredito final

**APROVADO.**

Os dois bloqueantes (RV01 e RV02) e os quatro importantes da primeira revisão estão resolvidos, com evidência
independente, e não houve regressão. RV15 é uma correção de um minuto, que recomendo fazer **antes de publicar** o
repositório. RV16–RV18 são ajustes de texto e não impedem a aprovação.
