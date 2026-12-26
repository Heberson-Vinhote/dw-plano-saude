-- Q06. Quais os 10 procedimentos e os grupos TUSS de maior custo? Quanto a internação representa do total?
-- Custo = Σ valor aprovado (2024–2025). As primeiras linhas são os grupos TUSS do catálogo (hoje 5); as 10
-- seguintes, os procedimentos. Premissa: o catálogo tem 5 grupos reais, então a tabela cabe nas 15 linhas.
-- Grupos e procedimentos excluem o membro desconhecido (-1, TUSS inexistente, E15): os grupos somam um pouco
-- menos de 100% da despesa total, e o resto é desses itens sinalizados.
with itens as (
    select
        pr.cod_tuss,
        pr.descricao,
        pr.grupo,
        u.valor_aprovado
    from {{ ref('fct_utilizacao') }} as u
    inner join {{ ref('dim_procedimento') }} as pr
        on u.procedimento_sk = pr.procedimento_sk
),

total as (
    select sum(valor_aprovado) as despesa_total from itens
),

grupos as (
    select
        'GRUPO' as nivel,
        grupo as item,
        grupo,
        sum(valor_aprovado) as valor_aprovado
    from itens
    where cod_tuss <> '-1'
    group by grupo
),

procedimentos as (
    select
        'PROCEDIMENTO' as nivel,
        cod_tuss || ' ' || descricao as item,
        grupo,
        sum(valor_aprovado) as valor_aprovado
    from itens
    where cod_tuss <> '-1'
    group by cod_tuss, descricao, grupo
    order by valor_aprovado desc, cod_tuss
    limit 10
),

unido as (
    select nivel, item, grupo, valor_aprovado from grupos
    union all
    select nivel, item, grupo, valor_aprovado from procedimentos
)

select
    u.nivel,
    u.item,
    u.grupo,
    round(u.valor_aprovado, 2) as valor_aprovado,
    round(100 * u.valor_aprovado / t.despesa_total, 2) as pct_despesa_total
from unido as u
cross join total as t
order by u.nivel, u.valor_aprovado desc, u.item
