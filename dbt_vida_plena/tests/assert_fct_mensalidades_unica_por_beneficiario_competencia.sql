-- Grão da fct_mensalidades: no máximo uma mensalidade por beneficiário e competência.
select
    id_beneficiario,
    competencia_sk,
    count(*) as qtd
from {{ ref('fct_mensalidades') }}
group by id_beneficiario, competencia_sk
having count(*) > 1
