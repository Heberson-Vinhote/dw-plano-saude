{#-
    Vigência efetiva de cada beneficiário e destino do registro (válido ou rejeitado).
    - R03: data_fim_efetiva do dependente = menor entre o próprio cancelamento e o do titular.
      Quando isso muda a data da origem (E04), fl_ajuste_fim_pelo_titular = true (vai para audit_ajustes).
    - E05: dependente cujo titular não existe é rejeitado (DEPENDENTE_ORFAO).
-#}
with beneficiarios as (
    select * from {{ ref('stg_origem__beneficiarios') }}
),

titulares as (
    select
        id_beneficiario as id_titular,
        data_cancelamento as data_cancelamento_titular
    from beneficiarios
    where tipo_vinculo = 'TITULAR'
),

ufs as (
    select * from {{ ref('seed_ufs_regioes') }}
),

transformacao as (
    select
        b.*,
        t.id_titular is not null as fl_titular_existe,
        t.data_cancelamento_titular,
        u.regiao,
        case
            when b.tipo_vinculo = 'DEPENDENTE' then least(b.data_cancelamento, t.data_cancelamento_titular)
            else b.data_cancelamento
        end as data_fim_efetiva
    from beneficiarios as b
    left join titulares as t
        on b.id_titular = t.id_titular
    left join ufs as u
        on b.uf = u.uf
),

classificacao as (
    select
        *,
        case
            when data_adesao is null then 'DATA_INVALIDA'
            when tipo_vinculo = 'DEPENDENTE' and not fl_titular_existe then 'DEPENDENTE_ORFAO'
        end as motivo_rejeicao
    from transformacao
),

final as (
    select
        id_beneficiario,
        cpf_mascarado,
        nome,
        sexo,
        data_nascimento,
        uf,
        municipio,
        regiao,
        tipo_vinculo,
        id_titular,
        grau_parentesco,
        id_contrato,
        data_adesao,
        data_cancelamento as data_cancelamento_origem,
        data_cancelamento_titular,
        data_fim_efetiva,
        coalesce(
            motivo_cancelamento,
            case when data_fim_efetiva is not null then 'CANCELAMENTO_DO_TITULAR' end
        ) as motivo_cancelamento,
        data_atualizacao,
        (
            tipo_vinculo = 'DEPENDENTE'
            and data_cancelamento_titular is not null
            and (data_cancelamento is null or data_cancelamento > data_cancelamento_titular)
        ) as fl_ajuste_fim_pelo_titular,
        motivo_rejeicao is null as fl_valido,
        motivo_rejeicao
    from classificacao
)

select * from final
