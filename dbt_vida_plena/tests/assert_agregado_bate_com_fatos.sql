-- O agregado de sinistralidade preserva os totais dos fatos (vidas, receita, despesa, apresentado, glosado).
with agregado as (
    select
        sum(qtd_vidas) as vidas,
        sum(receita_emitida) as receita,
        sum(despesa_assistencial) as despesa,
        sum(valor_apresentado) as apresentado,
        sum(valor_glosado) as glosado
    from {{ ref('agg_sinistralidade_mensal') }}
),

fatos as (
    select
        (select sum(qtd_vidas) from {{ ref('fct_carteira_mensal') }}) as vidas,
        (select sum(valor_emitido) from {{ ref('fct_mensalidades') }}) as receita,
        (select sum(valor_aprovado) from {{ ref('fct_utilizacao') }}) as despesa,
        (select sum(valor_apresentado) from {{ ref('fct_utilizacao') }}) as apresentado,
        (select sum(valor_glosado) from {{ ref('fct_utilizacao') }}) as glosado
)

select
    a.vidas as vidas_agregado,
    f.vidas as vidas_fatos,
    a.receita as receita_agregado,
    f.receita as receita_fatos,
    a.despesa as despesa_agregado,
    f.despesa as despesa_fatos
from agregado as a
cross join fatos as f
where a.vidas <> f.vidas
    or abs(a.receita - f.receita) > 0.01
    or abs(a.despesa - f.despesa) > 0.01
    or abs(a.apresentado - f.apresentado) > 0.01
    or abs(a.glosado - f.glosado) > 0.01
