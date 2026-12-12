"""Injeção dos casos de borda E01–E20 e manifesto com a quantidade exata de cada um.

Regra de ouro: cada caso é injetado num conjunto **disjunto** de registros (as guias usadas
por um caso ficam reservadas), para que a contagem do manifesto seja exata e o pipeline dbt
possa reconciliar, motivo a motivo, o que rejeitou, ajustou ou sinalizou.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from gerador.assistencial import (
    Assistencial,
    Rede,
    finalizar,
    gerar_consulta,
    gerar_internacao,
    gerar_sadt,
)
from gerador.cadastro import Cadastro, ContextoCadastro, ativo_no_mes, criar_beneficiario, plano_na_data
from gerador.config import (
    FIM_PERIODO,
    INICIO_PERIODO,
    MOTIVO_BENEFICIARIO_INATIVO,
    MOTIVO_SEM_COBERTURA,
    MOTIVOS_GLOSA_ROTINA,
    Configuracao,
)
from gerador.financeiro import (
    NUNCA_PAGA,
    PAGAMENTO_COM_ATRASO,
    PAGAMENTO_EM_DUPLICIDADE,
    PAGAMENTO_PARCIAL,
    Financeiro,
    nova_mensalidade,
    preco_mensalidade,
)
from gerador.referencias import MUNICIPIOS_POR_UF
from gerador.util import (
    competencias_do_periodo,
    data_aleatoria,
    mascarar_cnpj,
    mascarar_cpf,
    somar_meses,
)

REJEITAR = "REJEITAR"
AJUSTAR = "AJUSTAR"
SINALIZAR = "SINALIZAR"
PADRONIZAR = "PADRONIZAR"

DATAS_IMPOSSIVEIS = ["2025-02-30", "2024-02-30", "2025-04-31", "2024-06-31", "2025-09-31", "2025-11-31"]


@dataclass
class Manifesto:
    """Quantidade exata de cada caso de borda, por (caso, fonte, motivo, tratamento)."""

    contagens: dict[tuple[str, str, str, str], int] = field(default_factory=dict)

    def registrar(self, caso: str, fonte: str, motivo: str, tratamento: str, qtd: int) -> None:
        chave = (caso, fonte, motivo, tratamento)
        self.contagens[chave] = self.contagens.get(chave, 0) + qtd

    def linhas(self) -> list[dict]:
        return [
            {"caso": c, "fonte": f, "motivo": m, "tratamento": t, "qtd_esperada": q}
            for (c, f, m, t), q in sorted(self.contagens.items())
        ]


@dataclass
class ContextoInjecao:
    rng: random.Random
    config: Configuracao
    rede: Rede
    planos: dict[str, dict]
    cadastro: Cadastro
    assist: Assistencial
    fin: Financeiro
    precos: dict[tuple[str, int, str], int]
    manifesto: Manifesto = field(default_factory=Manifesto)
    guias_reservadas: set[str] = field(default_factory=set)

    def qtd(self, proporcao: float, base: int) -> int:
        return max(1, round(proporcao * base))


# --- Cadastro (antes da utilização) ------------------------------------------------------------


def criar_dependentes_orfaos(ctx_cad: ContextoCadastro, cadastro: Cadastro, qtd: int) -> list[dict]:
    """E05: dependentes cujo ``id_titular`` não existe na base (a origem os fatura e atende)."""
    rng = ctx_cad.rng
    individuais = [c for c in cadastro.contratos if c["tipo_contratacao"] == "INDIVIDUAL" and c["data_fim"] is None]
    orfaos = []
    for i in range(qtd):
        contrato = rng.choice(individuais)
        sexo = rng.choice(["M", "F"])
        nome = " ".join(
            f"{ctx_cad.fake.first_name_male() if sexo == 'M' else ctx_cad.fake.first_name_female()} {ctx_cad.fake.last_name()}".split()
        )
        adesao = date(rng.randint(2016, 2023), rng.randint(1, 12), 1)
        orfao = criar_beneficiario(
            ctx_cad,
            contrato={"id_contrato": contrato["id_contrato"], "tipo_contratacao": "INDIVIDUAL"},
            sexo=sexo,
            nascimento=date(rng.randint(1960, 2015), rng.randint(1, 12), rng.randint(1, 28)),
            nome=nome,
            tipo_vinculo="DEPENDENTE",
            id_titular=f"B8{i:05d}",
            grau=rng.choice(["CONJUGE", "FILHO", "AGREGADO"]),
            adesao=adesao,
            cancelamento=None,
            motivo=None,
            local=("AM", "Manaus"),
        )
        orfao["_valido"] = False
        orfao["_planos"] = [(adesao, rng.choice(["VPI01", "VPI02", "VPI03"]))]
        orfaos.append(orfao)
    cadastro.beneficiarios.extend(orfaos)
    return orfaos


def selecionar_dependentes_sem_titular(rng: random.Random, cadastro: Cadastro, qtd: int) -> list[dict]:
    """E04: dependentes que saem junto com o titular, mas cujo cancelamento chega nulo na origem."""
    candidatos = [
        b
        for b in cadastro.beneficiarios
        if b["tipo_vinculo"] == "DEPENDENTE"
        and b["_valido"]
        and b["_titular"] is not None
        and b["_titular"]["_fim"] is not None
        and b["_fim"] == b["_titular"]["_fim"]
        and b["_fim"] <= date(2025, 10, 31)
    ]
    escolhidos = rng.sample(candidatos, qtd)
    for b in escolhidos:
        b["_e04"] = True
    return escolhidos


# --- Guias novas fora da vigência ou sem cobertura (E07, E08, E09) -------------------------------


def _glosa_total(itens: list[dict], motivo: str) -> None:
    for item in itens:
        item["valor_glosado"] = item["valor_apresentado"]
        item["motivo_glosa"] = motivo


def _data_fora_vigencia(rng: random.Random, b: dict, depois: bool) -> date:
    if depois:
        inicio = b["_fim"] + timedelta(days=1)
        return data_aleatoria(rng, inicio, min(inicio + timedelta(days=120), FIM_PERIODO))
    fim = b["_adesao"] - timedelta(days=1)
    return data_aleatoria(rng, max(INICIO_PERIODO, fim - timedelta(days=120)), fim)


def _nova_guia_simples(ctx: ContextoInjecao, b: dict, data: date) -> tuple[dict, list[dict]]:
    if ctx.rng.random() < 0.5:
        return gerar_consulta(ctx.assist, ctx.rng, ctx.rede, b, data)
    return gerar_sadt(ctx.assist, ctx.rng, ctx.rede, b, data)


def injetar_fora_vigencia(ctx: ContextoInjecao, e04: list[dict], qtd_natural: int) -> None:
    """E07 (glosa total correta) e E08 (sem glosa: pagamento indevido)."""
    rng = ctx.rng
    validos = [b for b in ctx.cadastro.beneficiarios if b["_valido"]]
    depois = [b for b in validos if b["_fim"] is not None and b["_fim"] < FIM_PERIODO]
    antes = [
        b for b in validos if b["_adesao"] > INICIO_PERIODO and b["_nascimento"] < b["_adesao"] - timedelta(days=130)
    ]

    eventos: list[tuple[dict, bool, bool]] = []  # (beneficiário, depois do fim?, glosado?)
    for i, b in enumerate(e04):  # todo dependente do E04 tem atendimento depois do fim efetivo
        eventos.append((b, True, i >= 2))
    qtd_e07 = ctx.qtd(ctx.config.proporcoes.e07_guias_fora_vigencia, qtd_natural)
    qtd_e08 = ctx.config.proporcoes.e08_guias_fora_vigencia_sem_glosa
    while sum(1 for e in eventos if e[2]) < qtd_e07:
        apos = rng.random() < 0.7
        eventos.append((rng.choice(depois if apos else antes), apos, True))
    while sum(1 for e in eventos if not e[2]) < qtd_e08:
        apos = rng.random() < 0.7
        eventos.append((rng.choice(depois if apos else antes), apos, False))

    for b, apos, glosado in eventos:
        guia, itens = _nova_guia_simples(ctx, b, _data_fora_vigencia(rng, b, apos))
        if glosado:
            _glosa_total(itens, MOTIVO_BENEFICIARIO_INATIVO)
        finalizar(ctx.assist, rng, ctx.config, [(guia, itens)], glosa_natural=False)
        ctx.guias_reservadas.add(guia["numero_guia"])
    qtd_glosadas = sum(1 for e in eventos if e[2])
    ctx.manifesto.registrar("E07", "guias", "ATENDIMENTO_FORA_VIGENCIA_GLOSADO", SINALIZAR, qtd_glosadas)
    ctx.manifesto.registrar(
        "E08", "guias", "ATENDIMENTO_FORA_VIGENCIA_PAGO_INDEVIDAMENTE", SINALIZAR, len(eventos) - qtd_glosadas
    )


def injetar_internacao_ambulatorial(ctx: ContextoInjecao) -> None:
    """E09: internação de beneficiário de plano ambulatorial (80% glosada, 20% paga indevidamente)."""
    rng = ctx.rng
    pares = []
    for b in ctx.cadastro.beneficiarios:
        if not b["_valido"]:
            continue
        for competencia in competencias_do_periodo():
            if (
                ativo_no_mes(b, competencia)
                and ctx.planos[plano_na_data(b, competencia)]["segmentacao"] == "AMBULATORIAL"
            ):
                pares.append((b, competencia))
    qtd = ctx.config.proporcoes.e09_internacoes_ambulatorial
    qtd_glosadas = round(qtd * ctx.config.proporcoes.e09_proporcao_glosada)
    for i, (b, competencia) in enumerate(rng.sample(pares, qtd)):
        data = competencia.replace(day=rng.randint(1, 28))
        guia, itens = gerar_internacao(
            ctx.assist, rng, ctx.rede, ctx.planos, b, data, sem_exames=True, cirurgica=rng.random() < 0.4
        )[0]
        if i < qtd_glosadas:
            _glosa_total(itens, MOTIVO_SEM_COBERTURA)
        finalizar(ctx.assist, rng, ctx.config, [(guia, itens)], glosa_natural=False)
        ctx.guias_reservadas.add(guia["numero_guia"])
    ctx.manifesto.registrar("E09", "guias", "SEM_COBERTURA_GLOSADO", SINALIZAR, qtd_glosadas)
    ctx.manifesto.registrar("E09", "guias", "SEM_COBERTURA_PAGO_INDEVIDAMENTE", SINALIZAR, qtd - qtd_glosadas)


# --- Alterações em guias e itens naturais (E10–E16) ---------------------------------------------


def _sortear_guias(ctx: ContextoInjecao, candidatas: list[dict], qtd: int) -> list[dict]:
    livres = [g for g in candidatas if g["numero_guia"] not in ctx.guias_reservadas]
    escolhidas = ctx.rng.sample(livres, qtd)
    for g in escolhidas:
        ctx.guias_reservadas.add(g["numero_guia"])
    return escolhidas


def injetar_erros_de_guia(ctx: ContextoInjecao, guias_naturais: list[dict]) -> None:
    """E12, E13, E14, E15 (prestador) e E16 em guias simples (consulta e SP/SADT) de beneficiários válidos."""
    rng = ctx.rng
    p = ctx.config.proporcoes
    base = len(guias_naturais)
    simples = [g for g in guias_naturais if g["tipo_guia"] in ("CONSULTA", "SP_SADT") and g["_beneficiario"]["_valido"]]

    for g in _sortear_guias(ctx, simples, ctx.qtd(p.e12_data_fora_periodo, base)):
        if rng.random() < 0.5:
            atendimento = date(2023, 12, rng.randint(1, 31))
        else:
            atendimento = date(2026, 1, rng.randint(1, 20))
            g["data_apresentacao"] = (atendimento + timedelta(days=rng.randint(0, 31 - atendimento.day))).isoformat()
        g["data_atendimento"] = atendimento.isoformat()
    ctx.manifesto.registrar("E12", "guias", "DATA_FORA_DO_PERIODO", REJEITAR, ctx.qtd(p.e12_data_fora_periodo, base))

    for g in _sortear_guias(ctx, simples, ctx.qtd(p.e12_data_invalida, base)):
        g["data_atendimento"] = rng.choice(DATAS_IMPOSSIVEIS)
    ctx.manifesto.registrar("E12", "guias", "DATA_INVALIDA", REJEITAR, ctx.qtd(p.e12_data_invalida, base))

    for g in _sortear_guias(ctx, simples, ctx.qtd(p.e13_apresentacao_antes, base)):
        g["data_apresentacao"] = (g["_atendimento"] - timedelta(days=rng.randint(1, 15))).isoformat()
    ctx.manifesto.registrar(
        "E13", "guias", "APRESENTACAO_ANTES_ATENDIMENTO", REJEITAR, ctx.qtd(p.e13_apresentacao_antes, base)
    )

    for g in _sortear_guias(ctx, simples, ctx.qtd(p.e14_beneficiario_inexistente, base)):
        g["id_beneficiario"] = f"B9{rng.randint(0, 99_999):05d}"
    ctx.manifesto.registrar(
        "E14", "guias", "BENEFICIARIO_INEXISTENTE", REJEITAR, ctx.qtd(p.e14_beneficiario_inexistente, base)
    )

    for g in _sortear_guias(ctx, simples, ctx.qtd(p.e15_prestador_desconhecido, base)):
        g["id_prestador"] = f"P9{rng.randint(0, 9_999):04d}"
    ctx.manifesto.registrar(
        "E15", "guias", "PRESTADOR_DESCONHECIDO", SINALIZAR, ctx.qtd(p.e15_prestador_desconhecido, base)
    )

    # E16: troca o prestador por um que já tinha sido descredenciado na data do atendimento.
    descredenciados = sorted(
        (
            pr
            for pr in ctx.rede.por_tipo["CLINICA"] + ctx.rede.por_tipo["MEDICO"] + ctx.rede.por_tipo["LABORATORIO"]
            if pr["_descredenciamento"]
        ),
        key=lambda pr: pr["id_prestador"],
    )
    primeira_saida = min(pr["_descredenciamento"] for pr in descredenciados)
    elegiveis = [g for g in simples if g["_atendimento"] > primeira_saida + timedelta(days=30)]
    qtd_e16 = ctx.qtd(p.e16_prestador_descredenciado, base)
    for g in _sortear_guias(ctx, elegiveis, qtd_e16):
        opcoes = [pr for pr in descredenciados if pr["_descredenciamento"] < g["_atendimento"]]
        g["id_prestador"] = rng.choice(opcoes)["id_prestador"]
    ctx.manifesto.registrar("E16", "guias", "PRESTADOR_DESCREDENCIADO", SINALIZAR, qtd_e16)


def injetar_erros_de_item(
    ctx: ContextoInjecao, guias_naturais: list[dict], itens_por_guia: dict[str, list[dict]]
) -> None:
    """E10 (glosa > apresentado), E11 (apresentado ≤ 0) e E15 (procedimento inexistente)."""
    rng = ctx.rng
    p = ctx.config.proporcoes
    base = sum(len(v) for v in itens_por_guia.values())
    validas = [g for g in guias_naturais if g["_beneficiario"]["_valido"]]

    qtd_e10 = ctx.qtd(p.e10_glosa_maior, base)
    for g in _sortear_guias(ctx, validas, qtd_e10):
        item = rng.choice(itens_por_guia[g["numero_guia"]])
        item["valor_glosado"] = item["valor_apresentado"] + rng.randint(100, 50_000)
        item["motivo_glosa"] = rng.choice(MOTIVOS_GLOSA_ROTINA)
        item["status_item"], item["data_pagamento"], item["valor_pago"] = "A_PAGAR", None, 0
    ctx.manifesto.registrar("E10", "guia_itens", "GLOSA_MAIOR_QUE_APRESENTADO", REJEITAR, qtd_e10)

    qtd_e11 = ctx.qtd(p.e11_valor_invalido, base)
    for g in _sortear_guias(ctx, validas, qtd_e11):
        item = rng.choice(itens_por_guia[g["numero_guia"]])
        item["valor_apresentado"] = 0 if rng.random() < 0.5 else -rng.randint(100, 20_000)
        item["valor_glosado"], item["motivo_glosa"] = 0, None
        item["status_item"], item["data_pagamento"], item["valor_pago"] = "A_PAGAR", None, 0
    ctx.manifesto.registrar("E11", "guia_itens", "VALOR_APRESENTADO_INVALIDO", REJEITAR, qtd_e11)

    qtd_e15 = ctx.qtd(p.e15_procedimento_desconhecido, base)
    for g in _sortear_guias(ctx, validas, qtd_e15):
        item = rng.choice(itens_por_guia[g["numero_guia"]])
        item["cod_tuss"] = f"9{rng.randint(0, 9_999_999):07d}"
    ctx.manifesto.registrar("E15", "guia_itens", "PROCEDIMENTO_DESCONHECIDO", SINALIZAR, qtd_e15)


def injetar_duplicatas_assistenciais(ctx: ContextoInjecao) -> None:
    """E02 (item duplicado exato) e E03 (guia duplicada exata)."""
    rng = ctx.rng
    p = ctx.config.proporcoes
    qtd_e02 = ctx.qtd(p.e02_item_duplicado, len(ctx.assist.itens))
    for item in rng.sample(ctx.assist.itens, qtd_e02):
        ctx.assist.itens.append(dict(item))
    ctx.manifesto.registrar("E02", "guia_itens", "DUPLICATA_ITEM", AJUSTAR, qtd_e02)

    qtd_e03 = ctx.qtd(p.e03_guia_duplicada, len(ctx.assist.guias))
    for guia in rng.sample(ctx.assist.guias, qtd_e03):
        ctx.assist.guias.append(dict(guia))
    ctx.manifesto.registrar("E03", "guias", "DUPLICATA_GUIA", AJUSTAR, qtd_e03)


# --- Mensalidades (E05 em cascata, E06, E19, E20) ------------------------------------------------


def injetar_mensalidades(ctx: ContextoInjecao, e04: list[dict]) -> None:
    rng = ctx.rng
    naturais = list(ctx.fin.mensalidades)
    orfas = [m for m in naturais if not m["_beneficiario"]["_valido"]]
    for m in orfas:
        m["_valida"] = False
    ctx.manifesto.registrar("E05", "mensalidades", "BENEFICIARIO_REJEITADO", REJEITAR, len(orfas))

    # E06: a origem continua cobrando os dependentes do E04 e, por engano, mais um mês de outros cancelados.
    fora: list[dict] = []
    for b in e04:
        competencia = somar_meses(b["_fim"].replace(day=1), 1)
        while competencia <= FIM_PERIODO:
            fora.append(
                nova_mensalidade(
                    ctx.fin, rng, ctx.config, b, competencia, preco_mensalidade(b, competencia, ctx.precos)
                )
            )
            competencia = somar_meses(competencia, 1)
    alvo = ctx.qtd(ctx.config.proporcoes.e06_mensalidade_fora_vigencia, len(naturais))
    ids_e04 = {b["id_beneficiario"] for b in e04}
    cancelados = [
        b
        for b in ctx.cadastro.beneficiarios
        if b["_valido"]
        and b["_fim"] is not None
        and b["_fim"] < date(2025, 12, 1)
        and b["id_beneficiario"] not in ids_e04
    ]
    for b in rng.sample(cancelados, max(0, alvo - len(fora))):
        competencia = somar_meses(b["_fim"].replace(day=1), 1)
        fora.append(
            nova_mensalidade(ctx.fin, rng, ctx.config, b, competencia, preco_mensalidade(b, competencia, ctx.precos))
        )
    for m in fora:
        m["_valida"] = False
    ctx.manifesto.registrar("E06", "mensalidades", "MENSALIDADE_FORA_VIGENCIA", REJEITAR, len(fora))

    validas = [m for m in ctx.fin.mensalidades if m["_valida"]]
    for caso, rotulo in (
        ("E19", PAGAMENTO_PARCIAL),
        ("E19", PAGAMENTO_COM_ATRASO),
        ("E19", PAGAMENTO_EM_DUPLICIDADE),
        ("E20", NUNCA_PAGA),
    ):
        ctx.manifesto.registrar(
            caso, "mensalidades", rotulo, SINALIZAR, sum(1 for m in validas if m["_comportamento"] == rotulo)
        )


# --- Cadastro na saída (E01, E04, E17, E18) -------------------------------------------------------


def _sujar_beneficiario(rng: random.Random, linha: dict) -> None:
    opcoes = ["sexo", "uf", "cpf", "nome"]
    for campo in rng.sample(opcoes, rng.randint(1, 3)):
        if campo == "sexo":
            variantes = {"M": ["m", "Masculino", "masc", " M"], "F": ["f", "Feminino", "fem", "F "]}
            linha["sexo"] = rng.choice(variantes[linha["sexo"]])
        elif campo == "uf":
            linha["uf"] = rng.choice([f" {linha['uf'].lower()} ", linha["uf"].lower(), f"{linha['uf']} "])
        elif campo == "cpf":
            linha["cpf"] = mascarar_cpf(linha["cpf"])
        else:
            linha["nome"] = linha["nome"].replace(" ", "  ", 1)


def preparar_beneficiarios_saida(ctx: ContextoInjecao, e04: list[dict]) -> list[dict]:
    """Linhas do CSV de beneficiários com E01 (duplicatas), E04, E17 (texto sujo) e E18 (nascimento nulo)."""
    rng = ctx.rng
    p = ctx.config.proporcoes
    colunas = [
        "id_beneficiario",
        "cpf",
        "nome",
        "sexo",
        "data_nascimento",
        "uf",
        "municipio",
        "tipo_vinculo",
        "id_titular",
        "grau_parentesco",
        "id_contrato",
        "data_adesao",
        "data_cancelamento",
        "motivo_cancelamento",
        "data_atualizacao",
    ]
    linhas = []
    por_id: dict[str, dict] = {}
    for b in ctx.cadastro.beneficiarios:
        linha = {c: b[c] for c in colunas}
        if b.get("_e04"):
            linha["data_cancelamento"] = None
            linha["motivo_cancelamento"] = None
        linhas.append(linha)
        por_id[b["id_beneficiario"]] = linha
    ctx.manifesto.registrar("E04", "beneficiarios", "DEPENDENTE_SEM_TITULAR_ATIVO", AJUSTAR, len(e04))
    ctx.manifesto.registrar(
        "E05",
        "beneficiarios",
        "DEPENDENTE_ORFAO",
        REJEITAR,
        sum(1 for b in ctx.cadastro.beneficiarios if not b["_valido"]),
    )

    ids_e04 = {b["id_beneficiario"] for b in e04}
    disponiveis = [
        b["id_beneficiario"] for b in ctx.cadastro.beneficiarios if b["_valido"] and b["id_beneficiario"] not in ids_e04
    ]
    qtd_e18 = ctx.qtd(p.e18_nascimento_nulo, len(ctx.cadastro.beneficiarios))
    e18 = rng.sample(disponiveis, qtd_e18)
    for id_benef in e18:
        por_id[id_benef]["data_nascimento"] = None
    ctx.manifesto.registrar("E18", "beneficiarios", "NASCIMENTO_NULO", SINALIZAR, qtd_e18)

    usados = set(e18)
    restantes = [i for i in disponiveis if i not in usados]
    qtd_e01 = ctx.qtd(p.e01_beneficiario_duplicado, len(ctx.cadastro.beneficiarios))
    e01 = rng.sample(restantes, qtd_e01)
    duplicatas = []
    for id_benef in e01:
        atual = por_id[id_benef]
        antiga = dict(atual)
        uf_antiga = rng.choice(["AM", "PA", "RR"])
        antiga["uf"] = uf_antiga
        antiga["municipio"] = rng.choice(
            [m for m, _ in MUNICIPIOS_POR_UF[uf_antiga] if m != atual["municipio"]] or ["Manaus"]
        )
        antiga["data_atualizacao"] = (
            date.fromisoformat(atual["data_atualizacao"]) - timedelta(days=rng.randint(30, 400))
        ).isoformat()
        duplicatas.append(antiga)
    ctx.manifesto.registrar("E01", "beneficiarios", "DUPLICATA_BENEFICIARIO", AJUSTAR, qtd_e01)

    ids_e01 = set(e01)
    sem_duplicata = [linha for linha in linhas if linha["id_beneficiario"] not in ids_e01]
    qtd_e17 = ctx.qtd(p.e17_texto_sujo, len(linhas))
    for linha in rng.sample(sem_duplicata, qtd_e17):
        _sujar_beneficiario(rng, linha)
    ctx.manifesto.registrar("E17", "beneficiarios", "TEXTO_PADRONIZADO", PADRONIZAR, qtd_e17)

    # A versão antiga entra logo antes da atual, como chegaria de uma extração com histórico.
    saida = []
    antigas = {d["id_beneficiario"]: d for d in duplicatas}
    for linha in linhas:
        if linha["id_beneficiario"] in antigas:
            saida.append(antigas[linha["id_beneficiario"]])
        saida.append(linha)
    return saida


def sujar_empresas_e_prestadores(ctx: ContextoInjecao, empresas: list[dict], prestadores: list[dict]) -> None:
    """E17 em empresas e prestadores: documento com máscara, UF minúscula e nome com espaço duplo."""
    rng = ctx.rng
    p = ctx.config.proporcoes
    for nome_fonte, linhas, campo_doc, campo_nome in (
        ("empresas", empresas, "cnpj", "razao_social"),
        ("prestadores", prestadores, "cnpj_cpf", "nome"),
    ):
        qtd = ctx.qtd(p.e17_texto_sujo, len(linhas))
        for linha in rng.sample(linhas, qtd):
            for campo in rng.sample(["doc", "uf", "nome"], rng.randint(1, 2)):
                if campo == "doc":
                    doc = linha[campo_doc]
                    linha[campo_doc] = mascarar_cpf(doc) if len(doc) == 11 else mascarar_cnpj(doc)
                elif campo == "uf":
                    linha["uf"] = f" {linha['uf'].lower()} "
                else:
                    linha[campo_nome] = linha[campo_nome].replace(" ", "  ", 1)
        ctx.manifesto.registrar("E17", nome_fonte, "TEXTO_PADRONIZADO", PADRONIZAR, qtd)


def registrar_cascata_orfaos(ctx: ContextoInjecao, movimentacoes: list[dict]) -> None:
    """E05 em cascata: guias e movimentações dos dependentes órfãos também são rejeitadas."""
    orfaos = {b["id_beneficiario"] for b in ctx.cadastro.beneficiarios if not b["_valido"]}
    guias = [g for g in ctx.assist.guias if g["id_beneficiario"] in orfaos]
    for g in guias:
        ctx.guias_reservadas.add(g["numero_guia"])
    ctx.manifesto.registrar("E05", "guias", "BENEFICIARIO_REJEITADO", REJEITAR, len(guias))
    ctx.manifesto.registrar(
        "E05",
        "movimentacoes_plano",
        "BENEFICIARIO_REJEITADO",
        REJEITAR,
        sum(1 for m in movimentacoes if m["id_beneficiario"] in orfaos),
    )
