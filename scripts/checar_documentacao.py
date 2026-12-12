"""Confere a documentação do dbt (B27) lendo target/manifest.json.

Falha (código 1) se:
- algum modelo, seed ou source não tiver descrição;
- alguma coluna de modelo dos schemas `marts` ou `audit` não tiver descrição;
- alguma coluna existente no banco (catalog.json, se houver) dos marts/audit não estiver documentada no YAML.
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TARGET = RAIZ / "dbt_vida_plena" / "target"
SCHEMAS_COM_COLUNAS = {"marts", "audit"}

log = logging.getLogger("checar_documentacao")


def carregar(nome: str) -> dict | None:
    caminho = TARGET / nome
    if not caminho.exists():
        return None
    return json.loads(caminho.read_text(encoding="utf-8"))


def checar() -> list[str]:
    manifesto = carregar("manifest.json")
    if manifesto is None:
        return [f"{TARGET / 'manifest.json'} não existe: rode `dbt parse` ou `dbt build` antes."]
    catalogo = carregar("catalog.json")
    problemas: list[str] = []
    qtd_modelos = qtd_colunas = 0

    for no in manifesto["nodes"].values():
        if no["resource_type"] not in {"model", "seed"} or no["package_name"] != "vida_plena":
            continue
        if not no.get("description", "").strip():
            problemas.append(f"{no['resource_type']} sem descrição: {no['name']}")
        if no["resource_type"] != "model":
            continue
        qtd_modelos += 1
        if no["schema"] not in SCHEMAS_COM_COLUNAS:
            continue
        documentadas = {nome.lower() for nome, col in no["columns"].items() if col.get("description", "").strip()}
        for nome, coluna in no["columns"].items():
            qtd_colunas += 1
            if not coluna.get("description", "").strip():
                problemas.append(f"coluna sem descrição: {no['name']}.{nome}")
        if catalogo and no["unique_id"] in catalogo.get("nodes", {}):
            for nome in catalogo["nodes"][no["unique_id"]]["columns"]:
                if nome.lower() not in documentadas:
                    problemas.append(f"coluna do banco não documentada: {no['name']}.{nome}")

    for fonte in manifesto["sources"].values():
        if not fonte.get("description", "").strip():
            problemas.append(f"source sem descrição: {fonte['source_name']}.{fonte['name']}")

    log.info("Modelos verificados: %d; colunas de marts/audit verificadas: %d", qtd_modelos, qtd_colunas)
    return problemas


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    problemas = checar()
    for problema in problemas:
        log.error(problema)
    if problemas:
        sys.exit(1)
    log.info("Documentação completa.")


if __name__ == "__main__":
    main()
