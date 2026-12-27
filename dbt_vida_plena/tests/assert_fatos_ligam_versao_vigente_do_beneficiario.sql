-- R04 (point-in-time da SCD 2): cada linha de fct_utilizacao, fct_mensalidades e fct_carteira_mensal liga-se à
-- versão da dim_beneficiario vigente na data do evento (atendimento; 1º dia da competência). Pelo beneficiario_sk
-- do fato, busca a versão e exige: mesmo id_beneficiario; data do evento em [valido_de, valido_ate]; plano_sk do fato
-- = chave do cod_plano da versão; contrato_sk do fato = chave do id_contrato da versão ('-1' se o contrato não existir
-- na dim_contrato). Só na utilização, atendimento antes da 1ª versão é aceito se ligar à versão 1 (R04: evento antes
-- da adesão liga-se à primeira versão; depois do fim efetivo já cai na versão aberta, que vai até 9999-12-31).
-- Pega o erro clássico de SCD 2 (fato ligado à versão atual em vez da vigente), que nos dados de hoje só mudaria a
-- vitrine (Q03) sem derrubar nenhum outro teste. Não depende do manifesto do gerador (valeria com dados reais).
-- Também falha se a data do evento não tiver par na dim_tempo ou se o beneficiario_sk não existir na dimensão.
-- Limites: confere a coerência do fato com a versão que ele aponta, não se as versões em si estão certas (isso é do
-- vigencias_sem_sobreposicao, do uma_versao_atual e do assert_historico_cobre_beneficiarios_validos).
with eventos as (
    select
        'fct_utilizacao' as fato,
        concat_ws('/', u.numero_guia, cast(u.seq_item as varchar)) as chave,
        u.id_beneficiario,
        u.beneficiario_sk,
        u.plano_sk,
        u.contrato_sk,
        u.data_atendimento_sk as data_evento_sk,
        true as fl_aceita_antes_da_primeira_versao
    from {{ ref('fct_utilizacao') }} as u

    union all

    select
        'fct_mensalidades' as fato,
        cast(m.id_mensalidade as varchar) as chave,
        m.id_beneficiario,
        m.beneficiario_sk,
        m.plano_sk,
        m.contrato_sk,
        m.competencia_sk as data_evento_sk,
        false as fl_aceita_antes_da_primeira_versao
    from {{ ref('fct_mensalidades') }} as m

    union all

    select
        'fct_carteira_mensal' as fato,
        cast(c.competencia_sk as varchar) as chave,
        c.id_beneficiario,
        c.beneficiario_sk,
        c.plano_sk,
        c.contrato_sk,
        c.competencia_sk as data_evento_sk,
        false as fl_aceita_antes_da_primeira_versao
    from {{ ref('fct_carteira_mensal') }} as c
),

comparados as (
    select
        e.fato,
        e.chave,
        e.id_beneficiario,
        e.beneficiario_sk,
        t.data as data_evento,
        b.id_beneficiario as id_beneficiario_versao,
        b.numero_versao,
        b.valido_de,
        b.valido_ate,
        b.cod_plano,
        b.id_contrato,
        e.fl_aceita_antes_da_primeira_versao,
        e.plano_sk,
        {{ gerar_sk(['b.cod_plano']) }} as plano_sk_esperado,
        e.contrato_sk,
        coalesce(ct.contrato_sk, '-1') as contrato_sk_esperado
    from eventos as e
    left join {{ ref('dim_tempo') }} as t
        on e.data_evento_sk = t.data_sk
    left join {{ ref('dim_beneficiario') }} as b
        on e.beneficiario_sk = b.beneficiario_sk
    left join {{ ref('dim_contrato') }} as ct
        on b.id_contrato = ct.id_contrato
)

select
    fato,
    chave,
    id_beneficiario,
    beneficiario_sk,
    data_evento,
    id_beneficiario_versao,
    numero_versao,
    valido_de,
    valido_ate,
    cod_plano,
    id_contrato,
    plano_sk,
    plano_sk_esperado,
    contrato_sk,
    contrato_sk_esperado
from comparados
where data_evento is null
    or id_beneficiario_versao is null
    or id_beneficiario_versao is distinct from id_beneficiario
    or not (
        data_evento between valido_de and valido_ate
        or (fl_aceita_antes_da_primeira_versao and data_evento < valido_de and numero_versao = 1)
    )
    or plano_sk is distinct from plano_sk_esperado
    or contrato_sk is distinct from contrato_sk_esperado
