"""B04: contratos, beneficiários e movimentações (R01, R03, R05)."""

from gerador.cadastro import plano_na_data
from gerador.util import ultimo_dia


def _validos(resultado):
    return [b for b in resultado.beneficiarios if b["_valido"]]


def test_volume_de_beneficiarios(resultado):
    assert 4_500 <= len(_validos(resultado)) <= 5_500


def test_adesao_no_dia_1_e_cancelamento_no_ultimo_dia(resultado):
    """R01: movimentação cadastral mensal."""
    for b in _validos(resultado):
        assert b["_adesao"].day == 1, b["id_beneficiario"]
        if b["_fim"] is not None:
            assert b["_fim"] == ultimo_dia(b["_fim"]), b["id_beneficiario"]
            assert b["_fim"] >= b["_adesao"], b["id_beneficiario"]
        for inicio, _plano in b["_planos"]:
            assert inicio.day == 1, b["id_beneficiario"]


def test_dependente_valido_tem_contrato_e_plano_do_titular(resultado):
    """R03 + R05: dependente segue o titular no contrato, no plano e no fim da cobertura."""
    por_id = {b["id_beneficiario"]: b for b in resultado.beneficiarios}
    dependentes = [b for b in _validos(resultado) if b["tipo_vinculo"] == "DEPENDENTE"]
    assert dependentes
    for dep in dependentes:
        titular = por_id[dep["id_titular"]]
        assert dep["id_contrato"] == titular["id_contrato"]
        for inicio, plano in dep["_planos"]:
            assert plano == plano_na_data(titular, inicio), dep["id_beneficiario"]
        if titular["_fim"] is not None:
            assert dep["_fim"] is not None and dep["_fim"] <= titular["_fim"], dep["id_beneficiario"]


def test_plano_compativel_com_o_contrato(resultado):
    """R05: tipo de contratação do plano = tipo do contrato."""
    tipo_plano = {p["cod_plano"]: p["tipo_contratacao"] for p in resultado.planos}
    tipo_contrato = {c["id_contrato"]: c["tipo_contratacao"] for c in resultado.tabelas["contratos"]}
    for b in _validos(resultado):
        for _inicio, plano in b["_planos"]:
            assert tipo_plano[plano] == tipo_contrato[b["id_contrato"]], b["id_beneficiario"]


def test_cerca_de_8_por_cento_mudam_de_plano(resultado):
    validos = _validos(resultado)
    taxa = sum(len(b["_planos"]) > 1 for b in validos) / len(validos)
    assert 0.05 <= taxa <= 0.11, taxa


def test_movimentacoes_correspondem_ao_historico(resultado):
    qtd_versoes = sum(len(b["_planos"]) for b in resultado.beneficiarios)
    assert len(resultado.tabelas["movimentacoes_plano"]) == qtd_versoes
