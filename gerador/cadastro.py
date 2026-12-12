"""Cadastro: contratos, beneficiários (titulares e dependentes) e movimentações de plano.

Cada beneficiário guarda, além das colunas do CSV, a "verdade" do gerador em campos que
começam com ``_`` (adesão, fim efetivo, histórico de planos). Essa verdade alimenta a
utilização, as mensalidades e os manifestos de controle.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from faker import Faker

from gerador.config import FIM_PERIODO, INICIO_PERIODO, Configuracao
from gerador.referencias import nome_limpo, sortear_local
from gerador.util import (
    apenas_digitos,
    escolher_ponderado,
    indice_mes,
    somar_meses,
    ultimo_dia,
)

DATA_REFERENCIA_IDADE = date(2024, 1, 1)
INICIO_HISTORICO = date(2012, 1, 1)

PLANOS_POR_TIPO: dict[str, tuple[list[str], list[float]]] = {
    "INDIVIDUAL": (["VPI01", "VPI02", "VPI03"], [0.35, 0.40, 0.25]),
    "COLETIVO_EMPRESARIAL": (["VPE01", "VPE02", "VPE03"], [0.55, 0.30, 0.15]),
    "COLETIVO_ADESAO": (["VPA01", "VPA02"], [0.60, 0.40]),
}

MOTIVOS_CANCELAMENTO_TITULAR: dict[str, tuple[list[str], list[float]]] = {
    "INDIVIDUAL": (["PEDIDO_BENEFICIARIO", "INADIMPLENCIA", "OBITO"], [0.55, 0.40, 0.05]),
    "COLETIVO_EMPRESARIAL": (
        ["DESLIGAMENTO_EMPRESA", "PEDIDO_BENEFICIARIO", "INADIMPLENCIA", "OBITO"],
        [0.55, 0.33, 0.09, 0.03],
    ),
    "COLETIVO_ADESAO": (["PEDIDO_BENEFICIARIO", "INADIMPLENCIA", "OBITO"], [0.60, 0.35, 0.05]),
}

DEPENDENTES_POR_TIPO: dict[str, list[float]] = {
    # Probabilidade de 0, 1, 2, 3 e 4 dependentes por titular.
    "INDIVIDUAL": [0.25, 0.30, 0.25, 0.15, 0.05],
    "COLETIVO_EMPRESARIAL": [0.76, 0.15, 0.07, 0.02, 0.0],
    "COLETIVO_ADESAO": [0.60, 0.25, 0.10, 0.05, 0.0],
}


@dataclass
class Cadastro:
    """Resultado da geração do cadastro."""

    contratos: list[dict] = field(default_factory=list)
    beneficiarios: list[dict] = field(default_factory=list)
    movimentacoes: list[dict] = field(default_factory=list)


@dataclass
class ContextoCadastro:
    rng: random.Random
    fake: Faker
    config: Configuracao
    cpfs: set[str] = field(default_factory=set)
    seq_beneficiario: int = 0
    seq_movimentacao: int = 0


def _novo_cpf(ctx: ContextoCadastro) -> str:
    while True:
        cpf = apenas_digitos(ctx.fake.cpf())
        if cpf not in ctx.cpfs:
            ctx.cpfs.add(cpf)
            return cpf


def _novo_id_beneficiario(ctx: ContextoCadastro) -> str:
    ctx.seq_beneficiario += 1
    return f"B{ctx.seq_beneficiario:06d}"


def _mes_aleatorio(rng: random.Random, inicio: date, fim: date) -> date:
    """Primeiro dia de um mês sorteado entre ``inicio`` e ``fim`` (ambos no dia 1)."""
    return somar_meses(inicio, rng.randint(0, indice_mes(fim) - indice_mes(inicio)))


def _nascimento_por_idade(rng: random.Random, idade: int) -> date:
    ano = DATA_REFERENCIA_IDADE.year - idade - 1
    return date(ano, 1, 1) + timedelta(days=rng.randint(0, 364))


def _nome(ctx: ContextoCadastro, sexo: str, sobrenome: str | None = None) -> str:
    primeiro = ctx.fake.first_name_male() if sexo == "M" else ctx.fake.first_name_female()
    return nome_limpo(f"{primeiro} {sobrenome or ctx.fake.last_name()} {ctx.fake.last_name()}")


# --- Contratos -------------------------------------------------------------------------------


def gerar_contratos_coletivos(rng: random.Random, empresas: list[dict]) -> list[dict]:
    """Um contrato por empresa (empresarial) ou entidade (adesão)."""
    contratos = []
    for i, empresa in enumerate(empresas, start=1):
        tipo = empresa["_tipo"]
        if tipo == "COLETIVO_EMPRESARIAL" and rng.random() < 0.08:
            inicio = _mes_aleatorio(rng, date(2024, 2, 1), date(2025, 6, 1))
        elif tipo == "COLETIVO_EMPRESARIAL":
            inicio = _mes_aleatorio(rng, date(2011, 1, 1), date(2023, 12, 1))
        else:
            inicio = _mes_aleatorio(rng, date(2013, 2, 1), date(2020, 12, 1))
        contratos.append(
            {
                "id_contrato": f"C{i:05d}",
                "tipo_contratacao": tipo,
                "cnpj_contratante": empresa["cnpj"],
                "data_inicio": inicio,
                "data_fim": None,
                "status": "ATIVO",
                "_peso": rng.lognormvariate(0, 1.0) if tipo == "COLETIVO_EMPRESARIAL" else rng.uniform(0.5, 1.5),
            }
        )
    # Quatro contratos empresariais antigos são rescindidos durante o período.
    antigos = [
        c for c in contratos if c["tipo_contratacao"] == "COLETIVO_EMPRESARIAL" and c["data_inicio"] < INICIO_PERIODO
    ]
    for contrato in rng.sample(antigos, 4):
        contrato["data_fim"] = ultimo_dia(_mes_aleatorio(rng, date(2024, 6, 1), date(2025, 9, 1)))
        contrato["status"] = "CANCELADO"
    return contratos


# --- Beneficiários ---------------------------------------------------------------------------


def _sortear_adesao(ctx: ContextoCadastro, inicio_contrato: date, fim_contrato: date | None) -> date:
    rng = ctx.rng
    limite_fim = date(2025, 12, 1)
    if fim_contrato is not None:
        limite_fim = min(limite_fim, fim_contrato.replace(day=1))
    pode_ser_antiga = inicio_contrato < INICIO_PERIODO
    if pode_ser_antiga and rng.random() < ctx.config.proporcoes.adesao_antes_do_periodo:
        return _mes_aleatorio(rng, max(inicio_contrato, INICIO_HISTORICO), date(2023, 12, 1))
    return _mes_aleatorio(rng, max(inicio_contrato, INICIO_PERIODO), limite_fim)


def _sortear_cancelamento(ctx: ContextoCadastro, adesao: date) -> date | None:
    """Cancelamento no último dia de um mês do período, com risco mensal constante."""
    mes = max(adesao, INICIO_PERIODO)
    while mes <= FIM_PERIODO:
        if ctx.rng.random() < ctx.config.proporcoes.risco_cancelamento_mensal:
            return ultimo_dia(mes)
        mes = somar_meses(mes, 1)
    return None


def _idade_titular(rng: random.Random, tipo: str) -> int:
    if tipo == "COLETIVO_EMPRESARIAL":
        return int(rng.triangular(19, 64, 34))
    if tipo == "COLETIVO_ADESAO":
        return int(rng.triangular(22, 76, 42))
    return int(rng.triangular(20, 86, 52))


def criar_beneficiario(
    ctx: ContextoCadastro,
    *,
    contrato: dict,
    sexo: str,
    nascimento: date,
    nome: str,
    tipo_vinculo: str,
    id_titular: str | None,
    grau: str | None,
    adesao: date,
    cancelamento: date | None,
    motivo: str | None,
    local: tuple[str, str],
) -> dict:
    rng = ctx.rng
    base_atualizacao = cancelamento or adesao
    atualizacao = min(base_atualizacao + timedelta(days=rng.randint(0, 200)), date(2026, 1, 20))
    return {
        "id_beneficiario": _novo_id_beneficiario(ctx),
        "cpf": _novo_cpf(ctx),
        "nome": nome,
        "sexo": sexo,
        "data_nascimento": nascimento.isoformat(),
        "uf": local[0],
        "municipio": local[1],
        "tipo_vinculo": tipo_vinculo,
        "id_titular": id_titular,
        "grau_parentesco": grau,
        "id_contrato": contrato["id_contrato"],
        "data_adesao": adesao.isoformat(),
        "data_cancelamento": cancelamento.isoformat() if cancelamento else None,
        "motivo_cancelamento": motivo,
        "data_atualizacao": atualizacao.isoformat(),
        # Verdade do gerador.
        "_nascimento": nascimento,
        "_sexo": sexo,
        "_adesao": adesao,
        "_fim": cancelamento,
        "_tipo_contratacao": contrato["tipo_contratacao"],
        "_planos": [],
        "_valido": True,
        "_titular": None,
    }


def _gerar_dependentes(ctx: ContextoCadastro, titular: dict, contrato: dict, idade_titular: int) -> list[dict]:
    rng = ctx.rng
    tipo = contrato["tipo_contratacao"]
    qtd = escolher_ponderado(rng, [0, 1, 2, 3, 4], DEPENDENTES_POR_TIPO[tipo])
    dependentes = []
    tem_conjuge = False
    sobrenome = titular["nome"].split()[-1]
    fim_titular: date | None = titular["_fim"]
    for ordem in range(qtd):
        if ordem == 0 and idade_titular >= 20:
            grau = escolher_ponderado(rng, ["CONJUGE", "FILHO", "AGREGADO"], [0.50, 0.45, 0.05])
        else:
            grau = escolher_ponderado(rng, ["FILHO", "ENTEADO", "AGREGADO"], [0.85, 0.10, 0.05])
        if grau == "CONJUGE" and tem_conjuge:
            grau = "FILHO"
        if grau in ("FILHO", "ENTEADO") and idade_titular < 19:
            grau = "CONJUGE" if not tem_conjuge else "AGREGADO"
        tem_conjuge = tem_conjuge or grau == "CONJUGE"

        # Adesão: na maioria junto com o titular; parte entra depois (casamento, nascimento).
        adesao = titular["_adesao"]
        entrou_depois = False
        if rng.random() < 0.15:
            limite = date(2025, 12, 1) if fim_titular is None else fim_titular.replace(day=1)
            candidata = somar_meses(adesao, rng.randint(1, 36))
            if candidata <= limite:
                adesao = candidata
                entrou_depois = True

        if grau == "CONJUGE":
            sexo = titular["_sexo"] if rng.random() < 0.08 else ("F" if titular["_sexo"] == "M" else "M")
            nascimento = _nascimento_por_idade(rng, max(18, idade_titular + rng.randint(-6, 6)))
        elif grau == "AGREGADO":
            sexo = rng.choice(["M", "F"])
            nascimento = _nascimento_por_idade(rng, min(92, idade_titular + rng.randint(20, 32)))
        else:
            sexo = rng.choice(["M", "F"])
            if entrou_depois and grau == "FILHO" and rng.random() < 0.6:
                # Recém-nascido incluído no mês seguinte ao nascimento.
                nascimento = adesao - timedelta(days=rng.randint(1, 28))
            else:
                nascimento = _nascimento_por_idade(rng, rng.randint(0, min(24, idade_titular - 18)))

        # Cancelamento: acompanha o titular; ~5% saem antes por conta própria.
        cancelamento = fim_titular
        motivo = titular["motivo_cancelamento"]
        if rng.random() < 0.05:
            limite_saida = FIM_PERIODO.replace(day=1) if fim_titular is None else fim_titular.replace(day=1)
            inicio_saida = max(adesao, INICIO_PERIODO)
            if inicio_saida < limite_saida:
                cancelamento = ultimo_dia(_mes_aleatorio(rng, inicio_saida, somar_meses(limite_saida, -1)))
                motivo = rng.choice(["PERDA_ELEGIBILIDADE", "PEDIDO_BENEFICIARIO"])

        dependente = criar_beneficiario(
            ctx,
            contrato=contrato,
            sexo=sexo,
            nascimento=nascimento,
            nome=_nome(ctx, sexo, sobrenome),
            tipo_vinculo="DEPENDENTE",
            id_titular=titular["id_beneficiario"],
            grau=grau,
            adesao=adesao,
            cancelamento=cancelamento,
            motivo=motivo,
            local=(titular["uf"], titular["municipio"]),
        )
        dependente["_titular"] = titular
        dependentes.append(dependente)
    return dependentes


def _gerar_familia(ctx: ContextoCadastro, contrato: dict) -> list[dict]:
    rng = ctx.rng
    tipo = contrato["tipo_contratacao"]
    adesao = (
        contrato["data_inicio"]
        if tipo == "INDIVIDUAL"
        else _sortear_adesao(ctx, contrato["data_inicio"], contrato["data_fim"])
    )
    cancelamento = _sortear_cancelamento(ctx, adesao)
    motivos, pesos = MOTIVOS_CANCELAMENTO_TITULAR[tipo]
    motivo = escolher_ponderado(rng, motivos, pesos) if cancelamento else None
    if contrato["data_fim"] is not None and (cancelamento is None or cancelamento > contrato["data_fim"]):
        cancelamento = contrato["data_fim"]
        motivo = "RESCISAO_CONTRATO"
    sexo = rng.choice(["M", "F"])
    idade = _idade_titular(rng, tipo)
    titular = criar_beneficiario(
        ctx,
        contrato=contrato,
        sexo=sexo,
        nascimento=_nascimento_por_idade(rng, idade),
        nome=_nome(ctx, sexo),
        tipo_vinculo="TITULAR",
        id_titular=None,
        grau=None,
        adesao=adesao,
        cancelamento=cancelamento,
        motivo=motivo,
        local=sortear_local(rng),
    )
    return [titular, *_gerar_dependentes(ctx, titular, contrato, idade)]


# --- Histórico de planos ---------------------------------------------------------------------


def _historico_da_familia(ctx: ContextoCadastro, familia: list[dict]) -> None:
    """Define o plano inicial e as mudanças de plano da família (dependentes seguem o titular)."""
    rng = ctx.rng
    titular = familia[0]
    opcoes, pesos = PLANOS_POR_TIPO[titular["_tipo_contratacao"]]
    plano = escolher_ponderado(rng, opcoes, pesos)
    eventos: list[tuple[date, str]] = [(titular["_adesao"], plano)]

    if rng.random() < ctx.config.proporcoes.familias_que_mudam_plano:
        inicio = max(somar_meses(titular["_adesao"], 1), date(2022, 1, 1))
        fim = date(2025, 12, 1) if titular["_fim"] is None else titular["_fim"].replace(day=1)
        if inicio <= fim:
            qtd = 2 if rng.random() < 0.15 else 1
            meses = sorted({_mes_aleatorio(rng, inicio, fim) for _ in range(qtd)})
            for mes in meses:
                atual = eventos[-1][1]
                novo = rng.choice([p for p in opcoes if p != atual])
                eventos.append((mes, novo))

    for membro in familia:
        fim_membro = membro["_fim"]
        plano_na_adesao = [p for d, p in eventos if d <= membro["_adesao"]][-1]
        historico = [(membro["_adesao"], plano_na_adesao)]
        for data_evento, plano_evento in eventos[1:]:
            if membro["_adesao"] < data_evento and (fim_membro is None or data_evento <= fim_membro):
                historico.append((data_evento, plano_evento))
        membro["_planos"] = historico


def plano_na_data(beneficiario: dict, data: date) -> str:
    """Plano vigente na data (R04): última movimentação com início ≤ data; antes da adesão, o primeiro."""
    escolhido = beneficiario["_planos"][0][1]
    for inicio, plano in beneficiario["_planos"]:
        if inicio <= data:
            escolhido = plano
    return escolhido


def gerar_movimentacoes(ctx: ContextoCadastro, beneficiarios: list[dict]) -> list[dict]:
    """Movimentações de plano (INCLUSAO + MUDANCA_PLANO) a partir do histórico verdadeiro."""
    movimentacoes = []
    for b in beneficiarios:
        for ordem, (inicio, plano) in enumerate(b["_planos"]):
            ctx.seq_movimentacao += 1
            movimentacoes.append(
                {
                    "id_movimentacao": f"MV{ctx.seq_movimentacao:07d}",
                    "id_beneficiario": b["id_beneficiario"],
                    "cod_plano": plano,
                    "data_inicio_vigencia": inicio.isoformat(),
                    "tipo_movimento": "INCLUSAO" if ordem == 0 else "MUDANCA_PLANO",
                }
            )
    return movimentacoes


# --- Orquestração ----------------------------------------------------------------------------


def gerar_cadastro(
    rng: random.Random, fake: Faker, config: Configuracao, empresas: list[dict]
) -> tuple[Cadastro, ContextoCadastro]:
    """Gera contratos, beneficiários e movimentações de plano."""
    ctx = ContextoCadastro(rng=rng, fake=fake, config=config)
    cadastro = Cadastro()
    coletivos = gerar_contratos_coletivos(rng, empresas)

    alvos = {
        "COLETIVO_EMPRESARIAL": config.volumes.beneficiarios_empresariais,
        "COLETIVO_ADESAO": config.volumes.beneficiarios_adesao,
    }
    familias: list[list[dict]] = []
    for tipo, alvo in alvos.items():
        contratos_tipo = [c for c in coletivos if c["tipo_contratacao"] == tipo]
        pesos = [c["_peso"] for c in contratos_tipo]
        total = 0
        while total < alvo:
            contrato = escolher_ponderado(rng, contratos_tipo, pesos)
            familia = _gerar_familia(ctx, contrato)
            familias.append(familia)
            total += len(familia)

    individuais = []
    for i in range(config.volumes.familias_individuais):
        adesao = (
            _mes_aleatorio(rng, INICIO_HISTORICO, date(2023, 12, 1))
            if rng.random() < config.proporcoes.adesao_antes_do_periodo
            else _mes_aleatorio(rng, INICIO_PERIODO, date(2025, 12, 1))
        )
        contrato = {
            "id_contrato": f"C{len(coletivos) + i + 1:05d}",
            "tipo_contratacao": "INDIVIDUAL",
            "cnpj_contratante": None,
            "data_inicio": adesao,
            "data_fim": None,
            "status": "ATIVO",
        }
        familia = _gerar_familia(ctx, contrato)
        if familia[0]["_fim"] is not None:
            contrato["data_fim"] = familia[0]["_fim"]
            contrato["status"] = "CANCELADO"
        individuais.append(contrato)
        familias.append(familia)

    for familia in familias:
        _historico_da_familia(ctx, familia)
        cadastro.beneficiarios.extend(familia)

    # Contratos coletivos que não receberam nenhuma família continuam existindo (sem vidas).
    for contrato in [*coletivos, *individuais]:
        cadastro.contratos.append(
            {
                "id_contrato": contrato["id_contrato"],
                "tipo_contratacao": contrato["tipo_contratacao"],
                "cnpj_contratante": contrato["cnpj_contratante"],
                "data_inicio": contrato["data_inicio"].isoformat(),
                "data_fim": contrato["data_fim"].isoformat() if contrato["data_fim"] else None,
                "status": contrato["status"],
            }
        )
    return cadastro, ctx


def ativo_no_mes(beneficiario: dict, competencia: date) -> bool:
    """R02 sobre a verdade do gerador: adesão ≤ 1º dia e fim nulo ou ≥ último dia."""
    fim = beneficiario["_fim"]
    return beneficiario["_adesao"] <= competencia and (fim is None or fim >= ultimo_dia(competencia))
