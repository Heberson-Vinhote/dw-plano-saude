{#- Planos comercializados (SCD tipo 1). -#}
with planos as (
    select * from {{ ref('stg_origem__planos') }}
),

final as (
    select
        {{ gerar_sk(['cod_plano']) }} as plano_sk,
        cod_plano,
        nome_plano,
        registro_ans,
        segmentacao,
        acomodacao,
        abrangencia,
        tipo_contratacao,
        data_inicio_comercializacao
    from planos
)

select * from final
