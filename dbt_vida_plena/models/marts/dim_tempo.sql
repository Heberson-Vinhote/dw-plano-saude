{#- Calendário diário de 2023-01-01 a 2026-12-31 (tipo 0), com feriados nacionais do seed. -#}
with datas as (
    select
        cast(dia as date) as data
    from generate_series(date '2023-01-01', date '2026-12-31', interval 1 day) as t(dia)
),

feriados as (
    select
        data,
        descricao
    from {{ ref('seed_feriados_nacionais') }}
    where tipo = 'FERIADO'
),

final as (
    select
        {{ data_sk('d.data') }} as data_sk,
        d.data,
        cast(year(d.data) as integer) as ano,
        cast(quarter(d.data) as integer) as trimestre,
        cast(month(d.data) as integer) as mes,
        ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'][month(d.data)] as nome_mes,
        strftime(d.data, '%Y-%m') as ano_mes,
        cast(day(d.data) as integer) as dia,
        cast(isodow(d.data) as integer) as dia_semana,
        ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo'][isodow(d.data)] as nome_dia_semana,
        isodow(d.data) in (6, 7) as fl_fim_de_semana,
        f.data is not null as fl_feriado_nacional,
        f.descricao as nome_feriado,
        cast(date_trunc('month', d.data) as date) as primeiro_dia_mes,
        last_day(d.data) as ultimo_dia_mes,
        cast(day(last_day(d.data)) as integer) as dias_no_mes
    from datas as d
    left join feriados as f
        on d.data = f.data
)

select * from final
