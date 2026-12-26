"""As respostas publicadas em docs/resultados.md fecham entre si (totais, subtotais, percentuais e fluxos).

O teste lê só o arquivo versionado, sem o DW nem o dbt. Como `make verificar` (alvo `verificar-resultados`) garante que
o arquivo é igual ao que o DW produz, testar o arquivo é testar as respostas.

Para conferir outro arquivo (ex.: a versão de outra branch), aponte a variável de ambiente RESULTADOS_MD para ele:

    RESULTADOS_MD=/tmp/res-main.md .venv/bin/python -m pytest tests_scripts/test_resultados_fecham.py

Tolerância: cada número publicado foi arredondado e pode estar a até meia unidade da última casa do valor exato. Uma
soma de n números arredondados (contando o total que ela deve igualar) pode então errar até n × meia casa; é a
tolerância de cada comparação (ex.: 0,005 × n para valores com 2 casas).
"""

import os
from decimal import Decimal
from functools import cache
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
CAMINHO = Path(os.environ.get("RESULTADOS_MD") or RAIZ / "docs" / "resultados.md")

CENTAVO = 2  # casas decimais dos valores em R$
VIDAS_ANO = 1  # casas decimais de vidas_ano (Q07)


def tolerancia(casas: int, parcelas: int) -> Decimal:
    """Erro máximo de uma soma de `parcelas` números arredondados a `casas` casas decimais."""
    return Decimal(5).scaleb(-casas - 1) * parcelas


def numero(texto: str) -> Decimal | None:
    """Número no padrão brasileiro ("1.234,56") para Decimal; "—" (valor ausente) vira None."""
    if texto == "—":
        return None
    return Decimal(texto.replace(".", "").replace(",", "."))


def exigir(texto: str, onde: str) -> Decimal:
    """Como `numero`, mas um "—" é erro: a conta de fechamento precisa do valor."""
    resultado = numero(texto)
    if resultado is None:
        raise AssertionError(f"{onde}: valor ausente ('—') onde o fechamento precisa de um número")
    return resultado


@cache
def tabela(pergunta: str) -> tuple[dict[str, str], ...]:
    """Linhas da tabela da pergunta (ex.: "q02"): as linhas `|` entre a âncora <a id="q02"> e o primeiro <details>."""
    texto = CAMINHO.read_text(encoding="utf-8")
    ancora = f'<a id="{pergunta}"></a>'
    if ancora not in texto:
        raise AssertionError(f"âncora {ancora} não encontrada em {CAMINHO}")
    trecho = texto.split(ancora, 1)[1].split("<details>", 1)[0]
    linhas = [
        [celula.strip() for celula in linha.strip().strip("|").split("|")]
        for linha in trecho.splitlines()
        if linha.startswith("|")
    ]
    if len(linhas) < 3:
        raise AssertionError(f"tabela da {pergunta.upper()} vazia ou sem cabeçalho em {CAMINHO}")
    cabecalho, _separador, *dados = linhas
    return tuple(dict(zip(cabecalho, linha, strict=True)) for linha in dados)


def coluna(pergunta: str, nome: str) -> list[str]:
    """Valores (texto) de uma coluna da tabela da pergunta; erro claro se a coluna não existir."""
    linhas = tabela(pergunta)
    if nome not in linhas[0]:
        raise AssertionError(f"coluna {nome!r} não existe na {pergunta.upper()}; colunas: {list(linhas[0])}")
    return [linha[nome] for linha in linhas]


def valor(pergunta: str, nome: str, **filtro: str) -> Decimal:
    """Valor numérico da coluna `nome` na única linha da pergunta que casa com o filtro (coluna=texto)."""
    for chave in [nome, *filtro]:
        coluna(pergunta, chave)
    achadas = [linha for linha in tabela(pergunta) if all(linha[c] == v for c, v in filtro.items())]
    if len(achadas) != 1:
        raise AssertionError(f"{pergunta.upper()}: esperava 1 linha com {filtro}, achei {len(achadas)}")
    return exigir(achadas[0][nome], f"{pergunta.upper()} {nome} {filtro}")


def soma(pergunta: str, nome: str, **filtro: str) -> tuple[Decimal, int]:
    """Soma da coluna `nome` nas linhas da pergunta que casam com o filtro, e quantas linhas entraram."""
    for chave in [nome, *filtro]:
        coluna(pergunta, chave)
    linhas = [linha for linha in tabela(pergunta) if all(linha[c] == v for c, v in filtro.items())]
    valores = [exigir(linha[nome], f"{pergunta.upper()} {nome} {next(iter(linha.values()))}") for linha in linhas]
    return sum(valores), len(valores)


def fecha(obtido: Decimal, esperado: Decimal, tol: Decimal, o_que: str) -> None:
    diferenca = abs(obtido - esperado)
    assert diferenca <= tol, f"{o_que} não fecha: {obtido} ≠ {esperado} (diferença {diferenca}, tolerância {tol})"


def planos(pergunta: str, excluir: str) -> list[dict[str, str]]:
    return [linha for linha in tabela(pergunta) if linha["cod_plano"] != excluir]


@pytest.mark.parametrize("nome", ["receita_2025", "despesa_2025"])
def test_q01_operadora_e_a_soma_dos_planos(nome):
    linhas = planos("q01", excluir="OPERADORA")
    total = sum(exigir(linha[nome], f"Q01 {nome} {linha['cod_plano']}") for linha in linhas)
    fecha(total, valor("q01", nome, cod_plano="OPERADORA"), tolerancia(CENTAVO, len(linhas) + 1), f"Q01 {nome}")


@pytest.mark.parametrize(("nome_q02", "nome_q01"), [("receita", "receita_2025"), ("despesa", "despesa_2025")])
def test_q02_faixas_somam_a_operadora_da_q01(nome_q02, nome_q01):
    total, n = soma("q02", nome_q02)
    esperado = valor("q01", nome_q01, cod_plano="OPERADORA")
    fecha(total, esperado, tolerancia(CENTAVO, n + 1), f"Q02 Σ {nome_q02} das faixas × Q01 OPERADORA {nome_q01}")


def test_q02_faixa_com_despesa_tem_pct_de_internacao():
    """Faixa com despesa e sem internação tem 0,0% de internação, não "—" (NULL de sum sobre zero linhas)."""
    sem_pct = [
        linha["faixa_etaria"]
        for linha in tabela("q02")
        if (numero(linha["despesa"]) or 0) > 0 and numero(linha["pct_despesa_internacao"]) is None
    ]
    assert not sem_pct, f"Q02: faixas com despesa e pct_despesa_internacao '—' (devia ser 0,0): {sem_pct}"


def test_q02_vidas_mes_batem_com_vidas_ano_da_q07():
    total, _n = soma("q02", "vidas_mes")  # inteiros, sem arredondamento
    vidas_ano = valor("q07", "vidas_ano", ano="2025", tipo_contratacao="TOTAL")
    # vidas_ano tem 1 casa (meia casa = 0,05); ao virar vidas-mês (× 12) o erro também multiplica por 12.
    fecha(total, vidas_ano * 12, tolerancia(VIDAS_ANO, 1) * 12, "Q02 Σ vidas_mes × Q07 2025 TOTAL vidas_ano × 12")


@pytest.mark.parametrize("nome", ["despesa", "vidas_mes"])
def test_q03_total_e_a_soma_dos_planos_e_dos_subtotais(nome):
    total = valor("q03", nome, tipo_contratacao="TOTAL")
    por_plano = planos("q03", excluir="(subtotal)")
    subtotais = [
        linha for linha in tabela("q03") if linha["cod_plano"] == "(subtotal)" and linha["tipo_contratacao"] != "TOTAL"
    ]
    soma_planos = sum(exigir(linha[nome], f"Q03 {nome} {linha['cod_plano']}") for linha in por_plano)
    soma_subtotais = sum(exigir(linha[nome], f"Q03 {nome} {linha['tipo_contratacao']}") for linha in subtotais)
    if nome == "despesa":
        tol_planos = tolerancia(CENTAVO, len(por_plano) + 1)
        tol_subtotais = tolerancia(CENTAVO, len(subtotais) + 1)
    else:  # vidas_mes é soma de inteiros, sem arredondamento: tem de bater exato
        tol_planos = tol_subtotais = Decimal(0)
    fecha(soma_planos, total, tol_planos, f"Q03 Σ {nome} dos planos × TOTAL")
    fecha(soma_subtotais, total, tol_subtotais, f"Q03 Σ {nome} dos subtotais × TOTAL")


@pytest.mark.parametrize("tipo", ["COLETIVO_ADESAO", "COLETIVO_EMPRESARIAL", "INDIVIDUAL"])
def test_q03_vidas_mes_por_tipo_batem_com_a_q07(tipo):
    vidas_mes = valor("q03", "vidas_mes", tipo_contratacao=tipo, cod_plano="(subtotal)")
    vidas_ano = sum(valor("q07", "vidas_ano", ano=ano, tipo_contratacao=tipo) for ano in ("2024", "2025"))
    # Duas parcelas de vidas_ano (1 casa cada); o erro de meia casa multiplica por 12 ao virar vidas-mês.
    fecha(vidas_mes, vidas_ano * 12, tolerancia(VIDAS_ANO, 2) * 12, f"Q03 vidas_mes {tipo} × Q07 (2024 + 2025) × 12")


def test_q10_soma_a_despesa_total_da_q03():
    total, n = soma("q10", "valor_aprovado")
    esperado = valor("q03", "despesa", tipo_contratacao="TOTAL")
    fecha(total, esperado, tolerancia(CENTAVO, n + 1), "Q10 Σ valor_aprovado × Q03 TOTAL despesa")
    pct, n = soma("q10", "pct_despesa")
    fecha(pct, Decimal(100), tolerancia(1, n), "Q10 Σ pct_despesa × 100")


def test_q06_grupos_cobrem_a_despesa_total_e_percentuais_batem():
    total = valor("q03", "despesa", tipo_contratacao="TOTAL")  # mesma base: todos os itens de 2024–2025
    grupos, n = soma("q06", "valor_aprovado", nivel="GRUPO")
    assert grupos <= total + tolerancia(CENTAVO, n + 1), f"Q06: Σ grupos ({grupos}) passa do total ({total})"
    # O resto é só o membro desconhecido (-1, TUSS inexistente, E15), que hoje é 0,11% da despesa.
    cobertura = 100 * grupos / total
    assert cobertura >= Decimal("99.5"), f"Q06: os grupos cobrem só {cobertura:.2f}% da despesa total ({total})"
    for linha in tabela("q06"):
        # Meia casa do percentual publicado; os centavos arredondados mudam a razão em menos de 10⁻⁶ p.p.
        fecha(
            exigir(linha["pct_despesa_total"], f"Q06 pct_despesa_total {linha['item']}"),
            100 * exigir(linha["valor_aprovado"], f"Q06 valor_aprovado {linha['item']}") / total,
            tolerancia(2, 1) + Decimal("1e-6"),
            f"Q06 pct_despesa_total de {linha['item']}",
        )


def test_q06_sem_membro_desconhecido_e_com_10_procedimentos():
    """Guarda da correção da Q06: o membro desconhecido (-1, NAO_INFORMADO) não entra como grupo nem como procedimento.

    Se entrasse como grupo, a tabela teria 16 linhas e o corte em MAX_LINHAS (15) tiraria o 10º procedimento.
    """
    grupos = [linha for linha in tabela("q06") if linha["nivel"] == "GRUPO"]
    procedimentos = [linha for linha in tabela("q06") if linha["nivel"] == "PROCEDIMENTO"]
    desconhecidos = [linha["item"] for linha in grupos if "NAO_INFORMADO" in (linha["item"], linha["grupo"])]
    assert not desconhecidos, f"Q06: grupo do membro desconhecido (-1) na tabela: {desconhecidos}"
    desconhecidos = [linha["item"] for linha in procedimentos if linha["item"].startswith("-1 ")]
    assert not desconhecidos, f"Q06: procedimento do membro desconhecido (-1) na tabela: {desconhecidos}"
    assert len(procedimentos) == 10, f"Q06: esperava 10 linhas PROCEDIMENTO, achei {len(procedimentos)}"


def test_q04_variacao_liquida_e_entradas_menos_saidas():
    def campo(linha, nome):
        return exigir(linha[nome], f"Q04 {nome} {linha['competencia']}")

    erradas = [
        linha["competencia"]
        for linha in tabela("q04")
        if campo(linha, "variacao_liquida") != campo(linha, "entradas") - campo(linha, "saidas")
    ]
    assert not erradas, f"Q04: variacao_liquida ≠ entradas − saidas nas competências {erradas}"


def test_q09_ativos_ficam_abaixo_da_despesa_da_q01_por_menos_de_0_1_pct():
    ativos = valor("q09", "despesa", recorte="Todos os ativos")
    despesa = valor("q01", "despesa_2025", cod_plano="OPERADORA")
    assert ativos <= despesa + tolerancia(CENTAVO, 2), f"Q09: ativos ({ativos}) passam da despesa 2025 ({despesa})"
    assert despesa - ativos < despesa / 1000, f"Q09: diferença {despesa - ativos} para a Q01 passa de 0,1%"
