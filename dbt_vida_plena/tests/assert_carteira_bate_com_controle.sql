-- B25: ativos, entradas e saídas por competência (inclusive dez/2025) batem com o arquivo de
-- controle que o gerador escreveu a partir do cadastro "verdadeiro".
with observado as (
    select
        competencia_sk,
        count(*) as qtd_ativos,
        count(*) filter (where fl_entrada) as qtd_entradas,
        count(*) filter (where fl_saida) as qtd_saidas
    from {{ ref('fct_carteira_mensal') }}
    group by competencia_sk
),

esperado as (
    select
        {{ data_sk('data_competencia') }} as competencia_sk,
        qtd_ativos_esperados,
        qtd_entradas_esperadas,
        qtd_saidas_esperadas
    from {{ ref('stg_controle__carteira_esperada') }}
)

select
    coalesce(e.competencia_sk, o.competencia_sk) as competencia_sk,
    e.qtd_ativos_esperados,
    o.qtd_ativos,
    e.qtd_entradas_esperadas,
    o.qtd_entradas,
    e.qtd_saidas_esperadas,
    o.qtd_saidas
from esperado as e
full outer join observado as o
    on e.competencia_sk = o.competencia_sk
where e.competencia_sk is null
    or o.competencia_sk is null
    or e.qtd_ativos_esperados <> o.qtd_ativos
    or e.qtd_entradas_esperadas <> o.qtd_entradas
    or e.qtd_saidas_esperadas <> o.qtd_saidas
