{#-
    SCD 2 construída por lógica de vigência (não por dbt snapshot): a origem já traz o histórico
    em movimentacoes_plano e o período é retroativo. valido_ate = próximo valido_de − 1 dia;
    a versão aberta termina em 9999-12-31. Rastreia cod_plano e id_contrato.
-#}
with movimentacoes as (
    select * from {{ ref('int_movimentacoes__validada') }}
    where fl_valido
),

versoes as (
    select
        id_beneficiario,
        cod_plano,
        id_contrato,
        tipo_movimento,
        data_inicio_vigencia as valido_de,
        coalesce(
            cast(lead(data_inicio_vigencia) over (partition by id_beneficiario order by data_inicio_vigencia) - interval 1 day as date),
            date '9999-12-31'
        ) as valido_ate,
        row_number() over (partition by id_beneficiario order by data_inicio_vigencia) as numero_versao
    from movimentacoes
),

final as (
    select
        {{ gerar_sk(['id_beneficiario', 'valido_de']) }} as beneficiario_sk,
        id_beneficiario,
        cod_plano,
        id_contrato,
        tipo_movimento,
        valido_de,
        valido_ate,
        cast(numero_versao as integer) as numero_versao,
        valido_ate = date '9999-12-31' as fl_versao_atual
    from versoes
)

select * from final
