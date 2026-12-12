"""Financeiro: mensalidades (contraprestações) com pagamentos em dia, atrasados, parciais,
duplicados e não pagos (E19 e E20)."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from gerador.cadastro import ativo_no_mes, plano_na_data
from gerador.config import DATA_CORTE, Configuracao
from gerador.referencias import vigencia_do_preco
from gerador.util import competencias_do_periodo, faixa_rn63, somar_meses, ultimo_dia

# Comportamentos de pagamento (o rótulo vira motivo no manifesto quando relevante).
EM_DIA = "EM_DIA"
NUNCA_PAGA = "NUNCA_PAGA"
PAGAMENTO_PARCIAL = "PAGAMENTO_PARCIAL"
PAGAMENTO_COM_ATRASO = "PAGAMENTO_COM_ATRASO"
PAGAMENTO_EM_DUPLICIDADE = "PAGAMENTO_EM_DUPLICIDADE"


@dataclass
class Financeiro:
    mensalidades: list[dict] = field(default_factory=list)
    seq_mensalidade: int = 0


def preco_mensalidade(beneficiario: dict, competencia: date, precos: dict[tuple[str, int, str], int]) -> int:
    """R08: preço do plano vigente para a faixa etária no último dia da competência (em centavos).

    Para data de nascimento nula na origem (E18) o gerador usa a data verdadeira, como faria
    o sistema de faturamento da operadora.
    """
    plano = plano_na_data(beneficiario, competencia)
    faixa = faixa_rn63(beneficiario["_nascimento"], ultimo_dia(competencia))
    return precos[(plano, faixa, vigencia_do_preco(competencia))]


def _sortear_comportamento(rng: random.Random, config: Configuracao) -> str:
    p = config.proporcoes
    sorteio = rng.random()
    limites = [
        (p.mensalidade_nunca_paga, NUNCA_PAGA),
        (p.mensalidade_paga_parcial, PAGAMENTO_PARCIAL),
        (p.mensalidade_paga_atrasada, PAGAMENTO_COM_ATRASO),
        (p.mensalidade_paga_duplicada, PAGAMENTO_EM_DUPLICIDADE),
    ]
    acumulado = 0.0
    for prob, rotulo in limites:
        acumulado += prob
        if sorteio < acumulado:
            return rotulo
    return EM_DIA


def nova_mensalidade(
    fin: Financeiro,
    rng: random.Random,
    config: Configuracao,
    beneficiario: dict,
    competencia: date,
    valor: int,
) -> dict:
    """Cria uma mensalidade com vencimento no dia 10 e um comportamento de pagamento sorteado."""
    fin.seq_mensalidade += 1
    vencimento = competencia.replace(day=10)
    emissao = somar_meses(competencia, -1).replace(day=25)
    comportamento = _sortear_comportamento(rng, config)
    pagamento: date | None
    pago: int
    if comportamento == NUNCA_PAGA:
        pagamento, pago = None, 0
    elif comportamento == PAGAMENTO_PARCIAL:
        pagamento = vencimento - timedelta(days=rng.randint(0, 5))
        pago = int(round(valor * rng.uniform(0.3, 0.8)))
    elif comportamento == PAGAMENTO_COM_ATRASO:
        # Atraso de 1 a 50 dias: mesmo a competência de dez/2025 é paga antes da data de corte.
        pagamento = min(vencimento + timedelta(days=rng.randint(1, 50)), DATA_CORTE)
        pago = valor
    elif comportamento == PAGAMENTO_EM_DUPLICIDADE:
        pagamento = vencimento - timedelta(days=rng.randint(0, 5))
        pago = valor * 2
    else:
        pagamento = vencimento - timedelta(days=rng.randint(0, 7))
        pago = valor
    competencia_texto = competencia.strftime("%Y-%m")
    mensalidade = {
        "id_mensalidade": f"M{fin.seq_mensalidade:07d}",
        "id_fatura": f"FT-{beneficiario['id_contrato']}-{competencia.strftime('%Y%m')}",
        "id_contrato": beneficiario["id_contrato"],
        "id_beneficiario": beneficiario["id_beneficiario"],
        "competencia": competencia_texto,
        "data_emissao": emissao.isoformat(),
        "data_vencimento": vencimento.isoformat(),
        "valor_emitido": valor,
        "data_pagamento": pagamento.isoformat() if pagamento else None,
        "valor_pago": pago,
        "_comportamento": comportamento,
        "_beneficiario": beneficiario,
        "_competencia": competencia,
        "_valida": True,
    }
    fin.mensalidades.append(mensalidade)
    return mensalidade


def gerar_mensalidades(
    rng: random.Random,
    config: Configuracao,
    beneficiarios: list[dict],
    precos: dict[tuple[str, int, str], int],
) -> Financeiro:
    """Uma mensalidade por beneficiário ativo (verdade do gerador) por competência."""
    fin = Financeiro()
    for beneficiario in beneficiarios:
        for competencia in competencias_do_periodo():
            if ativo_no_mes(beneficiario, competencia):
                valor = preco_mensalidade(beneficiario, competencia, precos)
                nova_mensalidade(fin, rng, config, beneficiario, competencia, valor)
    return fin
