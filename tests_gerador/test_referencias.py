"""B03: planos, tabela de preços (RN 63) e documentos."""

from collections import defaultdict

from gerador.util import apenas_digitos


def test_oito_planos_com_um_ambulatorial(resultado):
    planos = resultado.planos
    assert len(planos) == 8
    assert sum(p["segmentacao"] == "AMBULATORIAL" for p in planos) == 1
    tipos = sorted(p["tipo_contratacao"] for p in planos)
    assert tipos.count("INDIVIDUAL") == 3
    assert tipos.count("COLETIVO_EMPRESARIAL") == 3
    assert tipos.count("COLETIVO_ADESAO") == 2


def test_tabela_de_precos_tem_240_linhas(resultado):
    assert len(resultado.tabela_precos) == 8 * 10 * 3


def test_precos_respeitam_rn63_em_cada_plano_e_vigencia(resultado):
    """R07: 10ª faixa ≤ 6 × 1ª e variação 7ª→10ª ≤ variação 1ª→7ª; preços crescentes com a idade."""
    precos: dict[tuple[str, str], dict[int, int]] = defaultdict(dict)
    for linha in resultado.tabela_precos:
        precos[(linha["cod_plano"], linha["vigencia_inicio"])][linha["faixa_etaria"]] = linha["_valor_centavos"]
    assert len(precos) == 24
    for chave, faixas in precos.items():
        assert sorted(faixas) == list(range(1, 11)), chave
        p1, p7, p10 = faixas[1], faixas[7], faixas[10]
        assert p10 <= 6 * p1, chave
        assert (p10 - p7) / p7 <= (p7 - p1) / p1, chave
        assert all(faixas[f] <= faixas[f + 1] for f in range(1, 10)), chave


def test_cnpj_e_cpf_tem_14_e_11_digitos_depois_de_limpos(resultado):
    tabelas = resultado.tabelas
    for empresa in tabelas["empresas"]:
        assert len(apenas_digitos(empresa["cnpj"])) == 14
    for contrato in tabelas["contratos"]:
        if contrato["cnpj_contratante"]:
            assert len(apenas_digitos(contrato["cnpj_contratante"])) == 14
    for beneficiario in tabelas["beneficiarios"]:
        assert len(apenas_digitos(beneficiario["cpf"])) == 11
    for prestador in tabelas["prestadores"]:
        esperado = 11 if prestador["tipo_prestador"] == "MEDICO" else 14
        assert len(apenas_digitos(prestador["cnpj_cpf"])) == esperado
