"""checar_documentacao.py: o portão de documentação do `make docs` (B27) acusa o que falta e só isso."""

import json
import logging

import checar_documentacao as cd
import pytest


def _no(nome, tipo="model", schema="marts", descricao="Descrição.", colunas=None, pacote="vida_plena"):
    return {
        "unique_id": f"{tipo}.{pacote}.{nome}",
        "resource_type": tipo,
        "package_name": pacote,
        "name": nome,
        "schema": schema,
        "description": descricao,
        "columns": {coluna: {"name": coluna, "description": texto} for coluna, texto in (colunas or {}).items()},
    }


def _fonte(tabela, descricao="Tabela bruta."):
    return {"source_name": "raw", "name": tabela, "description": descricao}


def _manifesto(*nos, fontes=None):
    return {
        "nodes": {no["unique_id"]: no for no in nos},
        "sources": {f"source.vida_plena.raw.{f['name']}": f for f in fontes or [_fonte("beneficiarios")]},
    }


def _gravar(pasta, manifesto=None, catalogo=None):
    if manifesto is not None:
        (pasta / "manifest.json").write_text(json.dumps(manifesto), encoding="utf-8")
    if catalogo is not None:
        (pasta / "catalog.json").write_text(json.dumps(catalogo), encoding="utf-8")


@pytest.fixture
def target(tmp_path, monkeypatch):
    monkeypatch.setattr(cd, "TARGET", tmp_path)
    return tmp_path


DIM = _no("dim_plano", colunas={"sk_plano": "Chave substituta.", "cod_plano": "Código do plano."})


def test_tudo_descrito_nao_acusa_nada(target):
    _gravar(
        target,
        _manifesto(DIM, _no("seed_ufs", tipo="seed", schema="seeds"), _no("stg_planos", schema="staging")),
        {"nodes": {DIM["unique_id"]: {"columns": {"SK_PLANO": {}, "COD_PLANO": {}}}}},
    )
    assert cd.checar() == []


@pytest.mark.parametrize(
    ("no", "problema"),
    [
        (_no("fct_sinistro", descricao=""), "model sem descrição: fct_sinistro"),
        (_no("seed_faixas_rn63", tipo="seed", schema="seeds", descricao="  "), "seed sem descrição: seed_faixas_rn63"),
        (_no("stg_guias", schema="staging", descricao=""), "model sem descrição: stg_guias"),
    ],
)
def test_modelo_ou_seed_sem_descricao(target, no, problema):
    _gravar(target, _manifesto(DIM, no))
    assert cd.checar() == [problema]


def test_source_sem_descricao(target):
    _gravar(target, _manifesto(DIM, fontes=[_fonte("beneficiarios"), _fonte("guias", descricao="")]))
    assert cd.checar() == ["source sem descrição: raw.guias"]


@pytest.mark.parametrize("schema", ["marts", "audit"])
def test_coluna_de_marts_ou_audit_sem_descricao(target, schema):
    no = _no("fct_mensalidade", schema=schema, colunas={"valor_emitido": "Valor emitido.", "valor_pago": ""})
    _gravar(target, _manifesto(no))
    assert cd.checar() == ["coluna sem descrição: fct_mensalidade.valor_pago"]


def test_coluna_de_staging_sem_descricao_nao_e_acusada(target):
    no = _no("stg_beneficiarios", schema="staging", colunas={"cpf": ""})
    _gravar(target, _manifesto(no), {"nodes": {no["unique_id"]: {"columns": {"CPF": {}, "NOME": {}}}}})
    assert cd.checar() == []


def test_coluna_do_banco_fora_do_yaml_e_acusada(target):
    _gravar(
        target,
        _manifesto(DIM),
        {"nodes": {DIM["unique_id"]: {"columns": {"SK_PLANO": {}, "cod_plano": {}, "segmentacao": {}}}}},
    )
    assert cd.checar() == ["coluna do banco não documentada: dim_plano.segmentacao"]


def test_no_de_outro_pacote_e_teste_sao_ignorados(target):
    _gravar(
        target,
        _manifesto(
            DIM,
            _no("modelo_de_pacote", descricao="", colunas={"x": ""}, pacote="outro_pacote"),
            _no("not_null_dim_plano_sk_plano", tipo="test", descricao=""),
        ),
    )
    assert cd.checar() == []


def test_sem_manifesto_pede_dbt_parse(target):
    problemas = cd.checar()
    assert len(problemas) == 1
    assert "manifest.json não existe" in problemas[0]
    assert "dbt parse" in problemas[0]


def test_main_sai_com_codigo_1_e_lista_os_problemas(target, caplog):
    _gravar(target, _manifesto(_no("fct_sinistro", descricao="")))
    with caplog.at_level(logging.INFO), pytest.raises(SystemExit) as saida:
        cd.main()
    assert saida.value.code == 1
    assert "model sem descrição: fct_sinistro" in caplog.text


def test_main_termina_sem_erro_com_tudo_descrito(target, caplog):
    _gravar(target, _manifesto(DIM))
    with caplog.at_level(logging.INFO):
        cd.main()
    assert "Documentação completa." in caplog.text
