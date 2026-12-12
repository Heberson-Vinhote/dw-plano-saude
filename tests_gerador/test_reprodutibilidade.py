"""B07: a mesma seed gera exatamente os mesmos CSVs (sha256 idêntico)."""

import hashlib

from gerador.config import Configuracao
from gerador.gerar_dados import COLUNAS, gerar, gravar


def _hashes(pasta):
    return {nome: hashlib.sha256((pasta / f"{nome}.csv").read_bytes()).hexdigest() for nome in COLUNAS}


def test_mesma_seed_gera_csvs_identicos(resultado, tmp_path):
    gravar(resultado, tmp_path / "a")
    gravar(gerar(Configuracao(seed=42)), tmp_path / "b")
    assert _hashes(tmp_path / "a") == _hashes(tmp_path / "b")
