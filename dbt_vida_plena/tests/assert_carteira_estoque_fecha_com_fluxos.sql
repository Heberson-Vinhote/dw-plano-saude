-- RV17: o estoque da carteira fecha com os fluxos. Como fl_saida marca o último mês ativo, quem sai em m−1
-- deixa a carteira em m: ativos(m) − ativos(m−1) = entradas(m) − último mês ativo(m−1).
-- Não depende do manifesto do gerador (valeria com dados reais): pega flag de entrada ou saída errada e
-- beneficiário com "buraco" na sequência de meses. A primeira competência não tem mês anterior e fica de fora.
with mensal as (
    select
        competencia_sk,
        count(*) as qtd_ativos,
        count(*) filter (where fl_entrada) as qtd_entradas,
        count(*) filter (where fl_saida) as qtd_ultimo_mes_ativo
    from {{ ref('fct_carteira_mensal') }}
    group by competencia_sk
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
where qtd_ativos_mes_anterior is not null
    and qtd_ativos - qtd_ativos_mes_anterior <> qtd_entradas - qtd_saidas
