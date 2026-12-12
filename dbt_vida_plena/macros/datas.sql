{#- Datas do período e de corte, lidas das vars do projeto. -#}
{% macro inicio_periodo() -%} date '{{ var("inicio_periodo") }}' {%- endmacro %}
{% macro fim_periodo() -%} date '{{ var("fim_periodo") }}' {%- endmacro %}
{% macro data_corte() -%} date '{{ var("data_corte") }}' {%- endmacro %}

{#- Último dia do mês de uma data. -#}
{% macro ultimo_dia_mes(coluna) -%}
    last_day({{ coluna }})
{%- endmacro %}
