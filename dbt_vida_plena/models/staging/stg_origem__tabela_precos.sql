with importacao as (
    select * from {{ source('origem', 'tabela_precos') }}
),

transformacao as (
    select
        upper(trim(cod_plano)) as cod_plano,
        try_cast(faixa_etaria as integer) as codigo_faixa,
        try_cast(vigencia_inicio as date) as vigencia_inicio,
        try_cast(vigencia_fim as date) as vigencia_fim,
        try_cast(valor_mensalidade as decimal(14, 2)) as valor_mensalidade
    from importacao
),

final as (
    select
        cod_plano,
        codigo_faixa,
        vigencia_inicio,
        vigencia_fim,
        valor_mensalidade
    from transformacao
)

select * from final
