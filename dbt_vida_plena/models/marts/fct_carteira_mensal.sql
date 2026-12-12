{#-
    Snapshot periódico da carteira. Grão: uma linha por beneficiário ativo (R02) por competência.
    qtd_vidas é semiaditiva (soma entre beneficiários, não entre meses). Receita e despesa
    do mês vêm pré-agregadas dos fatos transacionais para facilitar o per capita.
-#}
with carteira as (
    select * from {{ ref('int_carteira__beneficiario_mes') }}
),

contratos as (
    select contrato_sk, id_contrato from {{ ref('dim_contrato') }}
),

receita as (
    select
        id_beneficiario,
        competencia_sk,
        sum(valor_emitido) as valor_mensalidade_emitida
    from {{ ref('fct_mensalidades') }}
    group by id_beneficiario, competencia_sk
),

despesa as (
    select
        id_beneficiario,
        cast(floor(data_atendimento_sk / 100) * 100 + 1 as integer) as competencia_sk,
        sum(valor_aprovado) as valor_despesa_assistencial,
        count(distinct numero_guia) as qtd_guias
    from {{ ref('fct_utilizacao') }}
    where not fl_atendimento_fora_vigencia
    group by id_beneficiario, cast(floor(data_atendimento_sk / 100) * 100 + 1 as integer)
),

base as (
    select
        c.*,
        {{ data_sk('c.data_competencia') }} as competencia_sk
    from carteira as c
),

final as (
    select
        b.id_beneficiario,
        b.competencia_sk,
        b.beneficiario_sk,
        {{ gerar_sk(['b.cod_plano']) }} as plano_sk,
        coalesce(ct.contrato_sk, '-1') as contrato_sk,
        {{ gerar_sk(['b.codigo_faixa']) }} as faixa_etaria_sk,
        cast(1 as integer) as qtd_vidas,
        b.fl_entrada,
        b.fl_saida,
        cast(coalesce(r.valor_mensalidade_emitida, 0) as decimal(14, 2)) as valor_mensalidade_emitida,
        cast(coalesce(d.valor_despesa_assistencial, 0) as decimal(14, 2)) as valor_despesa_assistencial,
        cast(coalesce(d.qtd_guias, 0) as integer) as qtd_guias
    from base as b
    left join contratos as ct
        on b.id_contrato = ct.id_contrato
    left join receita as r
        on b.id_beneficiario = r.id_beneficiario
        and b.competencia_sk = r.competencia_sk
    left join despesa as d
        on b.id_beneficiario = d.id_beneficiario
        and b.competencia_sk = d.competencia_sk
)

select * from final
