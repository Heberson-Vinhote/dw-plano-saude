-- Grão da fct_carteira_mensal: uma linha por beneficiário ativo por competência.
select
    id_beneficiario,
    competencia_sk,
    count(*) as qtd
from {{ ref('fct_carteira_mensal') }}
group by id_beneficiario, competencia_sk
having count(*) > 1
