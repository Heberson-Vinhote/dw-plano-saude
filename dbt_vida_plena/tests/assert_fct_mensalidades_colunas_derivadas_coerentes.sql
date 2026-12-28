-- Coerência interna de fct_mensalidades: as colunas derivadas batem com as chaves de data e os valores da própria linha.
-- Uma linha por violação (id_mensalidade, regra):
-- - COMPETENCIA_DIA_1: a competência é o 1º dia do mês;
-- - VENCIMENTO_FORA_DA_COMPETENCIA: o vencimento cai no mês da competência;
-- - EM_ABERTO: valor_em_aberto = maior entre (emitido − pago) e 0;
-- - FLAGS (R09): fl_pago = (pago >= emitido), fl_inadimplente = não fl_pago, fl_pago_a_maior = (pago > emitido);
-- - PAGO_COM_ATRASO: fl_pago_com_atraso = pago e data de pagamento depois do vencimento;
-- - DIAS_ATRASO: dias entre o vencimento e o pagamento (ou a data de corte, se não pago), no mínimo 0.
-- As datas vêm da dim_tempo pelo *_sk (o relationships já garante que cada chave existe).
-- Pega chave de data trocada (ex.: competencia_sk montada com o vencimento, que dobra as linhas do
-- agg_sinistralidade_mensal sem mudar nenhuma resposta) e flag ligada à coluna errada.
-- Não depende do manifesto do gerador (valeria com dados reais).
-- Limites: VENCIMENTO_FORA_DA_COMPETENCIA vale para a origem de hoje (vencimento no dia 10 da própria competência);
-- com uma operadora que vence no mês seguinte, essa regra teria de mudar. FLAGS supõe que toda mensalidade já passou
-- 30 dias do vencimento na data de corte (R09: inadimplente = não paga integralmente 30 dias depois do vencimento;
-- hoje a não paga mais recente tem 52 dias de atraso); se a data_corte ou o vencimento mudarem, fl_inadimplente passa a
-- depender do prazo e a regra teria de mudar. O teste confere a coerência da linha consigo mesma, não se as datas e os
-- valores de origem estão certos.
{{ config(severity = 'error') }}

with mensalidades as (
    select
        m.id_mensalidade,
        m.valor_emitido,
        m.valor_pago,
        m.valor_em_aberto,
        m.dias_atraso,
        m.fl_pago,
        m.fl_pago_com_atraso,
        m.fl_inadimplente,
        m.fl_pago_a_maior,
        tc.data as data_competencia,
        tv.data as data_vencimento,
        tp.data as data_pagamento
    from {{ ref('fct_mensalidades') }} as m
    left join {{ ref('dim_tempo') }} as tc
        on m.competencia_sk = tc.data_sk
    left join {{ ref('dim_tempo') }} as tv
        on m.data_vencimento_sk = tv.data_sk
    left join {{ ref('dim_tempo') }} as tp
        on m.data_pagamento_sk = tp.data_sk
),

flags_esperados as (
    select
        *,
        greatest(valor_emitido - valor_pago, 0) as valor_em_aberto_esperado,
        valor_pago >= valor_emitido as fl_pago_esperado,
        valor_pago > valor_emitido as fl_pago_a_maior_esperado
    from mensalidades
),

esperados as (
    select
        *,
        fl_pago_esperado and data_pagamento > data_vencimento as fl_pago_com_atraso_esperado,
        greatest(
            date_diff(
                'day',
                data_vencimento,
                case when fl_pago_esperado then data_pagamento else {{ data_corte() }} end
            ),
            0
        ) as dias_atraso_esperado
    from flags_esperados
),

violacoes as (
    select
        id_mensalidade,
        'COMPETENCIA_DIA_1' as regra,
        cast(data_competencia as varchar) as observado,
        'dia 1' as esperado
    from esperados
    where day(data_competencia) is distinct from 1

    union all

    select
        id_mensalidade,
        'VENCIMENTO_FORA_DA_COMPETENCIA' as regra,
        cast(data_vencimento as varchar) as observado,
        'mês de ' || cast(data_competencia as varchar) as esperado
    from esperados
    where cast(date_trunc('month', data_vencimento) as date) is distinct from data_competencia

    union all

    select
        id_mensalidade,
        'EM_ABERTO' as regra,
        cast(valor_em_aberto as varchar) as observado,
        cast(valor_em_aberto_esperado as varchar) as esperado
    from esperados
    where valor_em_aberto is distinct from valor_em_aberto_esperado

    union all

    select
        id_mensalidade,
        'FLAGS' as regra,
        concat_ws('/', fl_pago, fl_inadimplente, fl_pago_a_maior) as observado,
        concat_ws('/', fl_pago_esperado, not fl_pago_esperado, fl_pago_a_maior_esperado) as esperado
    from esperados
    where fl_pago is distinct from fl_pago_esperado
        or fl_inadimplente is distinct from (not fl_pago_esperado)
        or fl_pago_a_maior is distinct from fl_pago_a_maior_esperado

    union all

    select
        id_mensalidade,
        'PAGO_COM_ATRASO' as regra,
        cast(fl_pago_com_atraso as varchar) as observado,
        cast(fl_pago_com_atraso_esperado as varchar) as esperado
    from esperados
    where fl_pago_com_atraso is distinct from fl_pago_com_atraso_esperado

    union all

    select
        id_mensalidade,
        'DIAS_ATRASO' as regra,
        cast(dias_atraso as varchar) as observado,
        cast(dias_atraso_esperado as varchar) as esperado
    from esperados
    where dias_atraso is distinct from dias_atraso_esperado
)

select
    id_mensalidade,
    regra,
    observado,
    esperado
from violacoes
