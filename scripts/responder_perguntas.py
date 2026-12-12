"""Executa as análises Q01–Q12 (SQL já compilado pelo dbt) no DuckDB e escreve docs/resultados.md.

Uso (a partir da raiz do projeto, depois de `dbt compile` ou `dbt build`):

    python scripts/responder_perguntas.py              # escreve docs/resultados.md
    python scripts/responder_perguntas.py --conferir   # roda duas vezes e confere com docs/resultados.md

Variáveis de ambiente:
    DW_PATH  caminho do arquivo .duckdb (padrão: warehouse/vida_plena.duckdb)
"""

from __future__ import annotations

import argparse
import logging
import os
import time
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
PASTA_ANALISES = RAIZ / "dbt_vida_plena" / "analyses"
PASTA_COMPILADA = RAIZ / "dbt_vida_plena" / "target" / "compiled" / "vida_plena" / "analyses"
SAIDA_PADRAO = RAIZ / "docs" / "resultados.md"
MAX_LINHAS = 15

log = logging.getLogger("responder_perguntas")


COLUNAS_SEM_MILHAR = {"ano"}
# Colunas em reais: sempre duas casas decimais.
PREFIXOS_MONETARIOS = ("receita", "despesa", "valor", "custo", "ticket")


def _numero(valor: object) -> bool:
    return isinstance(valor, (int, float, Decimal)) and not isinstance(valor, bool)


def casas_decimais(coluna: str, valores: list[object]) -> int:
    """Casas decimais fixas da coluna: 2 em valores monetários; nas demais, a maior escala que aparece (até 3)."""
    if coluna.startswith(PREFIXOS_MONETARIOS):
        return 2
    casas = 0
    for valor in valores:
        if isinstance(valor, Decimal):
            casas = max(casas, -valor.as_tuple().exponent)
        elif isinstance(valor, float):
            texto = repr(valor)
            casas = max(casas, len(texto.split(".")[1]) if "." in texto and "e" not in texto else 0)
    return min(casas, 3)


def formatar_valor(valor: object, coluna: str = "", casas: int | None = None) -> str:
    """Formata um valor para célula Markdown no padrão brasileiro (vírgula decimal, ponto de milhar)."""
    if valor is None:
        return "—"
    if isinstance(valor, bool):
        return "sim" if valor else "não"
    if isinstance(valor, int) and casas in (None, 0):
        return str(valor) if coluna in COLUNAS_SEM_MILHAR else f"{valor:,}".replace(",", ".")
    if _numero(valor):
        texto = f"{float(valor):,.{2 if casas is None else casas}f}"
        return texto.replace(",", "X").replace(".", ",").replace("X", ".")
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    return str(valor).replace("|", "\\|")


def tabela_markdown(colunas: list[str], linhas: list[tuple]) -> str:
    """Monta uma tabela Markdown simples; números alinhados à direita e com as mesmas casas na coluna inteira."""
    numericas = [all(_numero(linha[i]) or linha[i] is None for linha in linhas) and linhas for i in range(len(colunas))]
    casas = [
        casas_decimais(c, [linha[i] for linha in linhas])
        if numericas[i] and any(isinstance(linha[i], (float, Decimal)) for linha in linhas)
        else None
        for i, c in enumerate(colunas)
    ]
    cabecalho = "| " + " | ".join(colunas) + " |"
    separador = "|" + "|".join("---:" if numericas[i] else "---" for i in range(len(colunas))) + "|"
    corpo = [
        "| " + " | ".join(formatar_valor(v, c, k) for v, c, k in zip(linha, colunas, casas, strict=True)) + " |"
        for linha in linhas
    ]
    return "\n".join([cabecalho, separador, *corpo])


def titulo_da_analise(caminho: Path) -> str:
    """A primeira linha de comentário de cada análise é a pergunta (ex.: '-- Q01. Qual ...')."""
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if linha.startswith("-- Q"):
            return linha.removeprefix("-- ").strip()
    return caminho.stem


def montar_markdown(caminho_banco: Path) -> str:
    """Executa as 12 análises compiladas e devolve o conteúdo de docs/resultados.md."""
    compiladas = sorted(PASTA_COMPILADA.glob("q*.sql"))
    if len(compiladas) != 12:
        raise SystemExit(
            f"Esperava 12 análises compiladas em {PASTA_COMPILADA}, achei {len(compiladas)}. Rode `dbt compile` antes."
        )
    partes = [
        "# Resultados das 12 perguntas de negócio",
        "",
        (
            "> Arquivo **gerado** por `scripts/responder_perguntas.py` a partir das consultas em "
            "`dbt_vida_plena/analyses/` (SQL compilado pelo dbt) executadas no DuckDB. Não edite à mão."
        ),
        (
            "> Dados 100% fictícios (seed 42, data de corte 31/01/2026). A leitura de negócio de cada resposta está no "
            "[README](../README.md#as-12-perguntas-respondidas)."
        ),
        "",
    ]
    con = duckdb.connect(str(caminho_banco), read_only=True)
    try:
        for compilada in compiladas:
            fonte = PASTA_ANALISES / compilada.name
            inicio = time.perf_counter()
            resultado = con.sql(compilada.read_text(encoding="utf-8"))
            colunas = list(resultado.columns)
            linhas = resultado.fetchall()
            log.info("%s: %d linhas em %.2fs", compilada.stem, len(linhas), time.perf_counter() - inicio)
            partes += [
                f'<a id="{compilada.stem.split("_")[0]}"></a>',
                "",
                f"## {titulo_da_analise(fonte)}",
                "",
                tabela_markdown(colunas, linhas[:MAX_LINHAS]),
            ]
            if len(linhas) > MAX_LINHAS:
                partes.append(f"\n_(mostrando {MAX_LINHAS} de {len(linhas)} linhas)_")
            partes += [
                "",
                "<details>",
                f"<summary>Consulta SQL (<code>dbt_vida_plena/analyses/{compilada.name}</code>)</summary>",
                "",
                "```sql",
                fonte.read_text(encoding="utf-8").rstrip(),
                "```",
                "",
                "</details>",
                "",
            ]
    finally:
        con.close()
    return "\n".join(partes)


def executar(caminho_banco: Path, saida: Path) -> None:
    conteudo = montar_markdown(caminho_banco)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(conteudo, encoding="utf-8")
    log.info("Escrito %s", saida.relative_to(RAIZ) if saida.is_relative_to(RAIZ) else saida)


def conferir(caminho_banco: Path, saida: Path) -> None:
    """Roda as análises duas vezes e confere que as duas saídas são idênticas entre si e ao arquivo versionado."""
    primeira, segunda = montar_markdown(caminho_banco), montar_markdown(caminho_banco)
    if primeira != segunda:
        raise SystemExit("Resultados não determinísticos: duas execuções seguidas deram saídas diferentes.")
    if not saida.exists() or saida.read_text(encoding="utf-8") != primeira:
        raise SystemExit(f"{saida} não corresponde ao DW atual: rode `make analises`.")
    print(f"Resultados determinísticos: duas execuções idênticas e iguais a {saida.name}.")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--banco", type=Path, default=Path(os.environ.get("DW_PATH", RAIZ / "warehouse" / "vida_plena.duckdb"))
    )
    parser.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    parser.add_argument("--conferir", action="store_true", help="não escreve; confere determinismo e o arquivo atual")
    args = parser.parse_args()
    if not args.banco.exists():
        raise SystemExit(f"Banco {args.banco} não encontrado: rode `make all` antes.")
    if args.conferir:
        logging.getLogger().setLevel(logging.WARNING)
        conferir(args.banco, args.saida)
    else:
        executar(args.banco, args.saida)


if __name__ == "__main__":
    main()
