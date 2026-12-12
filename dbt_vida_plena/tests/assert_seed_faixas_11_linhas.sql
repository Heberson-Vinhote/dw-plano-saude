-- Seed de faixas: as 10 faixas da RN 63 mais o membro NAO_INFORMADA (código 0).
with resumo as (
    select
        count(*) as qtd_linhas,
        count(*) filter (where codigo_faixa = 0) as qtd_nao_informada
    from {{ ref('seed_faixas_etarias_rn63') }}
)

select
    qtd_linhas,
    qtd_nao_informada
from resumo
where qtd_linhas <> 11
    or qtd_nao_informada <> 1
