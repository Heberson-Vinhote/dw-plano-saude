-- Q11. Qual o prazo médio de pagamento aos prestadores por tipo de prestador?
-- Prazo = data de pagamento − data de apresentação, em dias, dos itens pagos.
select
    p.tipo_prestador,
    count(*) as itens_pagos,
    round(avg(u.dias_ate_pagamento), 1) as prazo_medio_dias,
    cast(median(u.dias_ate_pagamento) as integer) as prazo_mediano_dias,
    max(u.dias_ate_pagamento) as prazo_maximo_dias,
    round(100.0 * count(*) filter (where u.dias_ate_pagamento <= 30) / count(*), 1) as pct_pago_em_ate_30_dias
from {{ ref('fct_utilizacao') }} as u
inner join {{ ref('dim_prestador') }} as p
    on u.prestador_sk = p.prestador_sk
where u.status_item = 'PAGO'
group by p.tipo_prestador
order by prazo_medio_dias desc, p.tipo_prestador
