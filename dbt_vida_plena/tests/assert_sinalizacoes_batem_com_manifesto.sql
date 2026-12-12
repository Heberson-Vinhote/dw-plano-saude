-- B25: cada (fonte, motivo) SINALIZAR/PADRONIZAR do manifesto bate com as flags dos fatos,
-- das dimensões e do staging (E07–E09, E15–E20).
with guias as (
    select
        numero_guia,
        bool_or(fl_atendimento_fora_vigencia) as fora_vigencia,
        bool_or(fl_sem_cobertura) as sem_cobertura,
        bool_or(fl_pagamento_indevido) as pagamento_indevido,
        bool_or(fl_prestador_desconhecido) as prestador_desconhecido,
        bool_or(fl_prestador_descredenciado) as prestador_descredenciado
    from {{ ref('fct_utilizacao') }}
    group by numero_guia
),

observado as (
    select 'guias' as fonte, 'ATENDIMENTO_FORA_VIGENCIA_GLOSADO' as motivo,
        count(*) filter (where fora_vigencia and not pagamento_indevido) as qtd from guias
    union all
    select 'guias', 'ATENDIMENTO_FORA_VIGENCIA_PAGO_INDEVIDAMENTE',
        count(*) filter (where fora_vigencia and pagamento_indevido) from guias
    union all
    select 'guias', 'SEM_COBERTURA_GLOSADO',
        count(*) filter (where sem_cobertura and not pagamento_indevido) from guias
    union all
    select 'guias', 'SEM_COBERTURA_PAGO_INDEVIDAMENTE',
        count(*) filter (where sem_cobertura and pagamento_indevido) from guias
    union all
    select 'guias', 'PRESTADOR_DESCONHECIDO',
        count(*) filter (where prestador_desconhecido) from guias
    union all
    select 'guias', 'PRESTADOR_DESCREDENCIADO',
        count(*) filter (where prestador_descredenciado) from guias
    union all
    select 'guia_itens', 'PROCEDIMENTO_DESCONHECIDO', count(*)
    from {{ ref('fct_utilizacao') }}
    where fl_procedimento_desconhecido
    union all
    select 'beneficiarios', 'NASCIMENTO_NULO', count(distinct id_beneficiario)
    from {{ ref('dim_beneficiario') }}
    where data_nascimento is null
    union all
    select 'beneficiarios', 'TEXTO_PADRONIZADO', count(*)
    from {{ ref('stg_origem__beneficiarios') }}
    where fl_texto_padronizado
    union all
    select 'empresas', 'TEXTO_PADRONIZADO', count(*)
    from {{ ref('stg_origem__empresas') }}
    where fl_texto_padronizado
    union all
    select 'prestadores', 'TEXTO_PADRONIZADO', count(*)
    from {{ ref('stg_origem__prestadores') }}
    where fl_texto_padronizado
    union all
    select 'mensalidades', 'NUNCA_PAGA', count(*) filter (where valor_pago = 0)
    from {{ ref('fct_mensalidades') }}
    union all
    select 'mensalidades', 'PAGAMENTO_PARCIAL', count(*) filter (where valor_pago > 0 and valor_pago < valor_emitido)
    from {{ ref('fct_mensalidades') }}
    union all
    select 'mensalidades', 'PAGAMENTO_COM_ATRASO', count(*) filter (where fl_pago_com_atraso and not fl_pago_a_maior)
    from {{ ref('fct_mensalidades') }}
    union all
    select 'mensalidades', 'PAGAMENTO_EM_DUPLICIDADE', count(*) filter (where fl_pago_a_maior)
    from {{ ref('fct_mensalidades') }}
),

esperado as (
    select
        fonte,
        motivo,
        sum(qtd_esperada) as qtd_esperada
    from {{ ref('stg_controle__casos_borda_esperados') }}
    where tratamento in ('SINALIZAR', 'PADRONIZAR')
    group by fonte, motivo
)

select
    coalesce(e.fonte, o.fonte) as fonte,
    coalesce(e.motivo, o.motivo) as motivo,
    e.qtd_esperada,
    o.qtd as qtd_observada
from esperado as e
full outer join observado as o
    on e.fonte = o.fonte
    and e.motivo = o.motivo
where coalesce(e.qtd_esperada, -1) <> coalesce(o.qtd, -1)
