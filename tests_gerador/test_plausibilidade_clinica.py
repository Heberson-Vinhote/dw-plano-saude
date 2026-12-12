"""RV01/RV03: procedimentos compatíveis com sexo e idade e curva de custo por idade realista."""

from collections import defaultdict
from datetime import date

from gerador.referencias import carregar_restricoes
from gerador.util import faixa_rn63, idade_completa, ultimo_dia


def test_restricoes_do_seed_existem_no_catalogo(resultado):
    """Toda descrição do seed de restrições é um procedimento do catálogo (evita regra com erro de digitação)."""
    descricoes = {p["descricao"] for p in resultado.tabelas["procedimentos"]}
    restricoes = carregar_restricoes()
    assert restricoes, "seed de restrições vazio"
    assert set(restricoes) <= descricoes, set(restricoes) - descricoes


def test_nenhum_item_incompativel_com_sexo_ou_idade(resultado):
    """Zero itens (naturais e de casos de borda) com procedimento proibido para o sexo ou a idade no atendimento."""
    restricoes = carregar_restricoes()
    descricao_por_codigo = {p["cod_tuss"]: p["descricao"] for p in resultado.tabelas["procedimentos"]}
    guias = {g["numero_guia"]: g for g in resultado.tabelas["guias"]}
    violacoes = []
    verificados = 0
    for item in resultado.tabelas["guia_itens"]:
        restricao = restricoes.get(descricao_por_codigo.get(item["cod_tuss"], ""))
        if restricao is None:
            continue
        guia = guias[item["numero_guia"]]
        beneficiario = guia["_beneficiario"]
        idade = idade_completa(beneficiario["_nascimento"], guia["_atendimento"])
        verificados += 1
        if not restricao.permite(beneficiario["_sexo"], idade):
            violacoes.append(
                (item["numero_guia"], descricao_por_codigo[item["cod_tuss"]], beneficiario["_sexo"], idade)
            )
    assert verificados > 10_000
    assert violacoes == [], violacoes[:10]


def test_partos_so_em_mulheres_e_com_volume_plausivel(resultado):
    """Há partos (cesárea predominante, como na saúde suplementar) e todos em mulheres de 14 a 50 anos."""
    codigos = {p["cod_tuss"]: p["descricao"] for p in resultado.tabelas["procedimentos"]}
    guias = {g["numero_guia"]: g for g in resultado.tabelas["guias"]}
    partos = defaultdict(set)
    for item in resultado.itens_naturais:
        descricao = codigos.get(item["cod_tuss"])
        guia = guias[item["numero_guia"]]
        if descricao in ("Cesariana", "Parto normal") and guia["tipo_guia"] == "INTERNACAO":
            partos[descricao].add(item["numero_guia"])
            beneficiario = guia["_beneficiario"]
            assert beneficiario["_sexo"] == "F"
            assert 14 <= idade_completa(beneficiario["_nascimento"], guia["_atendimento"]) <= 50
    total = len(partos["Cesariana"]) + len(partos["Parto normal"])
    assert 40 <= total <= 250, total
    assert len(partos["Cesariana"]) > len(partos["Parto normal"])


def _por_faixa(resultado, ano: int | None = None) -> tuple[dict[int, int], dict[int, int], dict[int, int]]:
    """Receita, despesa (centavos) e vidas-mês por faixa RN 63, nos dados naturais de beneficiários válidos."""
    receita: dict[int, int] = defaultdict(int)
    vidas: dict[int, int] = defaultdict(int)
    despesa: dict[int, int] = defaultdict(int)
    for m in resultado.mensalidades_naturais:
        beneficiario = m["_beneficiario"]
        if not beneficiario["_valido"]:
            continue
        ano_competencia, mes = map(int, m["competencia"].split("-"))
        if ano is not None and ano_competencia != ano:
            continue
        faixa = faixa_rn63(beneficiario["_nascimento"], ultimo_dia(date(ano_competencia, mes, 1)))
        receita[faixa] += m["valor_emitido"]
        vidas[faixa] += 1
    guias = {g["numero_guia"]: g for g in resultado.tabelas["guias"]}
    for item in resultado.itens_naturais:
        guia = guias[item["numero_guia"]]
        beneficiario = guia["_beneficiario"]
        if beneficiario["_valido"] and (ano is None or guia["_atendimento"].year == ano):
            faixa = faixa_rn63(beneficiario["_nascimento"], guia["_atendimento"])
            despesa[faixa] += item["valor_apresentado"] - item["valor_glosado"]
    return receita, despesa, vidas


def test_custo_per_capita_cresce_com_a_idade_em_curva_de_j(resultado):
    """Custo per capita de 59+ entre 5× e 7,5× o de 0–18; 19–23 é a faixa mais barata; crescente a partir dela."""
    _, despesa, vidas = _por_faixa(resultado)
    per_capita = {f: despesa[f] / vidas[f] for f in range(1, 11)}
    razao = per_capita[10] / per_capita[1]
    assert 5.0 <= razao <= 7.5, razao
    assert min(per_capita.values()) == per_capita[2]
    assert all(per_capita[f] < per_capita[f + 1] for f in range(2, 10)), per_capita


def test_sinistralidade_maior_nas_faixas_mais_velhas(resultado):
    """Em 2025 (o ano da Q02): a mensalidade sobe até 5,9× (RN 63), mas o custo sobe mais, então 59+ tem
    sinistralidade maior que 0–18 e 19–23, e as faixas de 49+ juntas ficam acima das de 19 a 33 juntas."""
    receita, despesa, vidas = _por_faixa(resultado, ano=2025)
    razao = (despesa[10] / vidas[10]) / (despesa[1] / vidas[1])
    assert 5.0 <= razao <= 7.0, razao
    sinistralidade = {f: despesa[f] / receita[f] for f in range(1, 11)}
    assert sinistralidade[10] > sinistralidade[1]
    assert sinistralidade[10] > sinistralidade[2]
    jovens = sum(despesa[f] for f in (2, 3, 4)) / sum(receita[f] for f in (2, 3, 4))
    maduros = sum(despesa[f] for f in (8, 9, 10)) / sum(receita[f] for f in (8, 9, 10))
    assert maduros > jovens + 0.05, (jovens, maduros)
