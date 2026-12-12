with importacao as (
    select * from {{ source('controle', 'casos_borda_esperados') }}
),

final as (
    select
        trim(caso) as caso,
        trim(fonte) as fonte,
        trim(motivo) as motivo,
        trim(tratamento) as tratamento,
        cast(qtd_esperada as integer) as qtd_esperada
    from importacao
)

select * from final
