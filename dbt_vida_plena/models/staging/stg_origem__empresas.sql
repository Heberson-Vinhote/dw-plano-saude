with importacao as (
    select * from {{ source('origem', 'empresas') }}
),

transformacao as (
    select
        regexp_replace(cnpj, '[^0-9]', '', 'g') as cnpj,
        trim(regexp_replace(razao_social, '\s+', ' ', 'g')) as razao_social,
        trim(regexp_replace(nome_fantasia, '\s+', ' ', 'g')) as nome_fantasia,
        upper(trim(porte)) as porte,
        upper(trim(setor)) as setor,
        upper(trim(uf)) as uf,
        trim(municipio) as municipio,
        cnpj as cnpj_origem,
        razao_social as razao_social_origem,
        uf as uf_origem
    from importacao
),

final as (
    select
        cnpj,
        razao_social,
        nome_fantasia,
        porte,
        setor,
        uf,
        municipio,
        (
            cnpj is distinct from cnpj_origem
            or razao_social is distinct from razao_social_origem
            or uf is distinct from uf_origem
        ) as fl_texto_padronizado
    from transformacao
)

select * from final
