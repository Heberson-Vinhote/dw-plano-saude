-- B25: cada (fonte, motivo) REJEITAR/AJUSTAR do manifesto aparece nas tabelas de auditoria
-- com a mesma quantidade, e nada aparece na auditoria sem estar no manifesto.
with esperado as (
    select
        fonte,
        motivo,
        sum(qtd_esperada) as qtd_esperada
    from {{ ref('stg_controle__casos_borda_esperados') }}
    where tratamento in ('REJEITAR', 'AJUSTAR')
    group by fonte, motivo
),

observado as (
    select fonte, motivo, count(*) as qtd_observada
    from {{ ref('audit_registros_rejeitados') }}
    group by fonte, motivo
    union all
    select fonte, motivo, count(*) as qtd_observada
    from {{ ref('audit_ajustes') }}
    group by fonte, motivo
)

select
    coalesce(e.fonte, o.fonte) as fonte,
    coalesce(e.motivo, o.motivo) as motivo,
    e.qtd_esperada,
    o.qtd_observada
from esperado as e
full outer join observado as o
    on e.fonte = o.fonte
    and e.motivo = o.motivo
where coalesce(e.qtd_esperada, -1) <> coalesce(o.qtd_observada, -1)
