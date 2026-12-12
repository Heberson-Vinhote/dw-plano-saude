-- Q08. Qual a taxa de inadimplência por competência e tipo de contratação?
-- Taxa = Σ valor em aberto das mensalidades inadimplentes (R09) ÷ Σ valor emitido, na data de corte.
-- Competências agrupadas por trimestre para caber em uma tabela; um tipo de contratação por coluna.
with base as (
    select
        t.ano || '-T' || t.trimestre as trimestre,
        c.tipo_contratacao,
        m.valor_emitido,
        case when m.fl_inadimplente then m.valor_em_aberto else 0 end as valor_inadimplente
    from {{ ref('fct_mensalidades') }} as m
    inner join {{ ref('dim_tempo') }} as t
        on m.competencia_sk = t.data_sk
    inner join {{ ref('dim_plano') }} as c
        on m.plano_sk = c.plano_sk
)

select
    trimestre,
    round(100 * sum(valor_inadimplente) filter (where tipo_contratacao = 'INDIVIDUAL')
        / sum(valor_emitido) filter (where tipo_contratacao = 'INDIVIDUAL'), 2) as individual_pct,
    round(100 * sum(valor_inadimplente) filter (where tipo_contratacao = 'COLETIVO_EMPRESARIAL')
        / sum(valor_emitido) filter (where tipo_contratacao = 'COLETIVO_EMPRESARIAL'), 2) as coletivo_empresarial_pct,
    round(100 * sum(valor_inadimplente) filter (where tipo_contratacao = 'COLETIVO_ADESAO')
        / sum(valor_emitido) filter (where tipo_contratacao = 'COLETIVO_ADESAO'), 2) as coletivo_adesao_pct,
    round(100 * sum(valor_inadimplente) / sum(valor_emitido), 2) as operadora_pct,
    round(sum(valor_inadimplente), 2) as valor_inadimplente
from base
group by trimestre
order by trimestre
