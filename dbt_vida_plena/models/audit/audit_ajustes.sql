{#-
    Correções aplicadas com regra explícita (tratamento AJUSTAR do plano):
    - E01/E02/E03: linhas duplicadas descartadas na deduplicação do staging (uma linha por cópia removida);
    - E04: data_fim_efetiva do dependente trocada pelo cancelamento do titular (R03).
-#}
with duplicatas_beneficiarios as (
    select
        'beneficiarios' as fonte,
        id_beneficiario as chave_registro,
        'DUPLICATA_BENEFICIARIO' as motivo,
        'Mantida a linha de data_atualizacao mais recente' as descricao,
        cast(null as varchar) as valor_original,
        cast(data_atualizacao as varchar) as valor_ajustado,
        unnest(range(1, qtd_linhas_origem)) as copia
    from {{ ref('stg_origem__beneficiarios') }}
    where qtd_linhas_origem > 1
),

duplicatas_guias as (
    select
        'guias' as fonte,
        numero_guia as chave_registro,
        'DUPLICATA_GUIA' as motivo,
        'Guia duplicada exata: mantida uma linha' as descricao,
        cast(null as varchar) as valor_original,
        cast(null as varchar) as valor_ajustado,
        unnest(range(1, qtd_linhas_origem)) as copia
    from {{ ref('stg_origem__guias') }}
    where qtd_linhas_origem > 1
),

duplicatas_itens as (
    select
        'guia_itens' as fonte,
        chave_item as chave_registro,
        'DUPLICATA_ITEM' as motivo,
        'Item duplicado exato: mantida uma linha' as descricao,
        cast(null as varchar) as valor_original,
        cast(null as varchar) as valor_ajustado,
        unnest(range(1, qtd_linhas_origem)) as copia
    from {{ ref('stg_origem__guia_itens') }}
    where qtd_linhas_origem > 1
),

fim_pelo_titular as (
    select
        'beneficiarios' as fonte,
        id_beneficiario as chave_registro,
        'DEPENDENTE_SEM_TITULAR_ATIVO' as motivo,
        'data_fim_efetiva = data de cancelamento do titular (R03)' as descricao,
        cast(data_cancelamento_origem as varchar) as valor_original,
        cast(data_fim_efetiva as varchar) as valor_ajustado,
        cast(1 as bigint) as copia
    from {{ ref('int_beneficiarios__vigencia') }}
    where fl_ajuste_fim_pelo_titular
        and fl_valido
),

unido as (
    select * from duplicatas_beneficiarios
    union all
    select * from duplicatas_guias
    union all
    select * from duplicatas_itens
    union all
    select * from fim_pelo_titular
),

final as (
    select
        {{ gerar_sk(['fonte', 'chave_registro', 'motivo', 'copia']) }} as ajuste_sk,
        fonte,
        chave_registro,
        motivo,
        descricao,
        valor_original,
        valor_ajustado,
        cast(current_date as date) as data_carga
    from unido
)

select * from final
