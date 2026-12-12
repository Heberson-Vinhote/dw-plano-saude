{#- Procedimentos TUSS fictícios (SCD tipo 1) + membro desconhecido '-1'. -#}
with procedimentos as (
    select * from {{ ref('stg_origem__procedimentos') }}
),

conhecidos as (
    select
        {{ gerar_sk(['cod_tuss']) }} as procedimento_sk,
        cod_tuss,
        descricao,
        grupo,
        subgrupo,
        valor_referencia
    from procedimentos
),

desconhecido as (
    select
        '-1' as procedimento_sk,
        '-1' as cod_tuss,
        'Não informado' as descricao,
        'NAO_INFORMADO' as grupo,
        'NAO_INFORMADO' as subgrupo,
        cast(null as decimal(14, 2)) as valor_referencia
),

unido as (
    select * from conhecidos
    union all
    select * from desconhecido
),

final as (
    select
        procedimento_sk,
        cod_tuss,
        descricao,
        grupo,
        subgrupo,
        valor_referencia
    from unido
)

select * from final
