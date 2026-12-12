"""Gera os dados duas vezes com a mesma seed, em processos separados, e compara o sha256 de cada CSV.

Os dois processos usam PYTHONHASHSEED diferentes de propósito: se o gerador dependesse da ordem de
iteração de conjuntos (hash aleatório do Python), os arquivos sairiam diferentes. A pasta temporária
é apagada ao final.

Uso:
    python scripts/verificar_reprodutibilidade.py --seed 42
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

log = logging.getLogger("verificar_reprodutibilidade")


def gerar_em(pasta: Path, seed: int, hash_seed: str) -> None:
    ambiente = {**os.environ, "PYTHONHASHSEED": hash_seed}
    subprocess.run(
        [sys.executable, "-m", "gerador.gerar_dados", "--seed", str(seed), "--saida", str(pasta)],
        cwd=RAIZ,
        env=ambiente,
        check=True,
        capture_output=True,
    )


def hashes(pasta: Path) -> dict[str, str]:
    return {arquivo.name: hashlib.sha256(arquivo.read_bytes()).hexdigest() for arquivo in sorted(pasta.glob("*.csv"))}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="vida_plena_repro_") as tmp:
        pasta_a, pasta_b = Path(tmp) / "a", Path(tmp) / "b"
        gerar_em(pasta_a, args.seed, hash_seed="1")
        gerar_em(pasta_b, args.seed, hash_seed="2")
        hashes_a, hashes_b = hashes(pasta_a), hashes(pasta_b)

    diferentes = sorted(nome for nome in hashes_a.keys() | hashes_b.keys() if hashes_a.get(nome) != hashes_b.get(nome))
    for nome, valor in hashes_a.items():
        log.info("%s  %s", valor, nome)
    if diferentes or not hashes_a:
        log.error("As duas gerações diferem em: %s", ", ".join(diferentes) or "(nenhum CSV gerado)")
        sys.exit(1)
    log.info("Reprodutível: %d CSVs com sha256 idêntico nas duas gerações (seed %d).", len(hashes_a), args.seed)


if __name__ == "__main__":
    main()
