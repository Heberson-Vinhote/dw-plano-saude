-- Q10. Qual o ticket médio por guia e a taxa de internação (2024–2025)?
-- Ticket = Σ aprovado ÷ nº de guias por tipo de guia e caráter; frequência = guias ÷ vidas-ano × 1.000.
-- Nas linhas de INTERNACAO, a frequência é a taxa de internação por 1.000 vidas-ano.
with exposicao as (
    select sum(qtd_vidas) / 12.0 as vidas_ano
    from {{ ref('fct_carteira_mensal') }}
),

guias as (
    select
        tipo_guia,
        carater_atendimento,
        count(distinct numero_guia) as qtd_guias,
        sum(valor_aprovado) as valor_aprovado
    from {{ ref('fct_utilizacao') }}
    group by tipo_guia, carater_atendimento
)

select
    g.tipo_guia,
    g.carater_atendimento,
    g.qtd_guias,
    round(g.valor_aprovado, 2) as valor_aprovado,
    round(g.valor_aprovado / g.qtd_guias, 2) as ticket_medio,
    round(100 * g.valor_aprovado / sum(g.valor_aprovado) over (), 1) as pct_despesa,
    round(1000 * g.qtd_guias / e.vidas_ano, 1) as guias_por_mil_vidas_ano
from guias as g
cross join exposicao as e
order by g.tipo_guia, g.carater_atendimento
