{#- Chave inteira AAAAMMDD para dim_tempo; nula se a data for nula. -#}
{% macro data_sk(coluna) -%}
    cast(strftime({{ coluna }}, '%Y%m%d') as integer)
{%- endmacro %}
