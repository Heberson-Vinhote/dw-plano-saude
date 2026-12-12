-- R03: o fim efetivo do dependente nunca é posterior ao do titular (nulo = ainda ativo).
with cadastro as (
    select distinct
        id_beneficiario,
        id_titular,
        tipo_vinculo,
        data_fim_efetiva
    from {{ ref('dim_beneficiario') }}
)

select
    d.id_beneficiario,
    d.data_fim_efetiva as fim_dependente,
    t.data_fim_efetiva as fim_titular
from cadastro as d
inner join cadastro as t
    on d.id_titular = t.id_beneficiario
where d.tipo_vinculo = 'DEPENDENTE'
    and t.data_fim_efetiva is not null
    and (d.data_fim_efetiva is null or d.data_fim_efetiva > t.data_fim_efetiva)
