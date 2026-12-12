-- LGPD: nenhuma coluna de CPF em claro nos marts e nenhum CPF mascarado com 11 dígitos visíveis.
with colunas_proibidas as (
    select
        table_name as origem,
        column_name as detalhe
    from information_schema.columns
    where table_schema = 'marts'
        and lower(column_name) like '%cpf%'
        and lower(column_name) <> 'cpf_mascarado'
),

valores_suspeitos as (
    select
        'dim_beneficiario' as origem,
        cpf_mascarado as detalhe
    from {{ ref('dim_beneficiario') }}
    where length(regexp_replace(cpf_mascarado, '[^0-9]', '', 'g')) > 6
)

select origem, detalhe from colunas_proibidas
union all
select origem, detalhe from valores_suspeitos
