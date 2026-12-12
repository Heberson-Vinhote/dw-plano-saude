-- R08: valor emitido = preço do plano vigente na competência para a faixa do beneficiário
-- (tolerância R$ 0,01). Faixa 0 (nascimento nulo, E18) não tem preço na tabela e fica de fora.
with mensalidades as (
    select
        f.id_mensalidade,
        f.valor_emitido,
        p.cod_plano,
        fe.codigo_faixa,
        t.data as data_competencia
    from {{ ref('fct_mensalidades') }} as f
    inner join {{ ref('dim_plano') }} as p
        on f.plano_sk = p.plano_sk
    inner join {{ ref('dim_faixa_etaria') }} as fe
        on f.faixa_etaria_sk = fe.faixa_etaria_sk
    inner join {{ ref('dim_tempo') }} as t
        on f.competencia_sk = t.data_sk
    where fe.codigo_faixa <> 0
)

select
    m.id_mensalidade,
    m.cod_plano,
    m.codigo_faixa,
    m.valor_emitido,
    tp.valor_mensalidade
from mensalidades as m
left join {{ ref('stg_origem__tabela_precos') }} as tp
    on m.cod_plano = tp.cod_plano
    and m.codigo_faixa = tp.codigo_faixa
    and m.data_competencia between tp.vigencia_inicio and tp.vigencia_fim
where tp.valor_mensalidade is null
    or abs(m.valor_emitido - tp.valor_mensalidade) > 0.01
