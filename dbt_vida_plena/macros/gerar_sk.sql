{#-
    Chave substituta = md5 da chave natural (colunas separadas por '|').
    Nulo vira o marcador '#NULO#' antes da concatenação: concat_ws ignora nulos, e sem o marcador
    ('A', null) e (null, 'A') gerariam a mesma chave. Para valores não nulos a chave não muda.
    Ex.: {{ gerar_sk(['id_beneficiario', 'valido_de']) }}
-#}
{% macro gerar_sk(colunas) -%}
    md5(concat_ws('|', {%- for coluna in colunas %} coalesce(cast({{ coluna }} as varchar), '#NULO#'){{ "," if not loop.last }}{%- endfor %}))
{%- endmacro %}
