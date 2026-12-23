"""verificar_reprodutibilidade.py: comparação de sha256 dos CSVs, sem rodar o gerador de verdade."""

import hashlib
import logging

import pytest
import verificar_reprodutibilidade as vr


def test_hashes_so_dos_csvs_em_ordem_de_nome(tmp_path):
    (tmp_path / "planos.csv").write_text("cod_plano\nVPE01\n", encoding="utf-8")
    (tmp_path / "beneficiarios.csv").write_text("id\n1\n", encoding="utf-8")
    (tmp_path / "leia-me.txt").write_text("não é CSV", encoding="utf-8")
    resultado = vr.hashes(tmp_path)
    assert list(resultado) == ["beneficiarios.csv", "planos.csv"]
    assert resultado["beneficiarios.csv"] == hashlib.sha256(b"id\n1\n").hexdigest()
    assert resultado["planos.csv"] == hashlib.sha256(b"cod_plano\nVPE01\n").hexdigest()


def test_hashes_de_pasta_sem_csv_e_vazio(tmp_path):
    assert vr.hashes(tmp_path) == {}


def _gerador_falso(conteudos_por_hash_seed, chamadas):
    """Substitui gerar_em: grava os CSVs indicados para cada PYTHONHASHSEED e anota a chamada."""

    def gerar_em(pasta, seed, hash_seed):
        chamadas.append((pasta, seed, hash_seed))
        pasta.mkdir(parents=True)
        for nome, conteudo in conteudos_por_hash_seed[hash_seed].items():
            (pasta / nome).write_text(conteudo, encoding="utf-8")

    return gerar_em


@pytest.fixture
def rodar(monkeypatch, caplog):
    """Roda main() com o gerador falso e devolve as chamadas feitas a gerar_em."""

    def _rodar(conteudos_por_hash_seed):
        chamadas = []
        monkeypatch.setattr(vr, "gerar_em", _gerador_falso(conteudos_por_hash_seed, chamadas))
        monkeypatch.setattr("sys.argv", ["verificar_reprodutibilidade.py", "--seed", "7"])
        with caplog.at_level(logging.INFO):
            vr.main()
        return chamadas

    return _rodar


IGUAIS = {"beneficiarios.csv": "id\n1\n", "guias.csv": "id\n10\n"}


def test_geracoes_iguais_passam(rodar, caplog):
    chamadas = rodar({"1": IGUAIS, "2": dict(IGUAIS)})
    assert [(seed, hash_seed) for _pasta, seed, hash_seed in chamadas] == [(7, "1"), (7, "2")]
    assert "Reprodutível: 2 CSVs" in caplog.text
    assert not any(pasta.exists() for pasta, _seed, _hash_seed in chamadas), "a pasta temporária devia ser apagada"


def test_um_csv_diferente_falha_e_diz_qual(rodar, caplog):
    with pytest.raises(SystemExit) as saida:
        rodar({"1": IGUAIS, "2": {**IGUAIS, "guias.csv": "id\n11\n"}})
    assert saida.value.code == 1
    assert "As duas gerações diferem em: guias.csv" in caplog.text


def test_csv_que_so_aparece_em_uma_geracao_falha(rodar, caplog):
    with pytest.raises(SystemExit) as saida:
        rodar({"1": IGUAIS, "2": {"beneficiarios.csv": IGUAIS["beneficiarios.csv"]}})
    assert saida.value.code == 1
    assert "diferem em: guias.csv" in caplog.text


def test_nenhum_csv_gerado_falha(rodar, caplog):
    with pytest.raises(SystemExit) as saida:
        rodar({"1": {}, "2": {}})
    assert saida.value.code == 1
    assert "(nenhum CSV gerado)" in caplog.text
