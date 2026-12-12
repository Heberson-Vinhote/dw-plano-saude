{#-
    Todo registro de origem que NÃO entrou nos fatos/dimensões, com a fonte e o motivo.
    Grão: um registro de origem rejeitado. Itens de guia rejeitada não são repetidos aqui
    (a rejeição fica na fonte 'guias'); a fonte 'guia_itens' traz só rejeições do próprio item.
-#}
with beneficiarios as (
    select
        'beneficiarios' as fonte,
        id_beneficiario as chave_registro,
        motivo_rejeicao as motivo
    from {{ ref('int_beneficiarios__vigencia') }}
    where not fl_valido
),

movimentacoes as (
    select
        'movimentacoes_plano' as fonte,
        id_movimentacao as chave_registro,
        motivo_rejeicao as motivo
    from {{ ref('int_movimentacoes__validada') }}
    where not fl_valido
),

guias as (
    select
        'guias' as fonte,
        numero_guia as chave_registro,
        motivo_rejeicao as motivo
    from {{ ref('int_guias__enriquecida') }}
    where not fl_valida
),

itens as (
    select
        'guia_itens' as fonte,
        chave_item as chave_registro,
        motivo_rejeicao as motivo
    from {{ ref('int_utilizacao__validada') }}
    where not fl_valido
        and fonte_rejeicao = 'guia_itens'
),

mensalidades as (
    select
        'mensalidades' as fonte,
        id_mensalidade as chave_registro,
        motivo_rejeicao as motivo
    from {{ ref('int_mensalidades__validada') }}
    where not fl_valida
),

unido as (
    select * from beneficiarios
    union all
    select * from movimentacoes
    union all
    select * from guias
    union all
    select * from itens
    union all
    select * from mensalidades
),

final as (
    select
        {{ gerar_sk(['fonte', 'chave_registro']) }} as rejeicao_sk,
        fonte,
        chave_registro,
        motivo,
        cast(current_date as date) as data_carga
    from unido
)

select * from final
