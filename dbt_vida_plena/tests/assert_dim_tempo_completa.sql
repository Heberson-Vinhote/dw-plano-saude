-- dim_tempo: 1.461 dias contínuos (2023 a 2026) e o Natal de 2025 marcado como feriado nacional.
with resumo as (
    select
        count(*) as qtd_dias,
        min(data) as primeira,
        max(data) as ultima,
        count(*) filter (where data = date '2025-12-25' and fl_feriado_nacional) as natal_feriado
    from {{ ref('dim_tempo') }}
)

select
    qtd_dias,
    primeira,
    ultima,
    natal_feriado
from resumo
where qtd_dias <> 1461
    or primeira <> date '2023-01-01'
    or ultima <> date '2026-12-31'
    or natal_feriado <> 1
