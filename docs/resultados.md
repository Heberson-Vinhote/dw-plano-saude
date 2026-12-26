# Resultados das 12 perguntas de negócio

> Arquivo **gerado** por `scripts/responder_perguntas.py` a partir das consultas em `dbt_vida_plena/analyses/` (SQL compilado pelo dbt) executadas no DuckDB. Não edite à mão.
> Dados 100% fictícios (seed 42, data de corte 31/01/2026). A leitura de negócio de cada resposta está no [README](../README.md#as-12-perguntas-respondidas).

<a id="q01"></a>

## Q01. Qual a sinistralidade mensal da operadora e de cada plano em 2024 e 2025?

| cod_plano | sinistralidade_2024_pct | sinistralidade_2025_pct | menor_mes_2025_pct | maior_mes_2025_pct | receita_2025 | despesa_2025 |
|---|---:|---:|---:|---:|---:|---:|
| OPERADORA | 78,4 | 74,8 | 62,2 | 85,0 | 25.335.670,01 | 18.940.600,49 |
| VPA01 | 79,4 | 84,5 | 61,0 | 117,0 | 2.069.801,96 | 1.748.140,19 |
| VPA02 | 79,9 | 68,5 | 31,1 | 118,5 | 2.072.550,25 | 1.419.139,17 |
| VPE01 | 89,3 | 87,9 | 70,4 | 107,3 | 6.414.804,15 | 5.637.930,95 |
| VPE02 | 82,8 | 73,2 | 57,1 | 86,1 | 4.908.543,87 | 3.595.190,98 |
| VPE03 | 56,4 | 55,0 | 41,1 | 72,7 | 3.586.987,71 | 1.973.114,79 |
| VPI01 | 86,1 | 71,4 | 51,0 | 95,8 | 1.360.374,21 | 971.686,93 |
| VPI02 | 76,0 | 79,5 | 51,1 | 114,5 | 2.773.016,00 | 2.204.976,12 |
| VPI03 | 68,3 | 64,7 | 32,3 | 102,3 | 2.149.591,86 | 1.390.421,36 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q01_sinistralidade_mensal.sql</code>)</summary>

```sql
-- Q01. Qual a sinistralidade mensal da operadora e de cada plano em 2024 e 2025?
-- Sinistralidade = Σ despesa assistencial ÷ Σ receita emitida (recalculada a partir das somas).
-- Uma linha por plano + a operadora; também mostra o pior e o melhor mês de 2025.
with base as (
    select
        cod_plano,
        competencia,
        cast(left(competencia, 4) as integer) as ano,
        sum(receita_emitida) as receita,
        sum(despesa_assistencial) as despesa
    from {{ ref('agg_sinistralidade_mensal') }}
    group by cod_plano, competencia
),

com_total as (
    select cod_plano, competencia, ano, receita, despesa from base
    union all
    select 'OPERADORA' as cod_plano, competencia, ano, sum(receita), sum(despesa)
    from base
    group by competencia, ano
),

mensal as (
    select
        cod_plano,
        competencia,
        ano,
        receita,
        despesa,
        despesa / nullif(receita, 0) as sinistralidade
    from com_total
)

select
    cod_plano,
    round(100 * sum(despesa) filter (where ano = 2024) / sum(receita) filter (where ano = 2024), 1) as sinistralidade_2024_pct,
    round(100 * sum(despesa) filter (where ano = 2025) / sum(receita) filter (where ano = 2025), 1) as sinistralidade_2025_pct,
    round(100 * min(sinistralidade) filter (where ano = 2025), 1) as menor_mes_2025_pct,
    round(100 * max(sinistralidade) filter (where ano = 2025), 1) as maior_mes_2025_pct,
    round(sum(receita) filter (where ano = 2025), 2) as receita_2025,
    round(sum(despesa) filter (where ano = 2025), 2) as despesa_2025
from mensal
group by cod_plano
order by cod_plano = 'OPERADORA' desc, cod_plano
```

</details>

<a id="q02"></a>

## Q02. Como a sinistralidade varia entre as 10 faixas etárias da RN 63 em 2025?

| faixa_etaria | vidas_mes | receita | despesa | sinistralidade_pct | receita_per_capita_mes | custo_per_capita_mes | pct_despesa_internacao |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 a 18 | 8.486 | 2.012.866,20 | 1.396.416,19 | 69,4 | 237,20 | 164,56 | 29,5 |
| 19 a 23 | 1.728 | 461.559,09 | 309.542,99 | 67,1 | 267,11 | 179,13 | 43,6 |
| 24 a 28 | 3.208 | 1.001.712,26 | 694.922,62 | 69,4 | 312,25 | 216,62 | 33,9 |
| 29 a 33 | 5.213 | 1.774.797,66 | 1.207.053,09 | 68,0 | 340,46 | 231,55 | 31,1 |
| 34 a 38 | 6.557 | 2.490.167,25 | 1.786.802,60 | 71,8 | 379,77 | 272,50 | 35,1 |
| 39 a 43 | 5.871 | 2.681.389,65 | 2.103.068,53 | 78,4 | 456,72 | 358,21 | 38,1 |
| 44 a 48 | 4.730 | 2.725.591,03 | 1.985.562,46 | 72,8 | 576,23 | 419,78 | 31,4 |
| 49 a 53 | 4.102 | 2.954.537,38 | 2.307.694,63 | 78,1 | 720,27 | 562,58 | 37,4 |
| 54 a 58 | 3.136 | 2.833.967,62 | 2.079.918,13 | 73,4 | 903,69 | 663,24 | 36,1 |
| 59 ou mais | 4.414 | 6.343.843,54 | 5.046.399,99 | 79,5 | 1.437,21 | 1.143,27 | 41,6 |
| NAO_INFORMADA | 82 | 55.238,33 | 23.219,26 | 42,0 | 673,64 | 283,16 | 0,0 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q02_sinistralidade_faixa_etaria.sql</code>)</summary>

```sql
-- Q02. Como a sinistralidade varia entre as 10 faixas etárias da RN 63 em 2025?
-- A faixa é calculada pela idade na data de cada evento (atendimento; último dia da competência).
-- Para explicar a variação: receita e custo per capita (o preço segue a RN 63, o custo segue a idade)
-- e a parte da despesa que vem de internação (guias de internação e honorários).
-- Faixa com itens e sem internação mostra 0,0 (não "—"): o filtro sobre zero linhas daria NULL, daí o coalesce.
with faixas as (
    select
        a.faixa_etaria_sk,
        sum(a.qtd_vidas) as vidas_mes,
        sum(a.receita_emitida) as receita,
        sum(a.despesa_assistencial) as despesa
    from {{ ref('agg_sinistralidade_mensal') }} as a
    where a.competencia between '2025-01' and '2025-12'
    group by a.faixa_etaria_sk
),

internacao as (
    select
        faixa_etaria_sk,
        coalesce(sum(valor_aprovado) filter (where tipo_guia in ('INTERNACAO', 'HONORARIO')), 0) as despesa_internacao,
        sum(valor_aprovado) as despesa_itens
    from {{ ref('fct_utilizacao') }}
    where data_atendimento_sk between 20250101 and 20251231
    group by faixa_etaria_sk
)

select
    f.descricao as faixa_etaria,
    x.vidas_mes,
    round(x.receita, 2) as receita,
    round(x.despesa, 2) as despesa,
    round(100 * x.despesa / nullif(x.receita, 0), 1) as sinistralidade_pct,
    round(x.receita / nullif(x.vidas_mes, 0), 2) as receita_per_capita_mes,
    round(x.despesa / nullif(x.vidas_mes, 0), 2) as custo_per_capita_mes,
    round(100 * i.despesa_internacao / nullif(i.despesa_itens, 0), 1) as pct_despesa_internacao
from faixas as x
inner join {{ ref('dim_faixa_etaria') }} as f
    on x.faixa_etaria_sk = f.faixa_etaria_sk
left join internacao as i
    on x.faixa_etaria_sk = i.faixa_etaria_sk
order by f.ordem
```

</details>

<a id="q03"></a>

## Q03. Qual o custo per capita mensal por plano e por tipo de contratação (2024–2025)?

| tipo_contratacao | cod_plano | vidas_mes | despesa | custo_per_capita_mes |
|---|---|---:|---:|---:|
| COLETIVO_ADESAO | VPA01 | 6.730 | 3.195.048,27 | 474,75 |
| COLETIVO_ADESAO | VPA02 | 5.041 | 2.896.815,11 | 574,65 |
| COLETIVO_ADESAO | (subtotal) | 11.771 | 6.091.863,38 | 517,53 |
| COLETIVO_EMPRESARIAL | VPE01 | 33.539 | 10.703.816,95 | 319,15 |
| COLETIVO_EMPRESARIAL | VPE02 | 19.483 | 7.041.041,86 | 361,39 |
| COLETIVO_EMPRESARIAL | VPE03 | 10.613 | 3.726.923,30 | 351,17 |
| COLETIVO_EMPRESARIAL | (subtotal) | 63.635 | 21.471.782,11 | 337,42 |
| INDIVIDUAL | VPI01 | 6.354 | 1.968.795,73 | 309,85 |
| INDIVIDUAL | VPI02 | 7.691 | 4.033.753,07 | 524,48 |
| INDIVIDUAL | VPI03 | 4.183 | 2.709.840,94 | 647,82 |
| INDIVIDUAL | (subtotal) | 18.228 | 8.712.389,74 | 477,97 |
| TOTAL | (subtotal) | 93.634 | 36.276.035,23 | 387,42 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q03_custo_per_capita.sql</code>)</summary>

```sql
-- Q03. Qual o custo per capita mensal por plano e por tipo de contratação (2024–2025)?
-- Per capita = Σ despesa assistencial ÷ Σ vidas-mês (linhas da fct_carteira_mensal).
with vidas as (
    select
        plano_sk,
        sum(qtd_vidas) as vidas_mes
    from {{ ref('fct_carteira_mensal') }}
    group by plano_sk
),

despesa as (
    select
        plano_sk,
        sum(valor_aprovado) as despesa
    from {{ ref('fct_utilizacao') }}
    group by plano_sk
),

por_plano as (
    select
        p.tipo_contratacao,
        p.cod_plano,
        p.segmentacao,
        coalesce(v.vidas_mes, 0) as vidas_mes,
        coalesce(d.despesa, 0) as despesa
    from {{ ref('dim_plano') }} as p
    left join vidas as v
        on p.plano_sk = v.plano_sk
    left join despesa as d
        on p.plano_sk = d.plano_sk
)

select
    coalesce(tipo_contratacao, 'TOTAL') as tipo_contratacao,
    coalesce(cod_plano, '(subtotal)') as cod_plano,
    sum(vidas_mes) as vidas_mes,
    round(sum(despesa), 2) as despesa,
    round(sum(despesa) / nullif(sum(vidas_mes), 0), 2) as custo_per_capita_mes
from por_plano
group by grouping sets ((tipo_contratacao, cod_plano), (tipo_contratacao), ())
order by tipo_contratacao is null, tipo_contratacao, cod_plano is null, cod_plano
```

</details>

<a id="q04"></a>

## Q04. Como evoluiu a carteira ativa mês a mês (entradas, saídas, churn)?

| competencia | ativos | entradas | saidas | variacao_liquida | churn_pct |
|---|---:|---:|---:|---:|---:|
| 2025-01 | 3.850 | 59 | 44 | 15 | 1,15 |
| 2025-02 | 3.864 | 49 | 35 | 14 | 0,91 |
| 2025-03 | 3.888 | 72 | 48 | 24 | 1,24 |
| 2025-04 | 3.923 | 64 | 29 | 35 | 0,75 |
| 2025-05 | 3.931 | 59 | 51 | 8 | 1,30 |
| 2025-06 | 3.942 | 46 | 35 | 11 | 0,89 |
| 2025-07 | 3.955 | 59 | 46 | 13 | 1,17 |
| 2025-08 | 3.995 | 83 | 43 | 40 | 1,09 |
| 2025-09 | 4.005 | 59 | 49 | 10 | 1,23 |
| 2025-10 | 4.039 | 77 | 43 | 34 | 1,07 |
| 2025-11 | 4.067 | 68 | 40 | 28 | 0,99 |
| 2025-12 | 4.068 | 52 | 51 | 1 | 1,25 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q04_evolucao_carteira.sql</code>)</summary>

```sql
-- Q04. Como evoluiu a carteira ativa mês a mês (entradas, saídas, churn)?
-- Saídas de m = quem estava ativo em m−1 e não está mais em m; por isso variacao_liquida = entradas − saidas.
-- churn = saídas do mês ÷ ativos do mês anterior. Mostra 2025 (jan/2025 usa dez/2024 como mês anterior).
with mensal as (
    select
        t.ano_mes as competencia,
        sum(c.qtd_vidas) as ativos,
        count(*) filter (where c.fl_entrada) as entradas,
        count(*) filter (where c.fl_saida) as ultimo_mes_ativo
    from {{ ref('fct_carteira_mensal') }} as c
    inner join {{ ref('dim_tempo') }} as t
        on c.competencia_sk = t.data_sk
    group by t.ano_mes
),

com_mes_anterior as (
    select
        competencia,
        ativos,
        entradas,
        lag(ultimo_mes_ativo) over (order by competencia) as saidas,
        lag(ativos) over (order by competencia) as ativos_mes_anterior
    from mensal
)

select
    competencia,
    ativos,
    entradas,
    saidas,
    ativos - ativos_mes_anterior as variacao_liquida,
    round(100.0 * saidas / nullif(ativos_mes_anterior, 0), 2) as churn_pct
from com_mes_anterior
where competencia >= '2025-01'
order by competencia
```

</details>

<a id="q05"></a>

## Q05. Quais prestadores têm a maior taxa de glosa (com volume relevante)?

| id_prestador | nome | tipo_prestador | qtd_guias | valor_apresentado | valor_glosado | taxa_glosa_pct |
|---|---|---|---:|---:|---:|---:|
| P00097 | Clínica Correia Vida | CLINICA | 186 | 138.528,09 | 33.712,42 | 24,34 |
| P00074 | Clínica Borges Saúde | CLINICA | 709 | 381.211,50 | 85.244,54 | 22,36 |
| P00053 | Clínica Siqueira Vida | CLINICA | 228 | 90.094,33 | 20.100,29 | 22,31 |
| P00075 | Clínica Rezende Vida | CLINICA | 210 | 96.878,93 | 20.490,62 | 21,15 |
| P00052 | Clínica Macedo Norte | CLINICA | 195 | 93.600,63 | 18.472,19 | 19,74 |
| P00089 | Clínica Barros | CLINICA | 180 | 101.053,40 | 18.015,80 | 17,83 |
| P00034 | Clínica Vargas Vida | CLINICA | 222 | 119.762,51 | 21.338,18 | 17,82 |
| P00081 | Clínica Vieira Vida | CLINICA | 211 | 105.972,57 | 16.788,86 | 15,84 |
| P00001 | Hospital Casa Grande Vida | HOSPITAL | 51 | 656.238,44 | 103.612,49 | 15,79 |
| P00130 | Laboratório Sampaio Central | LABORATORIO | 787 | 166.794,29 | 24.220,35 | 14,52 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q05_glosa_prestadores.sql</code>)</summary>

```sql
-- Q05. Quais prestadores têm a maior taxa de glosa (com volume relevante)?
-- Taxa de glosa = Σ glosado ÷ Σ apresentado; só prestadores com ≥ R$ 50 mil apresentados no período.
-- O membro desconhecido ('-1') fica de fora: não é um prestador real.
select
    p.id_prestador,
    p.nome,
    p.tipo_prestador,
    count(distinct u.numero_guia) as qtd_guias,
    round(sum(u.valor_apresentado), 2) as valor_apresentado,
    round(sum(u.valor_glosado), 2) as valor_glosado,
    round(100 * sum(u.valor_glosado) / sum(u.valor_apresentado), 2) as taxa_glosa_pct
from {{ ref('fct_utilizacao') }} as u
inner join {{ ref('dim_prestador') }} as p
    on u.prestador_sk = p.prestador_sk
where p.id_prestador <> '-1'
group by p.id_prestador, p.nome, p.tipo_prestador
having sum(u.valor_apresentado) >= 50000
order by taxa_glosa_pct desc, valor_glosado desc, id_prestador
limit 10
```

</details>

<a id="q06"></a>

## Q06. Quais os 10 procedimentos e os grupos TUSS de maior custo? Quanto a internação representa do total?

| nivel | item | grupo | valor_aprovado | pct_despesa_total |
|---|---|---|---:|---:|
| GRUPO | EXAME | EXAME | 12.873.638,23 | 35,49 |
| GRUPO | INTERNACAO | INTERNACAO | 8.685.300,82 | 23,94 |
| GRUPO | TERAPIA | TERAPIA | 5.213.138,49 | 14,37 |
| GRUPO | CONSULTA | CONSULTA | 5.103.179,53 | 14,07 |
| GRUPO | CIRURGIA | CIRURGIA | 4.361.202,57 | 12,02 |
| PROCEDIMENTO | 15297024 Consulta em pronto-socorro - adulto | CONSULTA | 909.040,34 | 2,51 |
| PROCEDIMENTO | 64262908 Diária de apartamento luxo | INTERNACAO | 775.440,38 | 2,14 |
| PROCEDIMENTO | 66292514 Diária de apartamento standard | INTERNACAO | 734.419,08 | 2,02 |
| PROCEDIMENTO | 19661876 Consulta em consultório - ginecologia | CONSULTA | 585.666,53 | 1,61 |
| PROCEDIMENTO | 60938227 Medicamentos hospitalares (analgésicos) | INTERNACAO | 574.140,28 | 1,58 |
| PROCEDIMENTO | 62022334 Soluções e soros | INTERNACAO | 558.680,11 | 1,54 |
| PROCEDIMENTO | 49367565 Tomografia de tórax | EXAME | 538.767,36 | 1,49 |
| PROCEDIMENTO | 44619177 Colonoscopia | EXAME | 518.128,84 | 1,43 |
| PROCEDIMENTO | 44205984 Ressonância magnética de coluna | EXAME | 480.301,14 | 1,32 |
| PROCEDIMENTO | 65426605 Diária de enfermaria (3 ou mais leitos) | INTERNACAO | 470.050,41 | 1,30 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q06_procedimentos_maior_custo.sql</code>)</summary>

```sql
-- Q06. Quais os 10 procedimentos e os grupos TUSS de maior custo? Quanto a internação representa do total?
-- Custo = Σ valor aprovado (2024–2025). As primeiras linhas são os grupos TUSS do catálogo (hoje 5); as 10
-- seguintes, os procedimentos. Premissa: o catálogo tem 5 grupos reais, então a tabela cabe nas 15 linhas.
-- Grupos e procedimentos excluem o membro desconhecido (-1, TUSS inexistente, E15): os grupos somam um pouco
-- menos de 100% da despesa total, e o resto é desses itens sinalizados.
with itens as (
    select
        pr.cod_tuss,
        pr.descricao,
        pr.grupo,
        u.valor_aprovado
    from {{ ref('fct_utilizacao') }} as u
    inner join {{ ref('dim_procedimento') }} as pr
        on u.procedimento_sk = pr.procedimento_sk
),

total as (
    select sum(valor_aprovado) as despesa_total from itens
),

grupos as (
    select
        'GRUPO' as nivel,
        grupo as item,
        grupo,
        sum(valor_aprovado) as valor_aprovado
    from itens
    where cod_tuss <> '-1'
    group by grupo
),

procedimentos as (
    select
        'PROCEDIMENTO' as nivel,
        cod_tuss || ' ' || descricao as item,
        grupo,
        sum(valor_aprovado) as valor_aprovado
    from itens
    where cod_tuss <> '-1'
    group by cod_tuss, descricao, grupo
    order by valor_aprovado desc, cod_tuss
    limit 10
),

unido as (
    select nivel, item, grupo, valor_aprovado from grupos
    union all
    select nivel, item, grupo, valor_aprovado from procedimentos
)

select
    u.nivel,
    u.item,
    u.grupo,
    round(u.valor_aprovado, 2) as valor_aprovado,
    round(100 * u.valor_aprovado / t.despesa_total, 2) as pct_despesa_total
from unido as u
cross join total as t
order by u.nivel, u.valor_aprovado desc, u.item
```

</details>

<a id="q07"></a>

## Q07. Quanto a carteira utiliza o plano?

| ano | tipo_contratacao | vidas_ano | consultas_por_beneficiario_ano | exames_por_consulta | pct_beneficiarios_com_guia |
|---:|---|---:|---:|---:|---:|
| 2024 | COLETIVO_ADESAO | 489,5 | 4,13 | 3,98 | 97,8 |
| 2024 | COLETIVO_EMPRESARIAL | 2.606,9 | 3,77 | 3,52 | 96,9 |
| 2024 | INDIVIDUAL | 745,8 | 4,67 | 3,78 | 97,1 |
| 2024 | TOTAL | 3.842,3 | 3,99 | 3,64 | 97,1 |
| 2025 | COLETIVO_ADESAO | 491,4 | 4,44 | 4,01 | 98,0 |
| 2025 | COLETIVO_EMPRESARIAL | 2.696,0 | 3,73 | 3,65 | 96,9 |
| 2025 | INDIVIDUAL | 773,2 | 4,60 | 3,86 | 96,8 |
| 2025 | TOTAL | 3.960,6 | 3,99 | 3,74 | 97,0 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q07_utilizacao_carteira.sql</code>)</summary>

```sql
-- Q07. Quanto a carteira utiliza o plano?
-- Consultas por beneficiário-ano = consultas ÷ (vidas-mês ÷ 12); exames por consulta = Σ quantidade de
-- exames ÷ consultas; % de beneficiários ativos no ano com ao menos 1 guia dentro da vigência.
with carteira as (
    select
        cast(floor(c.competencia_sk / 10000) as integer) as ano,
        p.tipo_contratacao,
        c.id_beneficiario,
        c.qtd_vidas
    from {{ ref('fct_carteira_mensal') }} as c
    inner join {{ ref('dim_plano') }} as p
        on c.plano_sk = p.plano_sk
),

exposicao as (
    select
        ano,
        tipo_contratacao,
        sum(qtd_vidas) / 12.0 as vidas_ano,
        count(distinct id_beneficiario) as beneficiarios_no_ano
    from carteira
    group by ano, tipo_contratacao
),

uso as (
    select
        cast(floor(u.data_atendimento_sk / 10000) as integer) as ano,
        p.tipo_contratacao,
        sum(u.quantidade) filter (where pr.grupo = 'CONSULTA') as consultas,
        sum(u.quantidade) filter (where pr.grupo = 'EXAME') as exames,
        count(distinct u.id_beneficiario) filter (where not u.fl_atendimento_fora_vigencia) as beneficiarios_com_guia
    from {{ ref('fct_utilizacao') }} as u
    inner join {{ ref('dim_plano') }} as p
        on u.plano_sk = p.plano_sk
    inner join {{ ref('dim_procedimento') }} as pr
        on u.procedimento_sk = pr.procedimento_sk
    group by 1, 2
),

juntos as (
    select
        e.ano,
        e.tipo_contratacao,
        e.vidas_ano,
        e.beneficiarios_no_ano,
        u.consultas,
        u.exames,
        u.beneficiarios_com_guia
    from exposicao as e
    left join uso as u
        on e.ano = u.ano
        and e.tipo_contratacao = u.tipo_contratacao
)

select
    ano,
    coalesce(tipo_contratacao, 'TOTAL') as tipo_contratacao,
    round(sum(vidas_ano), 1) as vidas_ano,
    round(sum(consultas) / sum(vidas_ano), 2) as consultas_por_beneficiario_ano,
    round(sum(exames) / sum(consultas), 2) as exames_por_consulta,
    round(100.0 * sum(beneficiarios_com_guia) / sum(beneficiarios_no_ano), 1) as pct_beneficiarios_com_guia
from juntos
group by grouping sets ((ano, tipo_contratacao), (ano))
order by ano, tipo_contratacao is null, tipo_contratacao
```

</details>

<a id="q08"></a>

## Q08. Qual a taxa de inadimplência por competência e tipo de contratação?

| trimestre | individual_pct | coletivo_empresarial_pct | coletivo_adesao_pct | operadora_pct | valor_inadimplente |
|---|---:|---:|---:|---:|---:|
| 2024-T1 | 3,73 | 4,91 | 4,77 | 4,60 | 237.635,58 |
| 2024-T2 | 5,19 | 5,27 | 3,90 | 5,02 | 277.879,11 |
| 2024-T3 | 5,15 | 5,39 | 5,44 | 5,34 | 301.741,83 |
| 2024-T4 | 5,32 | 5,32 | 4,72 | 5,22 | 300.386,85 |
| 2025-T1 | 4,37 | 4,82 | 4,34 | 4,63 | 269.735,27 |
| 2025-T2 | 5,47 | 4,94 | 4,43 | 4,99 | 312.161,95 |
| 2025-T3 | 5,05 | 4,92 | 5,34 | 5,02 | 329.156,55 |
| 2025-T4 | 5,14 | 5,27 | 3,60 | 4,97 | 332.921,14 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q08_inadimplencia.sql</code>)</summary>

```sql
-- Q08. Qual a taxa de inadimplência por competência e tipo de contratação?
-- Taxa = Σ valor em aberto das mensalidades inadimplentes (R09) ÷ Σ valor emitido, na data de corte.
-- Competências agrupadas por trimestre para caber em uma tabela; um tipo de contratação por coluna.
with base as (
    select
        t.ano || '-T' || t.trimestre as trimestre,
        c.tipo_contratacao,
        m.valor_emitido,
        case when m.fl_inadimplente then m.valor_em_aberto else 0 end as valor_inadimplente
    from {{ ref('fct_mensalidades') }} as m
    inner join {{ ref('dim_tempo') }} as t
        on m.competencia_sk = t.data_sk
    inner join {{ ref('dim_plano') }} as c
        on m.plano_sk = c.plano_sk
)

select
    trimestre,
    round(100 * sum(valor_inadimplente) filter (where tipo_contratacao = 'INDIVIDUAL')
        / sum(valor_emitido) filter (where tipo_contratacao = 'INDIVIDUAL'), 2) as individual_pct,
    round(100 * sum(valor_inadimplente) filter (where tipo_contratacao = 'COLETIVO_EMPRESARIAL')
        / sum(valor_emitido) filter (where tipo_contratacao = 'COLETIVO_EMPRESARIAL'), 2) as coletivo_empresarial_pct,
    round(100 * sum(valor_inadimplente) filter (where tipo_contratacao = 'COLETIVO_ADESAO')
        / sum(valor_emitido) filter (where tipo_contratacao = 'COLETIVO_ADESAO'), 2) as coletivo_adesao_pct,
    round(100 * sum(valor_inadimplente) / sum(valor_emitido), 2) as operadora_pct,
    round(sum(valor_inadimplente), 2) as valor_inadimplente
from base
group by trimestre
order by trimestre
```

</details>

<a id="q09"></a>

## Q09. Quão concentrado é o custo assistencial (Pareto)?

| recorte | qtd_beneficiarios | despesa | pct_despesa_2025 |
|---|---:|---:|---:|
| Top 1% | 46 | 1.928.024,73 | 10,18 |
| Top 5% | 227 | 6.499.860,09 | 34,32 |
| Top 10% | 454 | 9.670.929,51 | 51,06 |
| Top 20% | 908 | 12.901.188,57 | 68,11 |
| Top 50% | 2.269 | 17.008.386,23 | 89,80 |
| Todos os ativos | 4.538 | 18.938.830,17 | 99,99 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q09_concentracao_custo.sql</code>)</summary>

```sql
-- Q09. Quão concentrado é o custo assistencial (Pareto)?
-- % da despesa de 2025 nos top 1%, 5%, 10% e 20% beneficiários (todos os ativos em 2025, inclusive quem não usou).
-- O denominador é a despesa total de 2025 (a mesma da Q01). A linha "Todos os ativos" fica um pouco abaixo de
-- 100% porque há atendimentos de 2025 de quem não esteve ativo em nenhum mês de 2025 (fora da vigência, E07/E08).
with ativos as (
    select distinct id_beneficiario
    from {{ ref('fct_carteira_mensal') }}
    where competencia_sk between 20250101 and 20251231
),

despesa as (
    select
        id_beneficiario,
        sum(valor_aprovado) as despesa
    from {{ ref('fct_utilizacao') }}
    where data_atendimento_sk between 20250101 and 20251231
    group by id_beneficiario
),

despesa_total_2025 as (
    select sum(despesa) as despesa_total from despesa
),

ranqueado as (
    select
        a.id_beneficiario,
        coalesce(d.despesa, 0) as despesa,
        row_number() over (order by coalesce(d.despesa, 0) desc, a.id_beneficiario) as posicao,
        count(*) over () as total_beneficiarios
    from ativos as a
    left join despesa as d
        on a.id_beneficiario = d.id_beneficiario
),

cortes as (
    select * from (values (1, 'Top 1%'), (5, 'Top 5%'), (10, 'Top 10%'), (20, 'Top 20%'), (50, 'Top 50%'), (100, 'Todos os ativos'))
        as t(percentual, recorte)
)

select
    c.recorte,
    count(*) as qtd_beneficiarios,
    round(sum(r.despesa), 2) as despesa,
    round(100 * sum(r.despesa) / max(t.despesa_total), 2) as pct_despesa_2025
from cortes as c
inner join ranqueado as r
    on r.posicao <= ceil(r.total_beneficiarios * c.percentual / 100.0)
cross join despesa_total_2025 as t
group by c.percentual, c.recorte
order by c.percentual
```

</details>

<a id="q10"></a>

## Q10. Qual o ticket médio por guia e a taxa de internação (2024–2025)?

| tipo_guia | carater_atendimento | qtd_guias | valor_aprovado | ticket_medio | pct_despesa | guias_por_mil_vidas_ano |
|---|---|---:|---:|---:|---:|---:|
| CONSULTA | ELETIVO | 26.654 | 4.074.623,78 | 152,87 | 11,2 | 3.415,9 |
| CONSULTA | URGENCIA | 4.576 | 1.042.427,62 | 227,80 | 2,9 | 586,5 |
| HONORARIO | ELETIVO | 162 | 950.764,13 | 5.868,91 | 2,6 | 20,8 |
| HONORARIO | URGENCIA | 240 | 1.595.101,74 | 6.646,26 | 4,4 | 30,8 |
| INTERNACAO | ELETIVO | 381 | 4.161.522,46 | 10.922,63 | 11,5 | 48,8 |
| INTERNACAO | URGENCIA | 573 | 6.507.577,87 | 11.357,03 | 17,9 | 73,4 |
| SP_SADT | ELETIVO | 33.088 | 16.101.964,81 | 486,64 | 44,4 | 4.240,5 |
| SP_SADT | URGENCIA | 3.639 | 1.842.052,82 | 506,20 | 5,1 | 466,4 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q10_ticket_medio_internacao.sql</code>)</summary>

```sql
-- Q10. Qual o ticket médio por guia e a taxa de internação (2024–2025)?
-- Ticket = Σ aprovado ÷ nº de guias por tipo de guia e caráter; frequência = guias ÷ vidas-ano × 1.000.
-- Nas linhas de INTERNACAO, a frequência é a taxa de internação por 1.000 vidas-ano.
with exposicao as (
    select sum(qtd_vidas) / 12.0 as vidas_ano
    from {{ ref('fct_carteira_mensal') }}
),

guias as (
    select
        tipo_guia,
        carater_atendimento,
        count(distinct numero_guia) as qtd_guias,
        sum(valor_aprovado) as valor_aprovado
    from {{ ref('fct_utilizacao') }}
    group by tipo_guia, carater_atendimento
)

select
    g.tipo_guia,
    g.carater_atendimento,
    g.qtd_guias,
    round(g.valor_aprovado, 2) as valor_aprovado,
    round(g.valor_aprovado / g.qtd_guias, 2) as ticket_medio,
    round(100 * g.valor_aprovado / sum(g.valor_aprovado) over (), 1) as pct_despesa,
    round(1000 * g.qtd_guias / e.vidas_ano, 1) as guias_por_mil_vidas_ano
from guias as g
cross join exposicao as e
order by g.tipo_guia, g.carater_atendimento
```

</details>

<a id="q11"></a>

## Q11. Qual o prazo médio de pagamento aos prestadores por tipo de prestador?

| tipo_prestador | itens_pagos | prazo_medio_dias | prazo_mediano_dias | prazo_maximo_dias | pct_pago_em_ate_30_dias |
|---|---:|---:|---:|---:|---:|
| HOSPITAL | 7.549 | 45,2 | 45 | 60 | 2,7 |
| CLINICA | 18.069 | 30,0 | 30 | 40 | 52,4 |
| CENTRO_DIAGNOSTICO | 14.474 | 29,9 | 30 | 40 | 53,2 |
| NAO_INFORMADO | 135 | 25,9 | 28 | 40 | 71,9 |
| LABORATORIO | 91.014 | 24,9 | 25 | 35 | 76,9 |
| MEDICO | 22.304 | 20,1 | 20 | 40 | 99,6 |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q11_prazo_pagamento.sql</code>)</summary>

```sql
-- Q11. Qual o prazo médio de pagamento aos prestadores por tipo de prestador?
-- Prazo = data de pagamento − data de apresentação, em dias, dos itens pagos.
select
    p.tipo_prestador,
    count(*) as itens_pagos,
    round(avg(u.dias_ate_pagamento), 1) as prazo_medio_dias,
    cast(median(u.dias_ate_pagamento) as integer) as prazo_mediano_dias,
    max(u.dias_ate_pagamento) as prazo_maximo_dias,
    round(100.0 * count(*) filter (where u.dias_ate_pagamento <= 30) / count(*), 1) as pct_pago_em_ate_30_dias
from {{ ref('fct_utilizacao') }} as u
inner join {{ ref('dim_prestador') }} as p
    on u.prestador_sk = p.prestador_sk
where u.status_item = 'PAGO'
group by p.tipo_prestador
order by prazo_medio_dias desc, p.tipo_prestador
```

</details>

<a id="q12"></a>

## Q12. Qual a qualidade dos dados de origem?

| fonte | motivo | qtd | qtd_origem | pct_da_origem | valor_pago_indevido |
|---|---|---:|---:|---:|---:|
| beneficiarios | DEPENDENTE_ORFAO | 5 | 5.181 | 0,097 | — |
| fct_utilizacao | PAGAMENTO_INDEVIDO (guias) | 38 | 70.183 | 0,054 | 90.172,25 |
| guia_itens | GLOSA_MAIOR_QUE_APRESENTADO | 315 | 159.942 | 0,197 | — |
| guia_itens | VALOR_APRESENTADO_INVALIDO | 157 | 159.942 | 0,098 | — |
| guias | DATA_FORA_DO_PERIODO | 104 | 70.183 | 0,148 | — |
| guias | BENEFICIARIO_REJEITADO | 85 | 70.183 | 0,121 | — |
| guias | APRESENTACAO_ANTES_ATENDIMENTO | 69 | 70.183 | 0,098 | — |
| guias | BENEFICIARIO_INEXISTENTE | 69 | 70.183 | 0,098 | — |
| guias | DATA_INVALIDA | 35 | 70.183 | 0,050 | — |
| mensalidades | MENSALIDADE_FORA_VIGENCIA | 240 | 93.994 | 0,255 | — |
| mensalidades | BENEFICIARIO_REJEITADO | 120 | 93.994 | 0,128 | — |
| movimentacoes_plano | BENEFICIARIO_REJEITADO | 5 | 5.538 | 0,090 | — |

<details>
<summary>Consulta SQL (<code>dbt_vida_plena/analyses/q12_qualidade_dados.sql</code>)</summary>

```sql
-- Q12. Qual a qualidade dos dados de origem?
-- % de registros rejeitados por fonte e motivo (sobre as linhas da origem) e
-- número e valor dos pagamentos indevidos (R13/R14) que chegaram a ser pagos.
with linhas_origem as (
    select 'beneficiarios' as fonte, count(*) as qtd_origem from {{ source('origem', 'beneficiarios') }}
    union all
    select 'movimentacoes_plano', count(*) from {{ source('origem', 'movimentacoes_plano') }}
    union all
    select 'guias', count(*) from {{ source('origem', 'guias') }}
    union all
    select 'guia_itens', count(*) from {{ source('origem', 'guia_itens') }}
    union all
    select 'mensalidades', count(*) from {{ source('origem', 'mensalidades') }}
),

rejeitados as (
    select
        fonte,
        motivo,
        count(*) as qtd
    from {{ ref('audit_registros_rejeitados') }}
    group by fonte, motivo
),

indevidos as (
    select
        'fct_utilizacao' as fonte,
        'PAGAMENTO_INDEVIDO (guias)' as motivo,
        count(distinct numero_guia) as qtd,
        sum(valor_pago) as valor
    from {{ ref('fct_utilizacao') }}
    where fl_pagamento_indevido
)

select
    r.fonte,
    r.motivo,
    r.qtd,
    o.qtd_origem,
    round(100.0 * r.qtd / o.qtd_origem, 3) as pct_da_origem,
    cast(null as decimal(14, 2)) as valor_pago_indevido
from rejeitados as r
inner join linhas_origem as o
    on r.fonte = o.fonte
union all
select
    i.fonte,
    i.motivo,
    i.qtd,
    o.qtd_origem,
    round(100.0 * i.qtd / o.qtd_origem, 3),
    round(i.valor, 2)
from indevidos as i
cross join (select qtd_origem from linhas_origem where fonte = 'guias') as o
-- Desempate pelo motivo: sem ele, motivos com a mesma quantidade trocam de ordem entre execuções.
order by 1, 3 desc, 2
```

</details>
