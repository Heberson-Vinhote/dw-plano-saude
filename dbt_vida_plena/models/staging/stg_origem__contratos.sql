with importacao as (
    select * from {{ source('origem', 'contratos') }}
),

transformacao as (
    select
        upper(trim(id_contrato)) as id_contrato,
        upper(trim(tipo_contratacao)) as tipo_contratacao,
        nullif(regexp_replace(cnpj_contratante, '[^0-9]', '', 'g'), '') as cnpj_contratante,
        try_cast(data_inicio as date) as data_inicio,
        try_cast(data_fim as date) as data_fim,
        upper(trim(status)) as status
    from importacao
),

final as (
    select
        id_contrato,
        tipo_contratacao,
        cnpj_contratante,
        data_inicio,
        data_fim,
        status
    from transformacao
)

select * from final
