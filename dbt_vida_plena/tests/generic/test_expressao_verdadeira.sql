{#- Falha para cada linha em que a expressão booleana é falsa ou nula (column_name é aceito só para uso em nível de coluna). -#}
{% test expressao_verdadeira(model, expressao, column_name=none) %}

select
    *
from {{ model }}
where not coalesce(({{ expressao }}), false)

{% endtest %}
