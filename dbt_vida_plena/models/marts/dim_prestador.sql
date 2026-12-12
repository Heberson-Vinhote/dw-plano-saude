{#- Rede credenciada (SCD tipo 1) + membro desconhecido '-1'. O documento (CNPJ/CPF) do prestador não chega ao mart. -#}
with prestadores as (
    select * from {{ ref('stg_origem__prestadores') }}
),

ufs as (
    select * from {{ ref('seed_ufs_regioes') }}
),

conhecidos as (
    select
        {{ gerar_sk(['p.id_prestador']) }} as prestador_sk,
        p.id_prestador,
        p.nome,
        p.tipo_prestador,
        p.especialidade,
        p.uf,
        p.municipio,
        u.regiao,
        p.data_credenciamento,
        p.data_descredenciamento,
        p.data_descredenciamento is null or p.data_descredenciamento > {{ data_corte() }} as fl_ativo_na_rede
    from prestadores as p
    left join ufs as u
        on p.uf = u.uf
),

desconhecido as (
    select
        '-1' as prestador_sk,
        '-1' as id_prestador,
        'Não informado' as nome,
        'NAO_INFORMADO' as tipo_prestador,
        cast(null as varchar) as especialidade,
        cast(null as varchar) as uf,
        cast(null as varchar) as municipio,
        cast(null as varchar) as regiao,
        cast(null as date) as data_credenciamento,
        cast(null as date) as data_descredenciamento,
        false as fl_ativo_na_rede
),

unido as (
    select * from conhecidos
    union all
    select * from desconhecido
),

final as (
    select
        prestador_sk,
        id_prestador,
        nome,
        tipo_prestador,
        especialidade,
        uf,
        municipio,
        regiao,
        data_credenciamento,
        data_descredenciamento,
        fl_ativo_na_rede
    from unido
)

select * from final
