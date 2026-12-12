{#-
    R06 — idade completa na data do evento e faixa etária da RN 63.
    Quem nasceu em 29/02 completa anos em 01/03 nos anos não bissextos.
-#}
{% macro idade_completa(data_nascimento, data_evento) -%}
    (
        year({{ data_evento }}) - year({{ data_nascimento }})
        - case
            when month({{ data_evento }}) < month({{ data_nascimento }})
                or (month({{ data_evento }}) = month({{ data_nascimento }}) and day({{ data_evento }}) < day({{ data_nascimento }}))
                then 1
            else 0
        end
    )
{%- endmacro %}

{#- Código da faixa RN 63: 1 (0 a 18) … 10 (59 ou mais); 0 = NAO_INFORMADA (nascimento nulo). -#}
{% macro faixa_etaria(data_nascimento, data_evento) -%}
    case
        when {{ data_nascimento }} is null or {{ data_evento }} is null then 0
        when {{ idade_completa(data_nascimento, data_evento) }} <= 18 then 1
        when {{ idade_completa(data_nascimento, data_evento) }} <= 23 then 2
        when {{ idade_completa(data_nascimento, data_evento) }} <= 28 then 3
        when {{ idade_completa(data_nascimento, data_evento) }} <= 33 then 4
        when {{ idade_completa(data_nascimento, data_evento) }} <= 38 then 5
        when {{ idade_completa(data_nascimento, data_evento) }} <= 43 then 6
        when {{ idade_completa(data_nascimento, data_evento) }} <= 48 then 7
        when {{ idade_completa(data_nascimento, data_evento) }} <= 53 then 8
        when {{ idade_completa(data_nascimento, data_evento) }} <= 58 then 9
        else 10
    end
{%- endmacro %}
