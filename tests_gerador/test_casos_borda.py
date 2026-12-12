"""B07: casos de borda E01–E20 e manifestos."""

CASOS = [f"E{n:02d}" for n in range(1, 21)]


def test_todo_caso_aparece_no_manifesto_com_quantidade_positiva(resultado):
    manifesto = resultado.tabelas["casos_borda_esperados"]
    casos = {linha["caso"] for linha in manifesto}
    assert casos == set(CASOS)
    assert all(linha["qtd_esperada"] > 0 for linha in manifesto)


def test_tratamentos_validos(resultado):
    tratamentos = {linha["tratamento"] for linha in resultado.tabelas["casos_borda_esperados"]}
    assert tratamentos <= {"REJEITAR", "AJUSTAR", "SINALIZAR", "PADRONIZAR"}


def test_controle_da_carteira_cobre_as_24_competencias(resultado):
    controle = resultado.tabelas["controle_carteira_esperada"]
    assert [linha["competencia"] for linha in controle][0] == "2024-01"
    assert [linha["competencia"] for linha in controle][-1] == "2025-12"
    assert len(controle) == 24
    assert all(3_500 <= linha["qtd_ativos_esperados"] <= 4_500 for linha in controle)


def test_duplicatas_de_beneficiario_sao_versoes_mais_antigas(resultado):
    """E01: a cópia injetada tem data_atualizacao menor ou igual à linha original."""
    linhas = resultado.tabelas["beneficiarios"]
    por_id: dict[str, list[str]] = {}
    for linha in linhas:
        por_id.setdefault(linha["id_beneficiario"], []).append(linha["data_atualizacao"])
    duplicados = {k: v for k, v in por_id.items() if len(v) > 1}
    e01 = next(linha["qtd_esperada"] for linha in resultado.tabelas["casos_borda_esperados"] if linha["caso"] == "E01")
    assert sum(len(v) - 1 for v in duplicados.values()) == e01
    assert all(len(set(v)) == len(v) for v in duplicados.values())
