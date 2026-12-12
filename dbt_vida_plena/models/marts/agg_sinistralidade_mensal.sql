{#-
    Agregado de consumo (Power BI / README). Grão: competência × plano × faixa etária × tipo de contratação.
    Receita = mensalidades emitidas da competência; despesa = valor aprovado dos itens válidos pela
    competência do atendimento (regime de competência). Sinistralidade e per capita são razões:
    ao agregar, recalcule a partir das somas — nunca some ou tire média dessas colunas.
-#}
with vidas as (
    select
        competencia_sk,
        plano_sk,
        faixa_etaria_sk,
        sum(qtd_vidas) as qtd_vidas
    from {{ ref('fct_carteira_mensal') }}
    group by competencia_sk, plano_sk, faixa_etaria_sk
),

receita as (
    select
        competencia_sk,
        plano_sk,
        faixa_etaria_sk,
        sum(valor_emitido) as receita_emitida
    from {{ ref('fct_mensalidades') }}
    group by competencia_sk, plano_sk, faixa_etaria_sk
),

despesa as (
    select
        cast(floor(data_atendimento_sk / 100) * 100 + 1 as integer) as competencia_sk,
        plano_sk,
        faixa_etaria_sk,
        sum(valor_aprovado) as despesa_assistencial,
        sum(valor_apresentado) as valor_apresentado,
        sum(valor_glosado) as valor_glosado
    from {{ ref('fct_utilizacao') }}
    group by cast(floor(data_atendimento_sk / 100) * 100 + 1 as integer), plano_sk, faixa_etaria_sk
),

chaves as (
    select competencia_sk, plano_sk, faixa_etaria_sk from vidas
    union
    select competencia_sk, plano_sk, faixa_etaria_sk from receita
    union
    select competencia_sk, plano_sk, faixa_etaria_sk from despesa
),

planos as (
    select * from {{ ref('dim_plano') }}
),

faixas as (
    select * from {{ ref('dim_faixa_etaria') }}
),

tempo as (
    select * from {{ ref('dim_tempo') }}
),

final as (
    select
        k.competencia_sk,
        k.plano_sk,
        k.faixa_etaria_sk,
        p.tipo_contratacao,
        t.ano_mes as competencia,
        p.cod_plano,
        f.codigo_faixa,
        cast(coalesce(v.qtd_vidas, 0) as integer) as qtd_vidas,
        cast(coalesce(r.receita_emitida, 0) as decimal(14, 2)) as receita_emitida,
        cast(coalesce(d.despesa_assistencial, 0) as decimal(14, 2)) as despesa_assistencial,
        cast(coalesce(d.valor_apresentado, 0) as decimal(14, 2)) as valor_apresentado,
        cast(coalesce(d.valor_glosado, 0) as decimal(14, 2)) as valor_glosado,
        cast(coalesce(d.despesa_assistencial, 0) / nullif(r.receita_emitida, 0) as decimal(10, 4)) as sinistralidade,
        cast(coalesce(d.despesa_assistencial, 0) / nullif(v.qtd_vidas, 0) as decimal(14, 2)) as custo_per_capita
    from chaves as k
    left join vidas as v
        on k.competencia_sk = v.competencia_sk and k.plano_sk = v.plano_sk and k.faixa_etaria_sk = v.faixa_etaria_sk
    left join receita as r
        on k.competencia_sk = r.competencia_sk and k.plano_sk = r.plano_sk and k.faixa_etaria_sk = r.faixa_etaria_sk
    left join despesa as d
        on k.competencia_sk = d.competencia_sk and k.plano_sk = d.plano_sk and k.faixa_etaria_sk = d.faixa_etaria_sk
    left join planos as p
        on k.plano_sk = p.plano_sk
    left join faixas as f
        on k.faixa_etaria_sk = f.faixa_etaria_sk
    left join tempo as t
        on k.competencia_sk = t.data_sk
)

select * from final
