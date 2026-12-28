-- Coerência interna de fct_utilizacao: as colunas derivadas batem com as chaves de data e os valores da própria linha.
-- Uma linha por violação (numero_guia, seq_item, regra):
-- - UNITARIO: valor_unitario_apresentado = valor_apresentado / quantidade, e não nulo. Tolerância de meio centavo
--   (R$ 0,005), porque o valor unitário é arredondado a centavos e itens com quantidade par caem no meio centavo; a
--   folga de 1e-6 só cobre o ruído do double na divisão. Assim, truncar em vez de arredondar também falha;
-- - DIAS_ATE_PAGAMENTO: dias_ate_pagamento = dias entre apresentação e pagamento, nulo se e só se não houve pagamento;
-- - APRESENTACAO_ANTES_ATENDIMENTO: a guia não é apresentada antes do atendimento (R12 vista no fato). As duas chaves
--   são not_null, então data nula aqui só aparece por chave sem par na dim_tempo, e isso também falha.
-- As datas vêm da dim_tempo pelo *_sk (left join; o relationships confere a existência da chave, e este teste também
-- falha quando uma chave de atendimento ou de apresentação não tem par).
-- Pega chave de data trocada (ex.: data_apresentacao_sk montada com a data do atendimento), derivada calculada com a
-- coluna errada (ex.: unitário pelo valor aprovado) e unitário nulo, que hoje passam pelo dbt build e não mudam as
-- respostas.
-- Não depende do manifesto do gerador (valeria com dados reais).
-- Limites: confere a coerência da linha consigo mesma, não se as datas e os valores de origem estão certos. Uma
-- data_pagamento_sk sem par num item pago falha no DIAS_ATE_PAGAMENTO; num item sem pagamento, a chave é nula e não
-- há o que conferir.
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
        coalesce(cast(valor_unitario_apresentado as varchar), 'nulo') as observado,
        cast(valor_apresentado / quantidade as varchar) as esperado
    from itens
    where valor_unitario_apresentado is null
        or abs(valor_unitario_apresentado - valor_apresentado / quantidade) > 0.005 + 1e-6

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
        coalesce(cast(data_apresentacao as varchar), 'sem par na dim_tempo') as observado,
        coalesce(cast(data_atendimento as varchar), 'sem par na dim_tempo') as esperado
    from itens
    where data_apresentacao < data_atendimento
        or data_apresentacao is null
        or data_atendimento is null
)

select
    numero_guia,
    seq_item,
    regra,
    observado,
    esperado
from violacoes
