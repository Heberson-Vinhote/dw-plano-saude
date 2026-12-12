-- Sanidade (aviso): em plano × mês com pelo menos 100 vidas, a sinistralidade fica entre 0 e 300%.
-- Severidade warn: carteiras pequenas oscilam muito com uma única internação.
{{ config(severity = 'warn') }}

with plano_mes as (
    select
        competencia,
        cod_plano,
        sum(qtd_vidas) as vidas,
        sum(despesa_assistencial) / nullif(sum(receita_emitida), 0) as sinistralidade
    from {{ ref('agg_sinistralidade_mensal') }}
    group by competencia, cod_plano
)

select
    competencia,
    cod_plano,
    vidas,
    sinistralidade
from plano_mes
where vidas >= 100
    and (sinistralidade < 0 or sinistralidade > 3)
