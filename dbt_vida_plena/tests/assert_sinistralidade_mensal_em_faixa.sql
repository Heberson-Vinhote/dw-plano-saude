-- Sanidade de negócio: a sinistralidade da operadora em cada mês fica entre 40% e 130%.
{{ config(severity = 'error') }}

with mensal as (
    select
        competencia,
        sum(despesa_assistencial) / nullif(sum(receita_emitida), 0) as sinistralidade
    from {{ ref('agg_sinistralidade_mensal') }}
    group by competencia
)

select
    competencia,
    sinistralidade
from mensal
where sinistralidade is null
    or sinistralidade < 0.40
    or sinistralidade > 1.30
