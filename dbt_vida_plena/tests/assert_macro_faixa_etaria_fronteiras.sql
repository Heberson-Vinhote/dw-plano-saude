-- R06: a macro de faixa etária acerta as fronteiras (véspera e dia do aniversário, 29/02 e nascimento nulo).
with casos as (
    select * from (
        values
            (date '2006-03-15', date '2025-03-14', 1),  -- 18 anos na véspera dos 19
            (date '2006-03-15', date '2025-03-15', 2),  -- 19 anos no dia
            (date '2001-06-30', date '2024-06-29', 2),  -- 22 anos
            (date '2001-06-30', date '2025-06-30', 3),  -- 24 anos
            (date '1966-01-01', date '2024-12-31', 9),  -- 58 anos
            (date '1966-01-01', date '2025-01-01', 10), -- 59 anos
            (date '2000-02-29', date '2019-02-28', 1),  -- 29/02: 18 anos até 28/02
            (date '2000-02-29', date '2019-03-01', 2),  -- 29/02: completa 19 em 01/03
            (cast(null as date), date '2025-01-01', 0)  -- nascimento nulo → NAO_INFORMADA
    ) as t(data_nascimento, data_evento, faixa_esperada)
)

select
    data_nascimento,
    data_evento,
    faixa_esperada,
    {{ faixa_etaria('data_nascimento', 'data_evento') }} as faixa_calculada
from casos
where {{ faixa_etaria('data_nascimento', 'data_evento') }} <> faixa_esperada
