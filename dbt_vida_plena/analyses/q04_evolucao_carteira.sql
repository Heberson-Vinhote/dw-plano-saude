-- Q04. Como evoluiu a carteira ativa mês a mês (entradas, saídas, churn)?
-- churn = saídas do mês ÷ ativos do mês anterior. Mostra 2025 (o churn de jan/2025 usa dez/2024).
with mensal as (
    select
        t.ano_mes as competencia,
        sum(c.qtd_vidas) as ativos,
        count(*) filter (where c.fl_entrada) as entradas,
        count(*) filter (where c.fl_saida) as saidas
    from {{ ref('fct_carteira_mensal') }} as c
    inner join {{ ref('dim_tempo') }} as t
        on c.competencia_sk = t.data_sk
    group by t.ano_mes
),

com_churn as (
    select
        competencia,
        ativos,
        entradas,
        saidas,
        lag(ativos) over (order by competencia) as ativos_mes_anterior
    from mensal
)

select
    competencia,
    ativos,
    entradas,
    saidas,
    ativos - ativos_mes_anterior as variacao_liquida,
    round(100.0 * saidas / nullif(ativos_mes_anterior, 0), 2) as churn_pct
from com_churn
where competencia >= '2025-01'
order by competencia
