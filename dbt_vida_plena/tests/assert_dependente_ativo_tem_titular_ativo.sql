-- R02 + R03: todo dependente na carteira de um mês tem o titular na carteira do mesmo mês.
with carteira as (
    select
        f.id_beneficiario,
        f.competencia_sk,
        b.tipo_vinculo,
        b.id_titular
    from {{ ref('fct_carteira_mensal') }} as f
    inner join {{ ref('dim_beneficiario') }} as b
        on f.beneficiario_sk = b.beneficiario_sk
)

select
    d.id_beneficiario,
    d.id_titular,
    d.competencia_sk
from carteira as d
left join carteira as t
    on d.id_titular = t.id_beneficiario
    and d.competencia_sk = t.competencia_sk
where d.tipo_vinculo = 'DEPENDENTE'
    and t.id_beneficiario is null
