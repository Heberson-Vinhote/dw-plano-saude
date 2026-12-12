-- Q07. Quanto a carteira utiliza o plano?
-- Consultas por beneficiário-ano = consultas ÷ (vidas-mês ÷ 12); exames por consulta = Σ quantidade de
-- exames ÷ consultas; % de beneficiários ativos no ano com ao menos 1 guia dentro da vigência.
with carteira as (
    select
        cast(floor(c.competencia_sk / 10000) as integer) as ano,
        p.tipo_contratacao,
        c.id_beneficiario,
        c.qtd_vidas
    from {{ ref('fct_carteira_mensal') }} as c
    inner join {{ ref('dim_plano') }} as p
        on c.plano_sk = p.plano_sk
),

exposicao as (
    select
        ano,
        tipo_contratacao,
        sum(qtd_vidas) / 12.0 as vidas_ano,
        count(distinct id_beneficiario) as beneficiarios_no_ano
    from carteira
    group by ano, tipo_contratacao
),

uso as (
    select
        cast(floor(u.data_atendimento_sk / 10000) as integer) as ano,
        p.tipo_contratacao,
        sum(u.quantidade) filter (where pr.grupo = 'CONSULTA') as consultas,
        sum(u.quantidade) filter (where pr.grupo = 'EXAME') as exames,
        count(distinct u.id_beneficiario) filter (where not u.fl_atendimento_fora_vigencia) as beneficiarios_com_guia
    from {{ ref('fct_utilizacao') }} as u
    inner join {{ ref('dim_plano') }} as p
        on u.plano_sk = p.plano_sk
    inner join {{ ref('dim_procedimento') }} as pr
        on u.procedimento_sk = pr.procedimento_sk
    group by 1, 2
),

juntos as (
    select
        e.ano,
        e.tipo_contratacao,
        e.vidas_ano,
        e.beneficiarios_no_ano,
        u.consultas,
        u.exames,
        u.beneficiarios_com_guia
    from exposicao as e
    left join uso as u
        on e.ano = u.ano
        and e.tipo_contratacao = u.tipo_contratacao
)

select
    ano,
    coalesce(tipo_contratacao, 'TOTAL') as tipo_contratacao,
    round(sum(vidas_ano), 1) as vidas_ano,
    round(sum(consultas) / sum(vidas_ano), 2) as consultas_por_beneficiario_ano,
    round(sum(exames) / sum(consultas), 2) as exames_por_consulta,
    round(100.0 * sum(beneficiarios_com_guia) / sum(beneficiarios_no_ano), 1) as pct_beneficiarios_com_guia
from juntos
group by grouping sets ((ano, tipo_contratacao), (ano))
order by ano, tipo_contratacao is null, tipo_contratacao
