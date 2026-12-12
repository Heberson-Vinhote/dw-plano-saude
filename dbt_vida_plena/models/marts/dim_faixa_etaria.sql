{#- Faixas etárias da RN 63 (tipo 0, vem do seed) + faixa 0 = NAO_INFORMADA. -#}
with faixas as (
    select * from {{ ref('seed_faixas_etarias_rn63') }}
),

final as (
    select
        {{ gerar_sk(['codigo_faixa']) }} as faixa_etaria_sk,
        codigo_faixa,
        descricao,
        idade_min,
        idade_max,
        ordem
    from faixas
)

select * from final
