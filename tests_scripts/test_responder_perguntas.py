"""responder_perguntas.py: formatação no padrão brasileiro, montagem de docs/resultados.md e o modo --conferir."""

from datetime import UTC, date, datetime
from decimal import Decimal

import duckdb
import pytest
import responder_perguntas as rp


@pytest.mark.parametrize(
    ("valor", "coluna", "casas", "esperado"),
    [
        (None, "", None, "—"),
        (True, "", None, "sim"),
        (False, "", None, "não"),
        (1234567, "qtd_vidas", None, "1.234.567"),
        (2025, "ano", None, "2025"),
        (1234567.891, "", 2, "1.234.567,89"),
        (Decimal("1234567.891"), "", 2, "1.234.567,89"),
        (0.125, "", 3, "0,125"),
        (5, "", 2, "5,00"),
        (-1234.5, "", 2, "-1.234,50"),
        (-1234567, "", None, "-1.234.567"),
        (date(2026, 1, 31), "", None, "2026-01-31"),
        (datetime(2026, 1, 31, 8, 30, tzinfo=UTC), "", None, "2026-01-31T08:30:00+00:00"),
        ("Clínica A|B", "", None, "Clínica A\\|B"),
    ],
)
def test_formatar_valor_no_padrao_brasileiro(valor, coluna, casas, esperado):
    assert rp.formatar_valor(valor, coluna, casas) == esperado


def test_decimal_sem_casas_informadas_usa_duas():
    assert rp.formatar_valor(Decimal("10.5")) == "10,50"


@pytest.mark.parametrize(
    "coluna", ["receita_total", "despesa_assistencial", "valor_pago", "custo_per_capita", "ticket"]
)
def test_colunas_monetarias_tem_sempre_duas_casas(coluna):
    assert rp.casas_decimais(coluna, [Decimal("1.23456"), 1.0]) == 2


@pytest.mark.parametrize(
    ("valores", "esperado"),
    [
        ([Decimal("1.5"), Decimal("2.25")], 2),
        ([0.5, 0.125], 3),
        ([1.0], 1),
        ([Decimal("0.123456")], 3),
        ([10, 20], 0),
        ([1e-05], 0),
        ([None, Decimal("3.1")], 1),
    ],
)
def test_casas_decimais_usa_a_maior_escala_com_teto_de_3(valores, esperado):
    assert rp.casas_decimais("taxa_glosa", valores) == esperado


def test_tabela_alinha_a_direita_so_colunas_numericas_com_as_mesmas_casas():
    tabela = rp.tabela_markdown(
        ["plano", "qtd_vidas", "taxa"],
        [("VPE01", 10, 0.5), ("VPI02", 2000, 0.125), ("VPA03", None, None)],
    )
    assert tabela.splitlines() == [
        "| plano | qtd_vidas | taxa |",
        "|---|---:|---:|",
        "| VPE01 | 10 | 0,500 |",
        "| VPI02 | 2.000 | 0,125 |",
        "| VPA03 | — | — |",
    ]


def test_coluna_com_texto_misturado_nao_e_numerica():
    tabela = rp.tabela_markdown(["codigo"], [(1,), ("A1",)])
    assert tabela.splitlines()[1] == "|---|"


def test_tabela_vazia_tem_so_cabecalho_e_separador():
    assert rp.tabela_markdown(["ano", "valor"], []) == "| ano | valor |\n|---|---|"


def test_titulo_vem_do_comentario_da_pergunta(tmp_path):
    analise = tmp_path / "q01_sinistralidade_mensal.sql"
    analise.write_text("-- comentário de abertura\n-- Q01. Qual a sinistralidade mensal?\nselect 1\n", encoding="utf-8")
    assert rp.titulo_da_analise(analise) == "Q01. Qual a sinistralidade mensal?"


def test_sem_comentario_o_titulo_e_o_nome_do_arquivo(tmp_path):
    analise = tmp_path / "q07_utilizacao_carteira.sql"
    analise.write_text("select 1\n", encoding="utf-8")
    assert rp.titulo_da_analise(analise) == "q07_utilizacao_carteira"


@pytest.fixture
def analises(tmp_path, monkeypatch):
    """12 análises triviais (compiladas e fontes) e um DuckDB vazio, tudo em tmp_path; a Q03 devolve 20 linhas."""
    compiladas, fontes = tmp_path / "compiladas", tmp_path / "analyses"
    compiladas.mkdir()
    fontes.mkdir()
    for n in range(1, 13):
        sql = "select n from range(20) t(n) order by n" if n == 3 else f"select {n} as pergunta, 'ok' as status"
        nome = f"q{n:02d}_analise_{n}.sql"
        (compiladas / nome).write_text(sql, encoding="utf-8")
        (fontes / nome).write_text(f"-- Q{n:02d}. Pergunta {n}?\n{sql}\n", encoding="utf-8")
    monkeypatch.setattr(rp, "PASTA_COMPILADA", compiladas)
    monkeypatch.setattr(rp, "PASTA_ANALISES", fontes)
    banco = tmp_path / "dw.duckdb"
    duckdb.connect(str(banco)).close()
    return banco


def test_montar_markdown_gera_ancoras_titulos_e_consultas(analises):
    conteudo = rp.montar_markdown(analises)
    assert conteudo.startswith("# Resultados das 12 perguntas de negócio\n")
    for n in range(1, 13):
        assert f'<a id="q{n:02d}"></a>' in conteudo
        assert f"## Q{n:02d}. Pergunta {n}?" in conteudo
        assert f"<code>dbt_vida_plena/analyses/q{n:02d}_analise_{n}.sql</code>" in conteudo
    assert "| 1 | ok |" in conteudo


def test_montar_markdown_corta_em_max_linhas_e_avisa(analises):
    conteudo = rp.montar_markdown(analises)
    assert f"_(mostrando {rp.MAX_LINHAS} de 20 linhas)_" in conteudo
    assert conteudo.count("_(mostrando") == 1
    assert f"| {rp.MAX_LINHAS - 1} |" in conteudo
    assert f"| {rp.MAX_LINHAS} |" not in conteudo


def test_montar_markdown_exige_12_analises_compiladas(analises):
    next(rp.PASTA_COMPILADA.glob("q12_*.sql")).unlink()
    with pytest.raises(SystemExit, match="Esperava 12 análises compiladas.*achei 11"):
        rp.montar_markdown(analises)


def test_executar_escreve_o_arquivo(analises, tmp_path):
    saida = tmp_path / "docs" / "resultados.md"
    rp.executar(analises, saida)
    assert saida.read_text(encoding="utf-8") == rp.montar_markdown(analises)


def test_conferir_passa_com_o_arquivo_atualizado(analises, tmp_path, capsys):
    saida = tmp_path / "resultados.md"
    saida.write_text(rp.montar_markdown(analises), encoding="utf-8")
    rp.conferir(analises, saida)
    assert "Resultados determinísticos" in capsys.readouterr().out


def test_conferir_falha_com_o_arquivo_desatualizado(analises, tmp_path):
    saida = tmp_path / "resultados.md"
    saida.write_text(rp.montar_markdown(analises).replace("Pergunta 5?", "Pergunta cinco?"), encoding="utf-8")
    with pytest.raises(SystemExit, match="não corresponde ao DW atual"):
        rp.conferir(analises, saida)


def test_conferir_falha_sem_o_arquivo(analises, tmp_path):
    with pytest.raises(SystemExit, match="não corresponde ao DW atual"):
        rp.conferir(analises, tmp_path / "nao_existe.md")


def test_conferir_falha_se_duas_execucoes_diferem(monkeypatch, tmp_path):
    saidas = iter(["primeira", "segunda"])
    monkeypatch.setattr(rp, "montar_markdown", lambda _banco: next(saidas))
    with pytest.raises(SystemExit, match="não determinísticos"):
        rp.conferir(tmp_path / "dw.duckdb", tmp_path / "resultados.md")


def test_main_falha_sem_o_banco(monkeypatch, tmp_path):
    monkeypatch.setattr("sys.argv", ["responder_perguntas.py", "--banco", str(tmp_path / "nao_existe.duckdb")])
    with pytest.raises(SystemExit, match="não encontrado"):
        rp.main()
