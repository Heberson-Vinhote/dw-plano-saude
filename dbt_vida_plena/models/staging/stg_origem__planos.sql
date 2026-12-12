with importacao as (
    select * from {{ source('origem', 'planos') }}
),

transformacao as (
    select
        upper(trim(cod_plano)) as cod_plano,
        trim(nome_plano) as nome_plano,
        trim(registro_ans) as registro_ans,
        upper(trim(segmentacao)) as segmentacao,
        upper(trim(acomodacao)) as acomodacao,
        upper(trim(abrangencia)) as abrangencia,
        upper(trim(tipo_contratacao)) as tipo_contratacao,
        try_cast(data_inicio_comercializacao as date) as data_inicio_comercializacao
    from importacao
),

final as (
    select
        cod_plano,
        nome_plano,
        registro_ans,
        segmentacao,
        acomodacao,
        abrangencia,
        tipo_contratacao,
        data_inicio_comercializacao
    from transformacao
)

select * from final
