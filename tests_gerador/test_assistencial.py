"""B05: guias e itens (volumes, R10, R11, calibração)."""


def test_volumes_dentro_das_faixas_do_plano(resultado):
    assert 60_000 <= resultado.qtd_guias_naturais <= 80_000
    assert 150_000 <= len(resultado.itens_naturais) <= 200_000


def test_sinistralidade_natural_entre_70_e_90_por_cento(resultado):
    assert 0.70 <= resultado.estatisticas["sinistralidade"] <= 0.90


def test_metas_de_calibracao(resultado):
    est = resultado.estatisticas
    assert 0.03 <= est["taxa_glosa"] <= 0.08
    assert 0.35 <= est["participacao_internacao"] <= 0.50
    assert 0.03 <= est["inadimplencia"] <= 0.07


def test_itens_naturais_respeitam_r10(resultado):
    for item in resultado.itens_naturais:
        assert item["quantidade"] >= 1
        assert item["valor_apresentado"] > 0
        assert 0 <= item["valor_glosado"] <= item["valor_apresentado"]


def test_itens_naturais_respeitam_r11(resultado):
    for item in resultado.itens_naturais:
        aprovado = item["valor_apresentado"] - item["valor_glosado"]
        if item["status_item"] == "PAGO":
            assert item["valor_pago"] == aprovado
            assert item["data_pagamento"] is not None
        else:
            assert item["status_item"] == "A_PAGAR"
            assert item["valor_pago"] == 0
            assert item["data_pagamento"] is None
