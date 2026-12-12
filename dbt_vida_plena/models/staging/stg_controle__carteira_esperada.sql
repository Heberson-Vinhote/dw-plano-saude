with importacao as (
    select * from {{ source('controle', 'controle_carteira_esperada') }}
),

final as (
    select
        trim(competencia) as competencia,
        cast(trim(competencia) || '-01' as date) as data_competencia,
        cast(qtd_ativos_esperados as integer) as qtd_ativos_esperados,
        cast(qtd_entradas_esperadas as integer) as qtd_entradas_esperadas,
        cast(qtd_saidas_esperadas as integer) as qtd_saidas_esperadas
    from importacao
)

select * from final
