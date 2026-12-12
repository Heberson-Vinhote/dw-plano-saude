with importacao as (
    select * from {{ source('origem', 'prestadores') }}
),

transformacao as (
    select
        upper(trim(id_prestador)) as id_prestador,
        regexp_replace(cnpj_cpf, '[^0-9]', '', 'g') as cnpj_cpf,
        trim(regexp_replace(nome, '\s+', ' ', 'g')) as nome,
        upper(trim(tipo_prestador)) as tipo_prestador,
        nullif(upper(trim(especialidade)), '') as especialidade,
        upper(trim(uf)) as uf,
        trim(municipio) as municipio,
        try_cast(data_credenciamento as date) as data_credenciamento,
        try_cast(data_descredenciamento as date) as data_descredenciamento,
        cnpj_cpf as cnpj_cpf_origem,
        nome as nome_origem,
        uf as uf_origem
    from importacao
),

final as (
    select
        id_prestador,
        cnpj_cpf,
        nome,
        tipo_prestador,
        especialidade,
        uf,
        municipio,
        data_credenciamento,
        data_descredenciamento,
        (
            cnpj_cpf is distinct from cnpj_cpf_origem
            or nome is distinct from nome_origem
            or uf is distinct from uf_origem
        ) as fl_texto_padronizado
    from transformacao
)

select * from final
