"""Fixtures compartilhadas: a geração completa roda uma única vez por sessão de testes (seed 42)."""

import pytest

from gerador.config import Configuracao
from gerador.gerar_dados import ResultadoGeracao, gerar


@pytest.fixture(scope="session")
def resultado() -> ResultadoGeracao:
    return gerar(Configuracao(seed=42))
