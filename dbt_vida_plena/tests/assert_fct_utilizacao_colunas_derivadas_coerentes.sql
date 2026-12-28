-- Coerência interna de fct_utilizacao: as colunas derivadas batem com as chaves de data e os valores da própria linha.
-- Uma linha por violação (numero_guia, seq_item, regra):
-- - UNITARIO: valor_unitario_apresentado = valor_apresentado / quantidade (tolerância R$ 0,01, porque o valor
--   unitário é arredondado a centavos e itens com quantidade par caem no meio centavo);
-- - DIAS_ATE_PAGAMENTO: dias_ate_pagamento = dias entre apresentação e pagamento, nulo se e só se não houve pagamento;
-- - APRESENTACAO_ANTES_ATENDIMENTO: a guia não é apresentada antes do atendimento (R12 vista no fato).
-- As datas vêm da dim_tempo pelo *_sk (o relationships já garante que cada chave existe).
-- Pega chave de data trocada (ex.: data_apresentacao_sk montada com a data do atendimento) e derivada calculada com a
-- coluna errada (ex.: unitário pelo valor aprovado), que hoje passam pelo dbt build e não mudam as respostas.
-- Não depende do manifesto do gerador (valeria com dados reais).
-- Limites: confere a coerência da linha consigo mesma, não se as datas e os valores de origem estão certos.
{{ config(severity = 'error') }}

with itens as (
    select
        u.numero_guia,
        u.seq_item,
        u.quantidade,
        u.valor_apresentado,
        u.valor_unitario_apresentado,
        u.dias_ate_pagamento,
        ta.data as data_atendimento,
        tr.data as data_apresentacao,
        tp.data as data_pagamento
    from {{ ref('fct_utilizacao') }} as u
    left join {{ ref('dim_tempo') }} as ta
        on u.data_atendimento_sk = ta.data_sk
    left join {{ ref('dim_tempo') }} as tr
        on u.data_apresentacao_sk = tr.data_sk
    left join {{ ref('dim_tempo') }} as tp
        on u.data_pagamento_sk = tp.data_sk
),

violacoes as (
    select
        numero_guia,
        seq_item,
        'UNITARIO' as regra,
        cast(valor_unitario_apresentado as varchar) as observado,
        cast(valor_apresentado / quantidade as varchar) as esperado
    from itens
    where abs(valor_unitario_apresentado - valor_apresentado / quantidade) > 0.01

    union all

    select
        numero_guia,
        seq_item,
        'DIAS_ATE_PAGAMENTO' as regra,
        cast(dias_ate_pagamento as varchar) as observado,
        cast(date_diff('day', data_apresentacao, data_pagamento) as varchar) as esperado
    from itens
    where dias_ate_pagamento is distinct from date_diff('day', data_apresentacao, data_pagamento)

    union all

    select
        numero_guia,
        seq_item,
        'APRESENTACAO_ANTES_ATENDIMENTO' as regra,
        cast(data_apresentacao as varchar) as observado,
        cast(data_atendimento as varchar) as esperado
    from itens
    where data_apresentacao < data_atendimento
)

select
    numero_guia,
    seq_item,
    regra,
    observado,
    esperado
from violacoes
