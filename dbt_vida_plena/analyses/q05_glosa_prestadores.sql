-- Q05. Quais prestadores têm a maior taxa de glosa (com volume relevante)?
-- Taxa de glosa = Σ glosado ÷ Σ apresentado; só prestadores com ≥ R$ 50 mil apresentados no período.
-- O membro desconhecido ('-1') fica de fora: não é um prestador real.
select
    p.id_prestador,
    p.nome,
    p.tipo_prestador,
    count(distinct u.numero_guia) as qtd_guias,
    round(sum(u.valor_apresentado), 2) as valor_apresentado,
    round(sum(u.valor_glosado), 2) as valor_glosado,
    round(100 * sum(u.valor_glosado) / sum(u.valor_apresentado), 2) as taxa_glosa_pct
from {{ ref('fct_utilizacao') }} as u
inner join {{ ref('dim_prestador') }} as p
    on u.prestador_sk = p.prestador_sk
where p.id_prestador <> '-1'
group by p.id_prestador, p.nome, p.tipo_prestador
having sum(u.valor_apresentado) >= 50000
order by taxa_glosa_pct desc, valor_glosado desc, id_prestador
limit 10
