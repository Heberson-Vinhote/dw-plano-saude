-- Q09. Quão concentrado é o custo assistencial (Pareto)?
-- % da despesa de 2025 nos top 1%, 5%, 10% e 20% beneficiários (todos os ativos em 2025, inclusive quem não usou).
-- O denominador é a despesa total de 2025 (a mesma da Q01). A linha "Todos os ativos" fica um pouco abaixo de
-- 100% porque há atendimentos de 2025 de quem não esteve ativo em nenhum mês de 2025 (fora da vigência, E07/E08).
with ativos as (
    select distinct id_beneficiario
    from {{ ref('fct_carteira_mensal') }}
    where competencia_sk between 20250101 and 20251231
),

despesa as (
    select
        id_beneficiario,
        sum(valor_aprovado) as despesa
    from {{ ref('fct_utilizacao') }}
    where data_atendimento_sk between 20250101 and 20251231
    group by id_beneficiario
),

despesa_total_2025 as (
    select sum(despesa) as despesa_total from despesa
),

ranqueado as (
    select
        a.id_beneficiario,
        coalesce(d.despesa, 0) as despesa,
        row_number() over (order by coalesce(d.despesa, 0) desc, a.id_beneficiario) as posicao,
        count(*) over () as total_beneficiarios
    from ativos as a
    left join despesa as d
        on a.id_beneficiario = d.id_beneficiario
),

cortes as (
    select * from (values (1, 'Top 1%'), (5, 'Top 5%'), (10, 'Top 10%'), (20, 'Top 20%'), (50, 'Top 50%'), (100, 'Todos os ativos'))
        as t(percentual, recorte)
)

select
    c.recorte,
    count(*) as qtd_beneficiarios,
    round(sum(r.despesa), 2) as despesa,
    round(100 * sum(r.despesa) / max(t.despesa_total), 2) as pct_despesa_2025
from cortes as c
inner join ranqueado as r
    on r.posicao <= ceil(r.total_beneficiarios * c.percentual / 100.0)
cross join despesa_total_2025 as t
group by c.percentual, c.recorte
order by c.percentual
