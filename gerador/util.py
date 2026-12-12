"""Funções auxiliares de datas, idade, sorteios e dinheiro usadas por todo o gerador."""

from __future__ import annotations

import calendar
import math
import random
from datetime import date, timedelta

from gerador.config import FAIXAS_RN63, FIM_PERIODO, INICIO_PERIODO


def primeiro_dia(d: date) -> date:
    """Primeiro dia do mês de ``d``."""
    return d.replace(day=1)


def ultimo_dia(d: date) -> date:
    """Último dia do mês de ``d``."""
    return d.replace(day=calendar.monthrange(d.year, d.month)[1])


def somar_meses(d: date, meses: int) -> date:
    """Soma meses a uma data que já está no dia 1."""
    indice = d.year * 12 + (d.month - 1) + meses
    return date(indice // 12, indice % 12 + 1, 1)


def indice_mes(d: date) -> int:
    """Número sequencial do mês (para comparar e iterar competências)."""
    return d.year * 12 + (d.month - 1)


def competencias_do_periodo() -> list[date]:
    """Primeiro dia de cada uma das 24 competências do período analisado."""
    meses = indice_mes(FIM_PERIODO) - indice_mes(INICIO_PERIODO) + 1
    return [somar_meses(INICIO_PERIODO, i) for i in range(meses)]


def idade_completa(nascimento: date, evento: date) -> int:
    """Idade em anos completos na data do evento.

    Quem nasceu em 29/02 completa anos em 01/03 nos anos não bissextos
    (mesma regra da macro dbt ``faixa_etaria``).
    """
    ajuste = 1 if (evento.month, evento.day) < (nascimento.month, nascimento.day) else 0
    return evento.year - nascimento.year - ajuste


def faixa_rn63(nascimento: date | None, evento: date) -> int:
    """Código da faixa etária RN 63 (1 a 10) na data do evento; 0 se a data de nascimento for nula."""
    if nascimento is None:
        return 0
    idade = idade_completa(nascimento, evento)
    for codigo, minimo, maximo in FAIXAS_RN63:
        if minimo <= idade <= maximo:
            return codigo
    return 10


def data_aleatoria(rng: random.Random, inicio: date, fim: date) -> date:
    """Data uniforme entre ``inicio`` e ``fim`` (inclusive)."""
    return inicio + timedelta(days=rng.randint(0, (fim - inicio).days))


def poisson(rng: random.Random, media: float) -> int:
    """Sorteio de Poisson (algoritmo de Knuth, adequado para médias pequenas)."""
    if media <= 0:
        return 0
    limite = math.exp(-media)
    k = 0
    produto = rng.random()
    while produto > limite:
        k += 1
        produto *= rng.random()
    return k


def escolher_ponderado(rng: random.Random, opcoes: list, pesos: list[float]):
    """Escolhe um elemento de ``opcoes`` com os pesos informados."""
    return rng.choices(opcoes, weights=pesos, k=1)[0]


def centavos_para_texto(centavos: int) -> str:
    """Converte centavos inteiros em texto decimal com duas casas (ex.: 12345 -> '123.45')."""
    sinal = "-" if centavos < 0 else ""
    absoluto = abs(centavos)
    return f"{sinal}{absoluto // 100}.{absoluto % 100:02d}"


def reais_para_centavos(valor: float) -> int:
    """Arredonda um valor em reais para centavos inteiros."""
    return int(round(valor * 100))


def data_para_texto(d: date | None) -> str | None:
    """Data em ISO (AAAA-MM-DD) ou ``None``."""
    return d.isoformat() if d is not None else None


def apenas_digitos(texto: str) -> str:
    """Remove tudo o que não for dígito."""
    return "".join(c for c in texto if c.isdigit())


def mascarar_cpf(digitos: str) -> str:
    """Formata 11 dígitos como CPF com máscara."""
    return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"


def mascarar_cnpj(digitos: str) -> str:
    """Formata 14 dígitos como CNPJ com máscara."""
    return f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/{digitos[8:12]}-{digitos[12:]}"
