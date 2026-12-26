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
