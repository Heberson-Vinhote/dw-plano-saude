{#-
    Uma linha por item de guia (deduplicado), com destino único: válido (vai para fct_utilizacao)
    ou rejeitado (vai para audit_registros_rejeitados) — nunca os dois.
    - Rejeição herdada da guia (E05, E12–E14) ou do próprio item (R10, R11: E10, E11).
    - Flags: fora da vigência (R13, E07/E08), sem cobertura (R14, E09), pagamento indevido,
      prestador/procedimento desconhecido (R15, E15) e prestador descredenciado (E16).
-#}
with itens as (
    select * from {{ ref('stg_origem__guia_itens') }}
),

guias as (
    select * from {{ ref('int_guias__enriquecida') }}
),

procedimentos as (
    select * from {{ ref('stg_origem__procedimentos') }}
),

unida as (
    select
        i.numero_guia,
        i.seq_item,
        i.chave_item,
        i.cod_tuss,
        i.quantidade,
        i.valor_apresentado,
        i.valor_glosado,
        i.valor_apresentado - i.valor_glosado as valor_aprovado,
        i.motivo_glosa,
        i.status_item,
        i.data_pagamento,
        coalesce(i.valor_pago, 0) as valor_pago,
        g.numero_guia is not null as fl_guia_existe,
        g.fl_valida as fl_guia_valida,
        g.motivo_rejeicao as motivo_rejeicao_guia,
        g.id_beneficiario,
        g.id_prestador,
        g.tipo_guia,
        g.carater_atendimento,
        g.data_atendimento,
        g.data_apresentacao,
        g.beneficiario_sk,
        g.cod_plano,
        g.id_contrato,
        g.segmentacao,
        g.tipo_prestador,
        g.codigo_faixa,
        g.fl_atendimento_fora_vigencia,
        g.fl_prestador_desconhecido,
        g.fl_prestador_descredenciado,
        p.cod_tuss is null as fl_procedimento_desconhecido,
        p.grupo as grupo_procedimento
    from itens as i
    left join guias as g
        on i.numero_guia = g.numero_guia
    left join procedimentos as p
        on i.cod_tuss = p.cod_tuss
),

classificacao as (
    select
        *,
        case
            when not fl_guia_existe then 'GUIA_INEXISTENTE'
            when not fl_guia_valida then motivo_rejeicao_guia
            when valor_apresentado is null or valor_apresentado <= 0 then 'VALOR_APRESENTADO_INVALIDO'
            when quantidade is null or quantidade < 1 then 'QUANTIDADE_INVALIDA'
            when valor_glosado is null or valor_glosado < 0 then 'VALOR_GLOSADO_INVALIDO'
            when valor_glosado > valor_apresentado then 'GLOSA_MAIOR_QUE_APRESENTADO'
            when status_item = 'PAGO'
                and (abs(valor_pago - valor_aprovado) > 0.01 or data_pagamento is null or data_pagamento < data_apresentacao)
                then 'PAGAMENTO_INCONSISTENTE'
            when status_item = 'A_PAGAR' and (valor_pago <> 0 or data_pagamento is not null)
                then 'PAGAMENTO_INCONSISTENTE'
            when status_item is null or status_item not in ('PAGO', 'A_PAGAR') then 'PAGAMENTO_INCONSISTENTE'
        end as motivo_rejeicao,
        case
            when not fl_guia_existe then 'guia_itens'
            when not fl_guia_valida then 'guias'
            else 'guia_itens'
        end as fonte_rejeicao,
        coalesce(
            tipo_guia = 'INTERNACAO'
            and segmentacao = 'AMBULATORIAL'
            and grupo_procedimento in ('INTERNACAO', 'CIRURGIA'),
            false
        ) as fl_sem_cobertura
    from unida
),

final as (
    select
        numero_guia,
        seq_item,
        chave_item,
        id_beneficiario,
        id_prestador,
        cod_tuss,
        tipo_guia,
        carater_atendimento,
        data_atendimento,
        data_apresentacao,
        data_pagamento,
        beneficiario_sk,
        cod_plano,
        id_contrato,
        codigo_faixa,
        tipo_prestador,
        grupo_procedimento,
        quantidade,
        valor_apresentado,
        valor_glosado,
        valor_aprovado,
        valor_pago,
        motivo_glosa,
        status_item,
        fl_atendimento_fora_vigencia,
        fl_sem_cobertura,
        coalesce(
            (fl_atendimento_fora_vigencia and not (valor_glosado = valor_apresentado and coalesce(motivo_glosa, '') = 'BENEFICIARIO_INATIVO'))
            or (fl_sem_cobertura and not (valor_glosado = valor_apresentado and coalesce(motivo_glosa, '') = 'SEM_COBERTURA')),
            false
        ) as fl_pagamento_indevido,
        fl_prestador_descredenciado,
        fl_prestador_desconhecido,
        fl_procedimento_desconhecido,
        motivo_rejeicao is null as fl_valido,
        motivo_rejeicao,
        case when motivo_rejeicao is not null then fonte_rejeicao end as fonte_rejeicao
    from classificacao
)

select * from final
