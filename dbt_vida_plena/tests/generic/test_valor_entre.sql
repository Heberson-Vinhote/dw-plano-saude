{#-
    Falha para cada linha cujo valor está fora do intervalo [min_valor, max_valor].
    Os limites são expressões SQL (números ou datas: "date '2024-01-01'"); nulos são ignorados.
-#}
{% test valor_entre(model, column_name, min_valor=none, max_valor=none) %}

select
    {{ column_name }} as valor_fora_do_intervalo
from {{ model }}
where {{ column_name }} is not null
    and (
        {% if min_valor is not none %}{{ column_name }} < {{ min_valor }}{% else %}false{% endif %}
        or {% if max_valor is not none %}{{ column_name }} > {{ max_valor }}{% else %}false{% endif %}
    )

{% endtest %}
