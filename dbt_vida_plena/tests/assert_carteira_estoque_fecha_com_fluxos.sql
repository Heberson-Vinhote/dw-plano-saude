-- RV17: o estoque da carteira fecha com os fluxos. Como fl_saida marca o último mês ativo, quem sai em m−1
-- deixa a carteira em m: ativos(m) − ativos(m−1) = entradas(m) − último mês ativo(m−1).
-- Não depende do manifesto do gerador (valeria com dados reais): pega flag de entrada ou saída errada,
-- beneficiário com "buraco" na sequência de meses e competência inteira faltando. Os meses esperados vêm da
-- dim_tempo (dia 1 de cada mês do período), com left join da carteira: mês sem nenhum ativo falha, inclusive o
-- primeiro. A primeira competência não tem mês anterior, então só é conferida por ter ativos.
-- Limites: a identidade é por contagem, então erros que se compensam no mesmo mês (uma entrada a mais e um
-- buraco a menos) passam; e o fl_saida do último mês do período não tem mês seguinte e não é conferido aqui.
with competencias as (
    select data_sk as competencia_sk
    from {{ ref('dim_tempo') }}
    where dia = 1
        and data between {{ inicio_periodo() }} and cast(date_trunc('month', {{ fim_periodo() }}) as date)
),

mensal as (
    select
        m.competencia_sk,
        count(c.id_beneficiario) as qtd_ativos,
        count(c.id_beneficiario) filter (where c.fl_entrada) as qtd_entradas,
        count(c.id_beneficiario) filter (where c.fl_saida) as qtd_ultimo_mes_ativo
    from competencias as m
    left join {{ ref('fct_carteira_mensal') }} as c
        on m.competencia_sk = c.competencia_sk
    group by m.competencia_sk
),

com_mes_anterior as (
    select
        competencia_sk,
        qtd_ativos,
        qtd_entradas,
        lag(qtd_ativos) over (order by competencia_sk) as qtd_ativos_mes_anterior,
        lag(qtd_ultimo_mes_ativo) over (order by competencia_sk) as qtd_saidas
    from mensal
)

select
    competencia_sk,
    qtd_ativos_mes_anterior,
    qtd_entradas,
    qtd_saidas,
    qtd_ativos,
    qtd_ativos - qtd_ativos_mes_anterior as variacao_observada,
    qtd_entradas - qtd_saidas as variacao_pelos_fluxos
from com_mes_anterior
where qtd_ativos = 0
    or (
        qtd_ativos_mes_anterior is not null
        and qtd_ativos - qtd_ativos_mes_anterior <> qtd_entradas - qtd_saidas
    )
