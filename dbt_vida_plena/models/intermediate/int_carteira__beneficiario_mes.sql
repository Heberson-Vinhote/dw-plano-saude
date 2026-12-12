{#-
    Expande cada beneficiário válido nas competências em que está ativo (R01/R02):
    adesão ≤ 1º dia do mês e fim efetivo nulo ou ≥ último dia do mês. Liga a versão
    da SCD 2 vigente no 1º dia e calcula a faixa etária no último dia do mês (R06).
-#}
with competencias as (
    select
        cast(mes as date) as data_competencia
    from generate_series(
        {{ inicio_periodo() }},
        cast(date_trunc('month', {{ fim_periodo() }}) as date),
        interval 1 month
    ) as t(mes)
),

beneficiarios as (
    select * from {{ ref('int_beneficiarios__vigencia') }}
    where fl_valido
),

versoes as (
    select * from {{ ref('int_beneficiarios__historico_plano') }}
),

ativos as (
    select
        b.id_beneficiario,
        b.tipo_vinculo,
        b.id_titular,
        b.data_nascimento,
        b.data_adesao,
        b.data_fim_efetiva,
        c.data_competencia,
        last_day(c.data_competencia) as data_fim_competencia
    from beneficiarios as b
    inner join competencias as c
        on b.data_adesao <= c.data_competencia
        and (b.data_fim_efetiva is null or b.data_fim_efetiva >= last_day(c.data_competencia))
),

final as (
    select
        a.id_beneficiario,
        a.data_competencia,
        strftime(a.data_competencia, '%Y-%m') as competencia,
        a.tipo_vinculo,
        a.id_titular,
        v.beneficiario_sk,
        v.cod_plano,
        v.id_contrato,
        {{ faixa_etaria('a.data_nascimento', 'a.data_fim_competencia') }} as codigo_faixa,
        date_trunc('month', a.data_adesao) = a.data_competencia as fl_entrada,
        coalesce(date_trunc('month', a.data_fim_efetiva) = a.data_competencia, false) as fl_saida
    from ativos as a
    left join versoes as v
        on a.id_beneficiario = v.id_beneficiario
        and a.data_competencia between v.valido_de and v.valido_ate
)

select * from final
