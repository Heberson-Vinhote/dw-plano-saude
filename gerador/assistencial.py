"""Assistencial: guias TISS e seus itens, com glosas e pagamentos.

A utilização é sorteada mês a mês para cada beneficiário ativo. A frequência e a gravidade dependem da idade
e do sexo, numa curva em J: recém-nascidos e crianças pequenas usam mais, a utilização cai dos 5 aos 23 anos
e sobe a partir daí, com internações mais longas, mais UTI e mais terapias de alto custo nos idosos.
Mulheres em idade fértil têm, além disso, internações obstétricas.

Cada procedimento só é sorteado para quem pode recebê-lo: a restrição de sexo e idade vem do seed
``seed_restricoes_procedimento.csv`` (ex.: parto só em mulheres de 14 a 50 anos, PSA só em homens a partir
de 40, UTI neonatal só antes de 1 ano). A idade é a completa na data do atendimento, como no DW (R06).
Valores monetários ficam em centavos inteiros até a gravação do CSV.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from gerador.cadastro import ativo_no_mes, plano_na_data
from gerador.config import DATA_CORTE, MOTIVOS_GLOSA_ROTINA, Configuracao
from gerador.util import (
    competencias_do_periodo,
    data_aleatoria,
    escolher_ponderado,
    idade_completa,
    poisson,
    ultimo_dia,
)

PRAZO_PAGAMENTO_DIAS: dict[str, tuple[int, int]] = {
    "HOSPITAL": (30, 60),
    "CLINICA": (20, 40),
    "LABORATORIO": (15, 35),
    "CENTRO_DIAGNOSTICO": (20, 40),
    "MEDICO": (10, 30),
}
GRUPOS_HOSPITALARES = ("INTERNACAO", "CIRURGIA")

CONSULTA_PEDIATRIA = "Consulta em consultório - pediatria"
CONSULTA_GINECOLOGIA = "Consulta em consultório - ginecologia"


@dataclass(frozen=True)
class Perfil:
    """Sexo e idade completa do beneficiário na data do atendimento."""

    sexo: str
    idade: int

    @classmethod
    def de(cls, beneficiario: dict, data: date) -> Perfil:
        return cls(beneficiario["_sexo"], max(idade_completa(beneficiario["_nascimento"], data), 0))


@dataclass
class Assistencial:
    """Guias e itens gerados."""

    guias: list[dict] = field(default_factory=list)
    itens: list[dict] = field(default_factory=list)
    seq_guia: int = 0


@dataclass
class Rede:
    """Índices da rede credenciada e do catálogo de procedimentos para sorteios rápidos."""

    por_tipo_uf: dict[tuple[str, str], list[dict]]
    por_tipo: dict[str, list[dict]]
    por_papel: dict[str, list[dict]]
    por_descricao: dict[str, dict]
    _elegiveis: dict[tuple[str, str, int], list[dict]] = field(default_factory=dict)

    @classmethod
    def montar(cls, prestadores: list[dict], procedimentos: list[dict]) -> Rede:
        por_tipo_uf: dict[tuple[str, str], list[dict]] = {}
        por_tipo: dict[str, list[dict]] = {}
        for p in prestadores:
            por_tipo_uf.setdefault((p["tipo_prestador"], p["uf"]), []).append(p)
            por_tipo.setdefault(p["tipo_prestador"], []).append(p)
        por_papel: dict[str, list[dict]] = {}
        for proc in procedimentos:
            por_papel.setdefault(proc["_papel"], []).append(proc)
        return cls(por_tipo_uf, por_tipo, por_papel, {p["descricao"]: p for p in procedimentos})

    def prestador(self, rng: random.Random, tipo: str, uf: str, data: date) -> dict:
        """Prestador do tipo pedido, credenciado na data, de preferência na UF do beneficiário."""
        locais = self.por_tipo_uf.get((tipo, uf), [])
        candidatos = locais if locais and rng.random() < 0.85 else self.por_tipo[tipo]
        for _ in range(50):
            p = rng.choice(candidatos)
            if credenciado_na_data(p, data):
                return p
        validos = [p for p in self.por_tipo[tipo] if credenciado_na_data(p, data)]
        return rng.choice(validos)

    def elegiveis(self, papel: str, perfil: Perfil) -> list[dict]:
        """Procedimentos do papel que o perfil pode receber (lista em cache, na ordem do catálogo)."""
        chave = (papel, perfil.sexo, perfil.idade)
        if chave not in self._elegiveis:
            lista = [p for p in self.por_papel[papel] if p["_restricao"].permite(perfil.sexo, perfil.idade)]
            if not lista:
                raise ValueError(f"Nenhum procedimento do papel {papel!r} para {perfil}")
            self._elegiveis[chave] = lista
        return self._elegiveis[chave]

    def procedimento(self, rng: random.Random, papel: str, perfil: Perfil) -> dict:
        return rng.choice(self.elegiveis(papel, perfil))

    def amostra(self, rng: random.Random, papel: str, perfil: Perfil, qtd: int) -> list[dict]:
        elegiveis = self.elegiveis(papel, perfil)
        return rng.sample(elegiveis, min(qtd, len(elegiveis)))


def credenciado_na_data(prestador: dict, data: date) -> bool:
    fim = prestador["_descredenciamento"]
    return prestador["_credenciamento"] <= data and (fim is None or data <= fim)


# --- Taxas de utilização ---------------------------------------------------------------------


def multiplicadores_utilizacao(idade: int, sexo: str) -> tuple[float, float, float]:
    """Multiplicadores de frequência de (consulta, SP/SADT, internação clínica ou cirúrgica) por idade e sexo.

    Curva em J: alta no 1º ano de vida, mínima entre 5 e 23 anos, crescente a partir dos 40.
    Mulheres de 19 a 48 anos usam mais consulta e exame (pré-natal, ginecologia, rastreio); as internações
    obstétricas são sorteadas à parte, em ``taxa_obstetrica_mensal``.
    """
    feminino = sexo == "F"
    if idade == 0:
        return 2.4, 1.1, 2.0
    if idade <= 4:
        return 1.65, 0.85, 1.0
    if idade <= 18:
        return 0.74, 0.48, 0.33
    if idade <= 23:
        return (0.8, 0.7, 0.4) if feminino else (0.5, 0.45, 0.35)
    if idade <= 28:
        return (0.95, 1.0, 0.35) if feminino else (0.55, 0.55, 0.35)
    if idade <= 33:
        return (1.0, 1.05, 0.45) if feminino else (0.6, 0.6, 0.45)
    if idade <= 38:
        return (1.15, 1.2, 0.6) if feminino else (0.7, 0.7, 0.55)
    if idade <= 43:
        return (1.15, 1.25, 0.75) if feminino else (0.85, 0.95, 0.7)
    if idade <= 48:
        return (1.35, 1.5, 1.05) if feminino else (1.05, 1.15, 1.0)
    if idade <= 53:
        return 1.35, 1.75, 1.6
    if idade <= 58:
        return 1.55, 2.05, 2.05
    if idade <= 68:
        return 1.85, 2.6, 3.0
    if idade <= 78:
        return 2.1, 3.05, 4.5
    return 2.3, 3.35, 5.8


def taxa_obstetrica_mensal(idade: int, sexo: str) -> float:
    """Probabilidade mensal de internação para parto (só mulheres de 15 a 44 anos)."""
    if sexo != "F" or idade < 15 or idade > 44:
        return 0.0
    if idade <= 18:
        return 0.0012
    if idade <= 23:
        return 0.0025
    if idade <= 28:
        return 0.0025
    if idade <= 34:
        return 0.0035
    if idade <= 39:
        return 0.003
    return 0.0008


def gravidade(idade: int) -> tuple[float, float, float, float]:
    """(fator de permanência, prob. de UTI, prob. de terapia de alto custo, prob. de exame de alto custo).

    Idosos ficam mais tempo internados, vão mais para a UTI e fazem mais quimioterapia, hemodiálise e imagem
    de alta complexidade; recém-nascidos têm mais UTI (neonatal).
    """
    if idade == 0:
        return 1.0, 0.25, 0.01, 0.05
    if idade <= 18:
        return 0.8, 0.06, 0.02, 0.10
    if idade <= 39:
        return 0.9, 0.07, 0.03, 0.16
    if idade <= 58:
        return 1.1, 0.12, 0.08, 0.24
    if idade <= 68:
        return 1.35, 0.2, 0.14, 0.30
    return 1.6, 0.28, 0.18, 0.34


# --- Construção de guias e itens -------------------------------------------------------------


def _novo_numero_guia(assist: Assistencial) -> str:
    assist.seq_guia += 1
    return f"G{assist.seq_guia:08d}"


def _item(proc: dict, quantidade: int, rng: random.Random) -> dict:
    apresentado = int(round(proc["_valor_centavos"] * quantidade * rng.uniform(0.95, 1.30)))
    return {
        "cod_tuss": proc["cod_tuss"],
        "quantidade": quantidade,
        "valor_apresentado": apresentado,
        "valor_glosado": 0,
        "motivo_glosa": None,
        "status_item": None,
        "data_pagamento": None,
        "valor_pago": 0,
        "_grupo": proc["grupo"],
    }


def _itens_sadt(rng: random.Random, rede: Rede, tipo_prestador: str, perfil: Perfil) -> list[dict]:
    _, _, prob_terapia_alto_custo, prob_exame_alto_custo = gravidade(perfil.idade)
    if tipo_prestador == "LABORATORIO":
        qtd = escolher_ponderado(rng, [1, 2, 3, 4, 5, 6], [0.03, 0.06, 0.11, 0.20, 0.28, 0.32])
        return [_item(p, 1, rng) for p in rede.amostra(rng, "exame_lab", perfil, qtd)]
    if tipo_prestador == "CENTRO_DIAGNOSTICO":
        qtd = escolher_ponderado(rng, [1, 2, 3], [0.5, 0.35, 0.15])
        itens = []
        for _ in range(qtd):
            papel = "exame_alto_custo" if rng.random() < prob_exame_alto_custo else "exame_imagem"
            itens.append(_item(rede.procedimento(rng, papel, perfil), 1, rng))
        return itens
    # Clínica: terapias em sessões (quantidade > 1) ou exames de imagem simples.
    if rng.random() < 0.65:
        if rng.random() < prob_terapia_alto_custo:
            return [_item(rede.procedimento(rng, "terapia_alto_custo", perfil), rng.randint(1, 4), rng)]
        return [_item(rede.procedimento(rng, "terapia", perfil), rng.randint(1, 10), rng)]
    qtd = escolher_ponderado(rng, [1, 2, 3], [0.4, 0.4, 0.2])
    return [_item(rede.procedimento(rng, "exame_imagem", perfil), 1, rng) for _ in range(qtd)]


def _itens_internacao(
    rng: random.Random,
    rede: Rede,
    perfil: Perfil,
    acomodacao: str,
    permanencia: int,
    cirurgia: dict | None,
    sem_exames: bool,
    obstetrica: bool = False,
) -> list[dict]:
    """Itens da conta hospitalar. ``cirurgia`` é o procedimento cirúrgico principal (None = internação clínica)."""
    apartamento = acomodacao == "APARTAMENTO"
    if obstetrica:
        papel_diaria = "diaria_obstetrica_apartamento" if apartamento else "diaria_obstetrica_enfermaria"
    else:
        papel_diaria = "diaria_apartamento" if apartamento else "diaria_enfermaria"
    _, prob_uti, _, _ = gravidade(perfil.idade)
    itens = []
    dias_uti = rng.randint(1, min(5, permanencia)) if not obstetrica and rng.random() < prob_uti else 0
    if dias_uti:
        itens.append(_item(rede.procedimento(rng, "diaria_uti", perfil), dias_uti, rng))
    if permanencia - dias_uti > 0:
        itens.append(_item(rede.procedimento(rng, papel_diaria, perfil), permanencia - dias_uti, rng))
    for papel, minimo, maximo in (("taxa", 1, 3), ("material", 1, 2), ("medicamento", 1, 2)):
        for proc in rede.amostra(rng, papel, perfil, rng.randint(minimo, maximo)):
            itens.append(_item(proc, 1, rng))
    if not sem_exames:
        for _ in range(rng.randint(0, 4)):
            papel = rng.choice(["exame_lab", "exame_lab", "exame_imagem"])
            itens.append(_item(rede.procedimento(rng, papel, perfil), 1, rng))
    if cirurgia is not None:
        itens.append(_item(cirurgia, 1, rng))
        if not obstetrica and rng.random() < 0.12:
            itens.append(_item(rede.procedimento(rng, "opme", perfil), 1, rng))
    return itens


def aplicar_glosa_natural(rng: random.Random, itens: list[dict], fator_prestador: float, config: Configuracao) -> None:
    """Glosas de rotina (parciais ou totais) com motivos do seed de motivos de glosa."""
    for item in itens:
        prob = config.proporcoes.prob_glosa_item * fator_prestador
        if item["_grupo"] in GRUPOS_HOSPITALARES:
            prob *= 1.3
        if rng.random() < prob:
            fracao = 1.0 if rng.random() < 0.35 else rng.uniform(0.1, 0.6)
            item["valor_glosado"] = int(round(item["valor_apresentado"] * fracao))
            item["motivo_glosa"] = rng.choice(MOTIVOS_GLOSA_ROTINA)


def liquidar(rng: random.Random, guia: dict, itens: list[dict], tipo_prestador: str) -> None:
    """R11: itens pagos têm valor_pago = aprovado; o que venceria depois da data de corte fica A_PAGAR."""
    minimo, maximo = PRAZO_PAGAMENTO_DIAS[tipo_prestador]
    pagamento = guia["_apresentacao"] + timedelta(days=rng.randint(minimo, maximo))
    for item in itens:
        if pagamento <= DATA_CORTE:
            item["status_item"] = "PAGO"
            item["data_pagamento"] = pagamento.isoformat()
            item["valor_pago"] = item["valor_apresentado"] - item["valor_glosado"]
        else:
            item["status_item"] = "A_PAGAR"
            item["data_pagamento"] = None
            item["valor_pago"] = 0


def montar_guia(
    assist: Assistencial,
    rng: random.Random,
    *,
    beneficiario: dict,
    prestador: dict,
    tipo_guia: str,
    carater: str,
    atendimento: date,
    itens: list[dict],
    alta: date | None = None,
) -> tuple[dict, list[dict]]:
    """Monta a guia, numera os itens e sorteia a data de apresentação (≤ data de corte)."""
    numero = _novo_numero_guia(assist)
    base = alta or atendimento
    apresentacao = min(base + timedelta(days=rng.randint(3, 40)), DATA_CORTE)
    guia = {
        "numero_guia": numero,
        "id_beneficiario": beneficiario["id_beneficiario"],
        "id_prestador": prestador["id_prestador"],
        "tipo_guia": tipo_guia,
        "carater_atendimento": carater,
        "data_atendimento": atendimento.isoformat(),
        "data_alta": alta.isoformat() if alta else None,
        "data_apresentacao": apresentacao.isoformat(),
        "_atendimento": atendimento,
        "_apresentacao": apresentacao,
        "_beneficiario": beneficiario,
        "_tipo_prestador": prestador["tipo_prestador"],
        "_fator_glosa": prestador["_fator_glosa"],
    }
    for seq, item in enumerate(itens, start=1):
        item["numero_guia"] = numero
        item["seq_item"] = seq
    return guia, itens


def gerar_internacao(
    assist: Assistencial,
    rng: random.Random,
    rede: Rede,
    planos: dict[str, dict],
    beneficiario: dict,
    atendimento: date,
    *,
    sem_exames: bool = False,
    cirurgica: bool | None = None,
    obstetrica: bool = False,
) -> list[tuple[dict, list[dict]]]:
    """Guia de internação (e, se cirúrgica ou parto, a guia de honorário do cirurgião ou obstetra)."""
    plano = planos[plano_na_data(beneficiario, atendimento)]
    perfil = Perfil.de(beneficiario, atendimento)
    if obstetrica:
        permanencia = rng.choice([1, 2, 2, 2, 3, 3, 4])
        cirurgia = rede.por_descricao["Cesariana" if rng.random() < 0.8 else "Parto normal"]
        eh_cirurgica = True
    else:
        fator_permanencia, _, _, _ = gravidade(perfil.idade)
        permanencia = 1 + min(int(rng.expovariate(1 / (3.2 * fator_permanencia))), 29)
        eh_cirurgica = rng.random() < 0.42 if cirurgica is None else cirurgica
        cirurgia = rede.procedimento(rng, "cirurgia", perfil) if eh_cirurgica else None
    alta = atendimento + timedelta(days=permanencia)
    hospital = rede.prestador(rng, "HOSPITAL", beneficiario["uf"], atendimento)
    carater = "URGENCIA" if rng.random() < 0.6 else "ELETIVO"
    itens = _itens_internacao(
        rng, rede, perfil, plano["acomodacao"], permanencia, cirurgia, sem_exames, obstetrica=obstetrica
    )
    resultado = [
        montar_guia(
            assist,
            rng,
            beneficiario=beneficiario,
            prestador=hospital,
            tipo_guia="INTERNACAO",
            carater=carater,
            atendimento=atendimento,
            itens=itens,
            alta=alta,
        )
    ]
    if eh_cirurgica and not sem_exames:
        cirurgiao = rede.prestador(rng, "MEDICO", beneficiario["uf"], atendimento)
        # O honorário cobra a mesma cirurgia da conta hospitalar e, às vezes, um segundo procedimento do mesmo ato.
        itens_honorario = [_item(cirurgia, 1, rng)]
        if not obstetrica and rng.random() < 0.5:
            itens_honorario.append(_item(rede.procedimento(rng, "cirurgia", perfil), 1, rng))
        resultado.append(
            montar_guia(
                assist,
                rng,
                beneficiario=beneficiario,
                prestador=cirurgiao,
                tipo_guia="HONORARIO",
                carater=carater,
                atendimento=atendimento,
                itens=itens_honorario,
            )
        )
    return resultado


def gerar_consulta(
    assist: Assistencial, rng: random.Random, rede: Rede, beneficiario: dict, atendimento: date
) -> tuple[dict, list[dict]]:
    urgencia = rng.random() < 0.15
    tipo_prestador = "MEDICO" if rng.random() < 0.7 else "CLINICA"
    prestador = rede.prestador(rng, tipo_prestador, beneficiario["uf"], atendimento)
    perfil = Perfil.de(beneficiario, atendimento)
    if urgencia:
        proc = rede.procedimento(rng, "consulta_ps", perfil)
    elif perfil.idade <= 12 and rng.random() < 0.65:
        proc = rede.por_descricao[CONSULTA_PEDIATRIA]  # crianças vão sobretudo ao pediatra
    elif perfil.sexo == "F" and 15 <= perfil.idade <= 64 and rng.random() < 0.2:
        proc = rede.por_descricao[CONSULTA_GINECOLOGIA]
    else:
        proc = rede.procedimento(rng, "consulta", perfil)
    return montar_guia(
        assist,
        rng,
        beneficiario=beneficiario,
        prestador=prestador,
        tipo_guia="CONSULTA",
        carater="URGENCIA" if urgencia else "ELETIVO",
        atendimento=atendimento,
        itens=[_item(proc, 1, rng)],
    )


def gerar_sadt(
    assist: Assistencial, rng: random.Random, rede: Rede, beneficiario: dict, atendimento: date
) -> tuple[dict, list[dict]]:
    tipo_prestador = escolher_ponderado(rng, ["LABORATORIO", "CENTRO_DIAGNOSTICO", "CLINICA"], [0.55, 0.25, 0.20])
    prestador = rede.prestador(rng, tipo_prestador, beneficiario["uf"], atendimento)
    return montar_guia(
        assist,
        rng,
        beneficiario=beneficiario,
        prestador=prestador,
        tipo_guia="SP_SADT",
        carater="URGENCIA" if rng.random() < 0.1 else "ELETIVO",
        atendimento=atendimento,
        itens=_itens_sadt(rng, rede, tipo_prestador, Perfil.de(beneficiario, atendimento)),
    )


def finalizar(
    assist: Assistencial,
    rng: random.Random,
    config: Configuracao,
    pares: list[tuple[dict, list[dict]]],
    *,
    glosa_natural: bool = True,
) -> None:
    """Aplica glosa e pagamento e guarda as guias e os itens."""
    for guia, itens in pares:
        if glosa_natural:
            aplicar_glosa_natural(rng, itens, guia["_fator_glosa"], config)
        liquidar(rng, guia, itens, guia["_tipo_prestador"])
        assist.guias.append(guia)
        assist.itens.extend(itens)


def gerar_utilizacao(
    config: Configuracao,
    beneficiarios: list[dict],
    planos: list[dict],
    rede: Rede,
) -> Assistencial:
    """Utilização natural: só dentro da vigência verdadeira de cada beneficiário.

    Cada beneficiário tem o próprio gerador aleatório, semeado pela seed e pelo id. Assim a utilização de uma
    pessoa não depende da ordem nem da calibração das outras: mudar a taxa de uma faixa etária não reembaralha
    os sorteios das demais, e a reprodutibilidade (mesma seed, mesmos CSVs) continua garantida.
    """
    assist = Assistencial()
    planos_idx = {p["cod_plano"]: p for p in planos}
    prop = config.proporcoes
    for beneficiario in beneficiarios:
        rng = random.Random(f"utilizacao:{config.seed}:{beneficiario['id_beneficiario']}")
        for competencia in competencias_do_periodo():
            if not ativo_no_mes(beneficiario, competencia):
                continue
            meio_do_mes = competencia.replace(day=15)
            idade = idade_completa(beneficiario["_nascimento"], meio_do_mes)
            m_cons, m_sadt, m_int = multiplicadores_utilizacao(idade, beneficiario["_sexo"])
            fim_mes = ultimo_dia(competencia)
            pares: list[tuple[dict, list[dict]]] = []
            for _ in range(poisson(rng, prop.taxa_consulta * m_cons)):
                pares.append(gerar_consulta(assist, rng, rede, beneficiario, data_aleatoria(rng, competencia, fim_mes)))
            for _ in range(poisson(rng, prop.taxa_sadt * m_sadt)):
                pares.append(gerar_sadt(assist, rng, rede, beneficiario, data_aleatoria(rng, competencia, fim_mes)))
            plano = planos_idx[plano_na_data(beneficiario, competencia)]
            if plano["segmentacao"] != "AMBULATORIAL":
                if rng.random() < prop.taxa_internacao * m_int:
                    data = data_aleatoria(rng, competencia, fim_mes)
                    pares.extend(gerar_internacao(assist, rng, rede, planos_idx, beneficiario, data))
                if rng.random() < taxa_obstetrica_mensal(idade, beneficiario["_sexo"]):
                    data = data_aleatoria(rng, competencia, fim_mes)
                    if taxa_obstetrica_mensal(idade_completa(beneficiario["_nascimento"], data), "F") > 0:
                        pares.extend(
                            gerar_internacao(assist, rng, rede, planos_idx, beneficiario, data, obstetrica=True)
                        )
            finalizar(assist, rng, config, pares)
    return assist
