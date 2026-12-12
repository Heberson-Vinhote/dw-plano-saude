-- A despesa pré-agregada na carteira = valor aprovado dos atendimentos dentro da vigência (tolerância R$ 1,00).
with carteira as (
    select sum(valor_despesa_assistencial) as despesa
    from {{ ref('fct_carteira_mensal') }}
),

utilizacao as (
    select sum(valor_aprovado) as despesa
    from {{ ref('fct_utilizacao') }}
    where not fl_atendimento_fora_vigencia
)

select
    c.despesa as despesa_carteira,
    u.despesa as despesa_utilizacao
from carteira as c
cross join utilizacao as u
where abs(c.despesa - u.despesa) > 1.00
