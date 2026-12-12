{#- Unicidade de uma chave composta (substitui dbt_utils.unique_combination_of_columns). -#}
{% test combinacao_unica(model, colunas) %}

select
    {{ colunas | join(', ') }},
    count(*) as qtd_linhas
from {{ model }}
group by {{ colunas | join(', ') }}
having count(*) > 1

{% endtest %}
