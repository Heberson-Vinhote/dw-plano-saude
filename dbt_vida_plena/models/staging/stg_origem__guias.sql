{#-
    Cabeçalho das guias TISS. E03: guias duplicadas exatas ficam com uma linha só
    (qtd_linhas_origem guarda quantas chegaram). Datas que não convertem (E12, ex.: 2025-02-30)
    viram nulas e são marcadas em fl_data_atendimento_invalida.
-#}
with importacao as (
    select * from {{ source('origem', 'guias') }}
),

transformacao as (
    select
        upper(trim(numero_guia)) as numero_guia,
        upper(trim(id_beneficiario)) as id_beneficiario,
        upper(trim(id_prestador)) as id_prestador,
        upper(trim(tipo_guia)) as tipo_guia,
        upper(trim(carater_atendimento)) as carater_atendimento,
        try_cast(data_atendimento as date) as data_atendimento,
        try_cast(data_alta as date) as data_alta,
        try_cast(data_apresentacao as date) as data_apresentacao,
        try_cast(data_atendimento as date) is null as fl_data_atendimento_invalida,
        data_atendimento as data_atendimento_origem
    from importacao
),

deduplicado as (
    select
        *,
        count(*) over (partition by numero_guia) as qtd_linhas_origem
    from transformacao
    qualify row_number() over (
        partition by numero_guia
        order by data_apresentacao, id_beneficiario, id_prestador
    ) = 1
),

final as (
    select
        numero_guia,
        id_beneficiario,
        id_prestador,
        tipo_guia,
        carater_atendimento,
        data_atendimento,
        data_alta,
        data_apresentacao,
        data_atendimento_origem,
        fl_data_atendimento_invalida,
        cast(qtd_linhas_origem as integer) as qtd_linhas_origem
    from deduplicado
)

select * from final
