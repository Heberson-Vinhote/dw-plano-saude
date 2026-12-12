"""B06: mensalidades (R08) antes da injeção de casos de borda."""

from collections import Counter

from gerador.cadastro import ativo_no_mes, plano_na_data
from gerador.util import competencias_do_periodo, faixa_rn63, ultimo_dia


def test_uma_mensalidade_por_beneficiario_ativo_por_competencia(resultado):
    naturais = Counter(
        (m["id_beneficiario"], m["competencia"])
        for m in resultado.mensalidades_naturais
        if m["_beneficiario"]["_valido"]
    )
    assert max(naturais.values()) == 1
    esperadas = {
        (b["id_beneficiario"], c.strftime("%Y-%m"))
        for b in resultado.beneficiarios
        if b["_valido"]
        for c in competencias_do_periodo()
        if ativo_no_mes(b, c)
    }
    assert set(naturais) == esperadas


def test_valor_emitido_bate_com_a_tabela_de_precos(resultado):
    """R08: preço do plano vigente para a faixa (idade no último dia da competência)."""
    tabela = {}
    for linha in resultado.tabela_precos:
        tabela.setdefault((linha["cod_plano"], linha["faixa_etaria"]), []).append(linha)
    for m in resultado.mensalidades_naturais:
        b = m["_beneficiario"]
        competencia = m["_competencia"]
        plano = plano_na_data(b, competencia)
        faixa = faixa_rn63(b["_nascimento"], ultimo_dia(competencia))
        vigente = [
            linha
            for linha in tabela[(plano, faixa)]
            if linha["vigencia_inicio"] <= competencia.isoformat() <= linha["vigencia_fim"]
        ]
        assert len(vigente) == 1, (m["id_mensalidade"], plano, faixa)
        assert m["valor_emitido"] == vigente[0]["_valor_centavos"], m["id_mensalidade"]


def test_vencimento_no_dia_10(resultado):
    assert all(m["data_vencimento"].endswith("-10") for m in resultado.mensalidades_naturais)
