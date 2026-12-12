{#-
    Cadastro de beneficiários:
    - E01: a origem pode trazer o mesmo id_beneficiario mais de uma vez; fica a linha de
      data_atualizacao mais recente e qtd_linhas_origem registra quantas existiam (para audit_ajustes);
    - E17: sexo, UF, CPF e nome chegam sujos e são padronizados aqui;
    - o CPF completo não sai do staging: as camadas seguintes usam só cpf_mascarado.
-#}
with importacao as (
    select * from {{ source('origem', 'beneficiarios') }}
),

transformacao as (
    select
        upper(trim(id_beneficiario)) as id_beneficiario,
        regexp_replace(cpf, '[^0-9]', '', 'g') as cpf,
        trim(regexp_replace(nome, '\s+', ' ', 'g')) as nome,
        case
            when upper(trim(sexo)) in ('M', 'MASC', 'MASCULINO') then 'M'
            when upper(trim(sexo)) in ('F', 'FEM', 'FEMININO') then 'F'
        end as sexo,
        try_cast(data_nascimento as date) as data_nascimento,
        upper(trim(uf)) as uf,
        trim(municipio) as municipio,
        upper(trim(tipo_vinculo)) as tipo_vinculo,
        nullif(upper(trim(id_titular)), '') as id_titular,
        nullif(upper(trim(grau_parentesco)), '') as grau_parentesco,
        upper(trim(id_contrato)) as id_contrato,
        try_cast(data_adesao as date) as data_adesao,
        try_cast(data_cancelamento as date) as data_cancelamento,
        nullif(upper(trim(motivo_cancelamento)), '') as motivo_cancelamento,
        try_cast(data_atualizacao as date) as data_atualizacao,
        cpf as cpf_origem,
        nome as nome_origem,
        sexo as sexo_origem,
        uf as uf_origem
    from importacao
),

deduplicado as (
    select
        *,
        count(*) over (partition by id_beneficiario) as qtd_linhas_origem
    from transformacao
    qualify row_number() over (
        partition by id_beneficiario
        order by data_atualizacao desc nulls last, municipio
    ) = 1
),

final as (
    select
        id_beneficiario,
        cpf,
        '***.' || substr(cpf, 4, 3) || '.' || substr(cpf, 7, 3) || '-**' as cpf_mascarado,
        nome,
        sexo,
        data_nascimento,
        uf,
        municipio,
        tipo_vinculo,
        id_titular,
        grau_parentesco,
        id_contrato,
        data_adesao,
        data_cancelamento,
        motivo_cancelamento,
        data_atualizacao,
        cast(qtd_linhas_origem as integer) as qtd_linhas_origem,
        (
            cpf is distinct from cpf_origem
            or nome is distinct from nome_origem
            or sexo is distinct from sexo_origem
            or uf is distinct from uf_origem
        ) as fl_texto_padronizado
    from deduplicado
)

select * from final
