-- R10: nenhum item que chegou ao fato pode ter glosa negativa, glosa maior que o apresentado,
-- apresentado não positivo, quantidade < 1 ou aprovado diferente de apresentado − glosado.
{{ config(severity = 'error') }}

select
    numero_guia,
    seq_item,
    quantidade,
    valor_apresentado,
    valor_glosado,
    valor_aprovado
from {{ ref('fct_utilizacao') }}
where valor_glosado < 0
    or valor_glosado > valor_apresentado
    or valor_apresentado <= 0
    or quantidade < 1
    or abs(valor_aprovado - (valor_apresentado - valor_glosado)) > 0.01
