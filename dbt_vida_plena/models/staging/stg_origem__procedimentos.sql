with importacao as (
    select * from {{ source('origem', 'procedimentos') }}
),

transformacao as (
    select
        trim(cod_tuss) as cod_tuss,
        trim(descricao) as descricao,
        upper(trim(grupo)) as grupo,
        upper(trim(subgrupo)) as subgrupo,
        try_cast(valor_referencia as decimal(14, 2)) as valor_referencia
    from importacao
),

final as (
    select
        cod_tuss,
        descricao,
        grupo,
        subgrupo,
        valor_referencia
    from transformacao
)

select * from final
