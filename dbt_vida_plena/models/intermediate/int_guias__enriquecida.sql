{#-
    Uma linha por guia (já deduplicada), com:
    - destino da guia (R12, E12–E14 e cascata do E05);
    - versão da dim_beneficiario vigente na data do atendimento (R04, point-in-time):
      atendimento antes da adesão liga-se à 1ª versão; depois do fim efetivo, à última (aberta);
    - faixa etária RN 63 na data do atendimento (R06);
    - flags de vigência (R13) e de prestador (E15, E16).
-#}
with guias as (
    select * from {{ ref('stg_origem__guias') }}
),

beneficiarios as (
    select * from {{ ref('int_beneficiarios__vigencia') }}
),

versoes as (
    select
        *,
        min(valido_de) over (partition by id_beneficiario) as primeiro_valido_de
    from {{ ref('int_beneficiarios__historico_plano') }}
),

planos as (
    select * from {{ ref('stg_origem__planos') }}
),

prestadores as (
    select * from {{ ref('stg_origem__prestadores') }}
),

unida as (
    select
        g.numero_guia,
        g.id_beneficiario,
        g.id_prestador,
        g.tipo_guia,
        g.carater_atendimento,
        g.data_atendimento,
        g.data_alta,
        g.data_apresentacao,
        g.fl_data_atendimento_invalida,
        b.id_beneficiario is not null as fl_beneficiario_existe,
        coalesce(b.fl_valido, false) as fl_beneficiario_valido,
        b.data_nascimento,
        b.data_adesao,
        b.data_fim_efetiva,
        v.beneficiario_sk,
        v.cod_plano,
        v.id_contrato,
        p.segmentacao,
        pr.id_prestador is not null as fl_prestador_existe,
        pr.tipo_prestador,
        pr.data_descredenciamento
    from guias as g
    left join beneficiarios as b
        on g.id_beneficiario = b.id_beneficiario
    left join versoes as v
        on g.id_beneficiario = v.id_beneficiario
        and (
            g.data_atendimento between v.valido_de and v.valido_ate
            or (g.data_atendimento < v.primeiro_valido_de and v.numero_versao = 1)
        )
    left join planos as p
        on v.cod_plano = p.cod_plano
    left join prestadores as pr
        on g.id_prestador = pr.id_prestador
),

classificacao as (
    select
        *,
        case
            when not fl_beneficiario_existe then 'BENEFICIARIO_INEXISTENTE'
            when not fl_beneficiario_valido then 'BENEFICIARIO_REJEITADO'
            when fl_data_atendimento_invalida
                or data_apresentacao is null
                or (tipo_guia = 'INTERNACAO' and (data_alta is null or data_alta < data_atendimento))
                then 'DATA_INVALIDA'
            when data_atendimento not between {{ inicio_periodo() }} and {{ fim_periodo() }}
                or data_apresentacao > {{ data_corte() }}
                then 'DATA_FORA_DO_PERIODO'
            when data_apresentacao < data_atendimento then 'APRESENTACAO_ANTES_ATENDIMENTO'
        end as motivo_rejeicao
    from unida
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
        beneficiario_sk,
        cod_plano,
        id_contrato,
        segmentacao,
        tipo_prestador,
        {{ faixa_etaria('data_nascimento', 'data_atendimento') }} as codigo_faixa,
        coalesce(
            data_atendimento < data_adesao or data_atendimento > data_fim_efetiva,
            false
        ) as fl_atendimento_fora_vigencia,
        not fl_prestador_existe as fl_prestador_desconhecido,
        coalesce(data_atendimento > data_descredenciamento, false) as fl_prestador_descredenciado,
        motivo_rejeicao is null as fl_valida,
        motivo_rejeicao
    from classificacao
)

select * from final
