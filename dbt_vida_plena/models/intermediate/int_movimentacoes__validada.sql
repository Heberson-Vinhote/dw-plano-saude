{#- Movimentações de plano com destino: só as de beneficiários válidos e plano compatível com o contrato (R05) seguem para a SCD 2.
    A R05 compara com `is distinct from` (nula-segura): contrato sem tipo de contratação conta como incompatível. -#}
with movimentacoes as (
    select * from {{ ref('stg_origem__movimentacoes_plano') }}
),

beneficiarios as (
    select * from {{ ref('int_beneficiarios__vigencia') }}
),

planos as (
    select * from {{ ref('stg_origem__planos') }}
),

contratos as (
    select * from {{ ref('stg_origem__contratos') }}
),

transformacao as (
    select
        m.id_movimentacao,
        m.id_beneficiario,
        m.cod_plano,
        m.data_inicio_vigencia,
        m.tipo_movimento,
        b.id_contrato,
        case
            when b.id_beneficiario is null then 'BENEFICIARIO_INEXISTENTE'
            when not b.fl_valido then 'BENEFICIARIO_REJEITADO'
            when m.data_inicio_vigencia is null then 'DATA_INVALIDA'
            when p.cod_plano is null or c.id_contrato is null or p.tipo_contratacao is distinct from c.tipo_contratacao
                then 'PLANO_INCOMPATIVEL_CONTRATO'
        end as motivo_rejeicao
    from movimentacoes as m
    left join beneficiarios as b
        on m.id_beneficiario = b.id_beneficiario
    left join planos as p
        on m.cod_plano = p.cod_plano
    left join contratos as c
        on b.id_contrato = c.id_contrato
),

final as (
    select
        id_movimentacao,
        id_beneficiario,
        cod_plano,
        id_contrato,
        data_inicio_vigencia,
        tipo_movimento,
        motivo_rejeicao is null as fl_valido,
        motivo_rejeicao
    from transformacao
)

select * from final
