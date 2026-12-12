-- Plausibilidade clínica: nenhum item do fato pode ter procedimento incompatível com o sexo ou com a idade
-- completa do beneficiário na data do atendimento (regras em seed_restricoes_procedimento: parto e
-- ginecologia só em mulheres, próstata e PSA só em homens, pediatria só de 0 a 18 anos, UTI neonatal só
-- antes de 1 ano etc.). Com nascimento nulo (faixa NAO_INFORMADA) só o sexo é conferido.
{{ config(severity = 'error') }}

with itens as (
    select
        f.numero_guia,
        f.seq_item,
        p.descricao,
        b.sexo,
        b.data_nascimento,
        t.data as data_atendimento
    from {{ ref('fct_utilizacao') }} as f
    inner join {{ ref('dim_beneficiario') }} as b
        on f.beneficiario_sk = b.beneficiario_sk
    inner join {{ ref('dim_procedimento') }} as p
        on f.procedimento_sk = p.procedimento_sk
    inner join {{ ref('dim_tempo') }} as t
        on f.data_atendimento_sk = t.data_sk
),

com_regra as (
    select
        i.*,
        r.sexo_permitido,
        r.idade_minima,
        r.idade_maxima,
        {{ idade_completa('i.data_nascimento', 'i.data_atendimento') }} as idade
    from itens as i
    inner join {{ ref('seed_restricoes_procedimento') }} as r
        on i.descricao = r.descricao
)

select
    numero_guia,
    seq_item,
    descricao,
    sexo,
    idade,
    sexo_permitido,
    idade_minima,
    idade_maxima
from com_regra
where (sexo_permitido is not null and sexo <> sexo_permitido)
    or (data_nascimento is not null and idade < idade_minima)
    or (data_nascimento is not null and idade_maxima is not null and idade > idade_maxima)
