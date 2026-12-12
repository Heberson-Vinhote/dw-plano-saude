{#-
    Para cada chave (column_name), as vigências [coluna_inicio, coluna_fim] não podem se sobrepor,
    não podem ter fim antes do início e, com exigir_continuidade, não podem deixar buracos
    (a próxima versão começa no dia seguinte ao fim da anterior). Usado na SCD 2.
-#}
{% test vigencias_sem_sobreposicao(model, column_name, coluna_inicio, coluna_fim, exigir_continuidade=true) %}

with versoes as (
    select
        {{ column_name }} as chave,
        {{ coluna_inicio }} as inicio,
        {{ coluna_fim }} as fim,
        lead({{ coluna_inicio }}) over (partition by {{ column_name }} order by {{ coluna_inicio }}) as proximo_inicio
    from {{ model }}
)

select
    chave,
    inicio,
    fim,
    proximo_inicio
from versoes
where fim < inicio
    or (proximo_inicio is not null and proximo_inicio <= fim)
    {% if exigir_continuidade %}
    or (proximo_inicio is not null and proximo_inicio <> fim + 1)
    {% endif %}

{% endtest %}
