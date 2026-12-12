with importacao as (
    select * from {{ source('origem', 'movimentacoes_plano') }}
),

transformacao as (
    select
        upper(trim(id_movimentacao)) as id_movimentacao,
        upper(trim(id_beneficiario)) as id_beneficiario,
        upper(trim(cod_plano)) as cod_plano,
        try_cast(data_inicio_vigencia as date) as data_inicio_vigencia,
        upper(trim(tipo_movimento)) as tipo_movimento
    from importacao
),

final as (
    select
        id_movimentacao,
        id_beneficiario,
        cod_plano,
        data_inicio_vigencia,
        tipo_movimento
    from transformacao
)

select * from final
