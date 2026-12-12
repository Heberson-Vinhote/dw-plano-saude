{#-
    Uma linha por mensalidade com destino único (válida xor rejeitada) e as regras financeiras:
    - E05 em cascata, E06 (cobrança fora da vigência, R02), datas inválidas ou fora do período;
    - R08: preço de tabela do plano vigente para a faixa etária no último dia da competência;
    - R09: inadimplente = valor_pago < valor_emitido na data de corte (todas as competências do
      período já passaram 30 dias do vencimento em 31/01/2026);
    - E19/E20: pago com atraso, pago a maior, nunca pago.
-#}
with mensalidades as (
    select * from {{ ref('stg_origem__mensalidades') }}
),

beneficiarios as (
    select * from {{ ref('int_beneficiarios__vigencia') }}
),

versoes as (
    select * from {{ ref('int_beneficiarios__historico_plano') }}
),

precos as (
    select * from {{ ref('stg_origem__tabela_precos') }}
),

unida as (
    select
        m.id_mensalidade,
        m.id_fatura,
        m.id_contrato,
        m.id_beneficiario,
        m.competencia,
        m.data_competencia,
        last_day(m.data_competencia) as data_fim_competencia,
        m.data_emissao,
        m.data_vencimento,
        m.valor_emitido,
        m.data_pagamento,
        m.valor_pago,
        b.id_beneficiario is not null as fl_beneficiario_existe,
        coalesce(b.fl_valido, false) as fl_beneficiario_valido,
        b.data_adesao,
        b.data_fim_efetiva,
        b.data_nascimento,
        v.beneficiario_sk,
        v.cod_plano,
        v.id_contrato as id_contrato_vigente
    from mensalidades as m
    left join beneficiarios as b
        on m.id_beneficiario = b.id_beneficiario
    left join versoes as v
        on m.id_beneficiario = v.id_beneficiario
        and m.data_competencia between v.valido_de and v.valido_ate
),

com_faixa as (
    select
        *,
        {{ faixa_etaria('data_nascimento', 'data_fim_competencia') }} as codigo_faixa
    from unida
),

com_preco as (
    select
        f.*,
        p.valor_mensalidade as valor_tabela
    from com_faixa as f
    left join precos as p
        on f.cod_plano = p.cod_plano
        and f.codigo_faixa = p.codigo_faixa
        and f.data_competencia between p.vigencia_inicio and p.vigencia_fim
),

classificacao as (
    select
        *,
        case
            when not fl_beneficiario_existe then 'BENEFICIARIO_INEXISTENTE'
            when not fl_beneficiario_valido then 'BENEFICIARIO_REJEITADO'
            when data_competencia is null or data_vencimento is null or valor_emitido is null then 'DATA_INVALIDA'
            when data_competencia not between {{ inicio_periodo() }} and {{ fim_periodo() }} then 'DATA_FORA_DO_PERIODO'
            when data_adesao > data_competencia or data_fim_efetiva < data_fim_competencia then 'MENSALIDADE_FORA_VIGENCIA'
        end as motivo_rejeicao
    from com_preco
),

final as (
    select
        id_mensalidade,
        id_fatura,
        id_contrato,
        id_beneficiario,
        competencia,
        data_competencia,
        data_emissao,
        data_vencimento,
        data_pagamento,
        beneficiario_sk,
        cod_plano,
        id_contrato_vigente,
        codigo_faixa,
        valor_emitido,
        valor_pago,
        greatest(valor_emitido - valor_pago, 0) as valor_em_aberto,
        valor_tabela,
        valor_pago >= valor_emitido as fl_pago,
        valor_pago >= valor_emitido and data_pagamento > data_vencimento as fl_pago_com_atraso,
        valor_pago < valor_emitido as fl_inadimplente,
        valor_pago > valor_emitido as fl_pago_a_maior,
        cast(
            case
                when valor_pago >= valor_emitido then greatest(date_diff('day', data_vencimento, data_pagamento), 0)
                else greatest(date_diff('day', data_vencimento, {{ data_corte() }}), 0)
            end as integer
        ) as dias_atraso,
        motivo_rejeicao is null as fl_valida,
        motivo_rejeicao
    from classificacao
)

select * from final
