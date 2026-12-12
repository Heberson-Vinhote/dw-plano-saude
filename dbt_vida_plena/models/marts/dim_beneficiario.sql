{#-
    Beneficiário com SCD tipo 2 em cod_plano (uma linha por versão; id_contrato é carregado na versão, mas a
    origem não traz troca de contrato, então ele se repete em todas as versões) e tipo 1
    nos demais atributos (o cadastro mais recente vale para todas as versões).
    O CPF chega só mascarado (***.456.789-**).
-#}
with versoes as (
    select * from {{ ref('int_beneficiarios__historico_plano') }}
),

cadastro as (
    select * from {{ ref('int_beneficiarios__vigencia') }}
    where fl_valido
),

final as (
    select
        v.beneficiario_sk,
        v.id_beneficiario,
        c.nome,
        c.cpf_mascarado,
        c.sexo,
        c.data_nascimento,
        c.tipo_vinculo,
        c.id_titular,
        c.grau_parentesco,
        c.uf,
        c.municipio,
        c.regiao,
        c.data_adesao,
        c.data_fim_efetiva,
        c.motivo_cancelamento,
        v.cod_plano,
        v.id_contrato,
        v.numero_versao,
        v.valido_de,
        v.valido_ate,
        v.fl_versao_atual
    from versoes as v
    inner join cadastro as c
        on v.id_beneficiario = c.id_beneficiario
)

select * from final
