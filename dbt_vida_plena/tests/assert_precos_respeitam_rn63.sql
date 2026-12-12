-- R07 (RN 63): para cada plano e vigência, preço da 10ª faixa ≤ 6 × 1ª faixa e
-- variação acumulada da 7ª para a 10ª ≤ variação acumulada da 1ª para a 7ª.
with pivotado as (
    select
        cod_plano,
        vigencia_inicio,
        max(case when codigo_faixa = 1 then valor_mensalidade end) as preco_f1,
        max(case when codigo_faixa = 7 then valor_mensalidade end) as preco_f7,
        max(case when codigo_faixa = 10 then valor_mensalidade end) as preco_f10,
        count(distinct codigo_faixa) as qtd_faixas
    from {{ ref('stg_origem__tabela_precos') }}
    group by cod_plano, vigencia_inicio
)

select
    cod_plano,
    vigencia_inicio,
    preco_f1,
    preco_f7,
    preco_f10,
    qtd_faixas
from pivotado
where qtd_faixas <> 10
    or preco_f10 > 6 * preco_f1
    or (preco_f10 - preco_f7) / preco_f7 > (preco_f7 - preco_f1) / preco_f1
