-- Q04. Como evoluiu a carteira ativa mês a mês (entradas, saídas, churn)?
-- Saídas de m = quem estava ativo em m−1 e não está mais em m; por isso variacao_liquida = entradas − saidas.
-- churn = saídas do mês ÷ ativos do mês anterior. Mostra 2025 (jan/2025 usa dez/2024 como mês anterior).
with mensal as (
    select
        t.ano_mes as competencia,
        sum(c.qtd_vidas) as ativos,
        count(*) filter (where c.fl_entrada) as entradas,
        count(*) filter (where c.fl_saida) as ultimo_mes_ativo
    from {{ ref('fct_carteira_mensal') }} as c
    inner join {{ ref('dim_tempo') }} as t
        on c.competencia_sk = t.data_sk
    group by t.ano_mes
),

com_mes_anterior as (
    select
        competencia,
        ativos,
        entradas,
        lag(ultimo_mes_ativo) over (order by competencia) as saidas,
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
from com_mes_anterior
where competencia >= '2025-01'
order by competencia
