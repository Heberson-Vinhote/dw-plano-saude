{#- Contratos com a empresa contratante desnormalizada (estrela, não floco de neve). SCD tipo 1 + membro desconhecido '-1'. -#}
with contratos as (
    select * from {{ ref('stg_origem__contratos') }}
),

empresas as (
    select * from {{ ref('stg_origem__empresas') }}
),

conhecidos as (
    select
        {{ gerar_sk(['c.id_contrato']) }} as contrato_sk,
        c.id_contrato,
        c.tipo_contratacao,
        c.data_inicio,
        c.data_fim,
        c.status,
        c.cnpj_contratante,
        coalesce(e.razao_social, 'Pessoa física (contrato individual)') as razao_social,
        e.nome_fantasia,
        coalesce(e.porte, 'NAO_SE_APLICA') as porte,
        coalesce(e.setor, 'NAO_SE_APLICA') as setor,
        e.uf as uf_contratante
    from contratos as c
    left join empresas as e
        on c.cnpj_contratante = e.cnpj
),

desconhecido as (
    select
        '-1' as contrato_sk,
        '-1' as id_contrato,
        'NAO_INFORMADO' as tipo_contratacao,
        cast(null as date) as data_inicio,
        cast(null as date) as data_fim,
        'NAO_INFORMADO' as status,
        cast(null as varchar) as cnpj_contratante,
        'Não informado' as razao_social,
        cast(null as varchar) as nome_fantasia,
        'NAO_INFORMADO' as porte,
        'NAO_INFORMADO' as setor,
        cast(null as varchar) as uf_contratante
),

unido as (
    select * from conhecidos
    union all
    select * from desconhecido
),

final as (
    select
        contrato_sk,
        id_contrato,
        tipo_contratacao,
        data_inicio,
        data_fim,
        status,
        cnpj_contratante,
        razao_social,
        nome_fantasia,
        porte,
        setor,
        uf_contratante
    from unido
)

select * from final
