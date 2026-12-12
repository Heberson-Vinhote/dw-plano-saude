{#- Cada chave (column_name) precisa ter exatamente uma linha com a flag de versão atual verdadeira. -#}
{% test uma_versao_atual(model, column_name, coluna_flag='fl_versao_atual') %}

select
    {{ column_name }} as chave,
    count(*) filter (where {{ coluna_flag }}) as qtd_versoes_atuais
from {{ model }}
group by {{ column_name }}
having count(*) filter (where {{ coluna_flag }}) <> 1

{% endtest %}
