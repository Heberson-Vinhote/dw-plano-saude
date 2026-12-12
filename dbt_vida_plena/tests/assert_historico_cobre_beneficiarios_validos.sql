-- SCD 2: cada beneficiário válido tem tantas versões na dim_beneficiario quanto movimentações válidas.
with movimentacoes as (
    select
        id_beneficiario,
        count(*) as qtd_movimentacoes
    from {{ ref('int_movimentacoes__validada') }}
    where fl_valido
    group by id_beneficiario
),

validos as (
    select id_beneficiario
    from {{ ref('int_beneficiarios__vigencia') }}
    where fl_valido
),

versoes as (
    select
        id_beneficiario,
        count(*) as qtd_versoes
    from {{ ref('dim_beneficiario') }}
    group by id_beneficiario
)

select
    coalesce(v.id_beneficiario, d.id_beneficiario) as id_beneficiario,
    m.qtd_movimentacoes,
    d.qtd_versoes
from validos as v
full outer join versoes as d
    on v.id_beneficiario = d.id_beneficiario
left join movimentacoes as m
    on coalesce(v.id_beneficiario, d.id_beneficiario) = m.id_beneficiario
where v.id_beneficiario is null
    or d.id_beneficiario is null
    or coalesce(m.qtd_movimentacoes, 0) <> d.qtd_versoes
