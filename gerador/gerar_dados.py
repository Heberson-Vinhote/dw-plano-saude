"""CLI do gerador: ``python -m gerador.gerar_dados --seed 42 --saida data/raw``.

Gera os 11 arquivos de origem "sujos" e os 2 manifestos de controle, de forma
reprodutível (mesma seed → mesmos bytes) e sem acesso à internet.
"""

from __future__ import annotations

import argparse
import logging
import random
import time
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
from faker import Faker

from gerador import assistencial, cadastro, casos_borda, financeiro, referencias
from gerador.config import SEED_PADRAO, Configuracao
from gerador.util import (
    centavos_para_texto,
    competencias_do_periodo,
    indice_mes,
)

LOGGER = logging.getLogger("gerador")

COLUNAS: dict[str, list[str]] = {
    "planos": [
        "cod_plano",
        "nome_plano",
        "registro_ans",
        "segmentacao",
        "acomodacao",
        "abrangencia",
        "tipo_contratacao",
        "data_inicio_comercializacao",
    ],
    "tabela_precos": ["cod_plano", "faixa_etaria", "vigencia_inicio", "vigencia_fim", "valor_mensalidade"],
    "empresas": ["cnpj", "razao_social", "nome_fantasia", "porte", "setor", "uf", "municipio"],
    "contratos": ["id_contrato", "tipo_contratacao", "cnpj_contratante", "data_inicio", "data_fim", "status"],
    "beneficiarios": [
        "id_beneficiario",
        "cpf",
        "nome",
        "sexo",
        "data_nascimento",
        "uf",
        "municipio",
        "tipo_vinculo",
        "id_titular",
        "grau_parentesco",
        "id_contrato",
        "data_adesao",
        "data_cancelamento",
        "motivo_cancelamento",
        "data_atualizacao",
    ],
    "movimentacoes_plano": [
        "id_movimentacao",
        "id_beneficiario",
        "cod_plano",
        "data_inicio_vigencia",
        "tipo_movimento",
    ],
    "prestadores": [
        "id_prestador",
        "cnpj_cpf",
        "nome",
        "tipo_prestador",
        "especialidade",
        "uf",
        "municipio",
        "data_credenciamento",
        "data_descredenciamento",
    ],
    "procedimentos": ["cod_tuss", "descricao", "grupo", "subgrupo", "valor_referencia"],
    "guias": [
        "numero_guia",
        "id_beneficiario",
        "id_prestador",
        "tipo_guia",
        "carater_atendimento",
        "data_atendimento",
        "data_alta",
        "data_apresentacao",
    ],
    "guia_itens": [
        "numero_guia",
        "seq_item",
        "cod_tuss",
        "quantidade",
        "valor_apresentado",
        "valor_glosado",
        "motivo_glosa",
        "status_item",
        "data_pagamento",
        "valor_pago",
    ],
    "mensalidades": [
        "id_mensalidade",
        "id_fatura",
        "id_contrato",
        "id_beneficiario",
        "competencia",
        "data_emissao",
        "data_vencimento",
        "valor_emitido",
        "data_pagamento",
        "valor_pago",
    ],
    "casos_borda_esperados": ["caso", "fonte", "motivo", "tratamento", "qtd_esperada"],
    "controle_carteira_esperada": [
        "competencia",
        "qtd_ativos_esperados",
        "qtd_entradas_esperadas",
        "qtd_saidas_esperadas",
    ],
}


@dataclass
class ResultadoGeracao:
    """Tabelas prontas para gravar e a "verdade" do gerador (usada pelos testes)."""

    tabelas: dict[str, list[dict]]
    estatisticas: dict[str, float]
    planos: list[dict] = field(default_factory=list)
    tabela_precos: list[dict] = field(default_factory=list)
    beneficiarios: list[dict] = field(default_factory=list)
    itens_naturais: list[dict] = field(default_factory=list)
    mensalidades_naturais: list[dict] = field(default_factory=list)
    qtd_guias_naturais: int = 0


def _controle_carteira(beneficiarios: list[dict]) -> list[dict]:
    """Ativos, entradas e saídas esperados por competência, a partir da verdade do gerador."""
    validos = [b for b in beneficiarios if b["_valido"]]
    linhas = []
    for competencia in competencias_do_periodo():
        ativos = [b for b in validos if cadastro.ativo_no_mes(b, competencia)]
        linhas.append(
            {
                "competencia": competencia.strftime("%Y-%m"),
                "qtd_ativos_esperados": len(ativos),
                "qtd_entradas_esperadas": sum(1 for b in ativos if indice_mes(b["_adesao"]) == indice_mes(competencia)),
                "qtd_saidas_esperadas": sum(
                    1 for b in ativos if b["_fim"] is not None and indice_mes(b["_fim"]) == indice_mes(competencia)
                ),
            }
        )
    return linhas


def _estatisticas_naturais(assist: assistencial.Assistencial, fin: financeiro.Financeiro) -> dict[str, float]:
    """Indicadores de calibração calculados sobre os dados naturais (antes dos casos de borda)."""
    itens_validos = [i for i in assist.itens if i["_beneficiario_valido"]]
    despesa = sum(i["valor_apresentado"] - i["valor_glosado"] for i in itens_validos)
    apresentado = sum(i["valor_apresentado"] for i in itens_validos)
    glosado = sum(i["valor_glosado"] for i in itens_validos)
    internacao = sum(
        i["valor_apresentado"] - i["valor_glosado"]
        for i in itens_validos
        if i["_tipo_guia"] in ("INTERNACAO", "HONORARIO")
    )
    receita = sum(m["valor_emitido"] for m in fin.mensalidades if m["_beneficiario"]["_valido"])
    emitido_inad = sum(
        max(m["valor_emitido"] - m["valor_pago"], 0) for m in fin.mensalidades if m["_beneficiario"]["_valido"]
    )
    return {
        "guias": len(assist.guias),
        "itens": len(assist.itens),
        "mensalidades": len(fin.mensalidades),
        "sinistralidade": despesa / receita,
        "taxa_glosa": glosado / apresentado,
        "participacao_internacao": internacao / despesa,
        "inadimplencia": emitido_inad / receita,
    }


def _texto_monetario(linhas: list[dict], colunas: list[str]) -> list[dict]:
    saida = []
    for linha in linhas:
        nova = dict(linha)
        for c in colunas:
            nova[c] = centavos_para_texto(nova[c])
        saida.append(nova)
    return saida


def gerar(config: Configuracao | None = None) -> ResultadoGeracao:
    """Executa toda a geração em memória."""
    config = config or Configuracao()
    rng = random.Random(config.seed)
    fake = Faker("pt_BR")
    fake.seed_instance(config.seed)

    planos = referencias.gerar_planos(rng)
    tabela = referencias.gerar_tabela_precos(rng, planos)
    precos = referencias.indexar_precos(tabela)
    empresas = referencias.gerar_empresas(rng, fake, config)
    prestadores = referencias.gerar_prestadores(rng, fake, config)
    procedimentos = referencias.gerar_procedimentos(rng)
    LOGGER.info(
        "Referências: %d planos, %d preços, %d empresas, %d prestadores, %d procedimentos",
        len(planos),
        len(tabela),
        len(empresas),
        len(prestadores),
        len(procedimentos),
    )

    cad, ctx_cad = cadastro.gerar_cadastro(rng, fake, config, empresas)
    casos_borda.criar_dependentes_orfaos(ctx_cad, cad, config.proporcoes.e05_dependentes_orfaos)
    movimentacoes = cadastro.gerar_movimentacoes(ctx_cad, cad.beneficiarios)
    e04 = casos_borda.selecionar_dependentes_sem_titular(rng, cad, config.proporcoes.e04_dependentes_sem_titular)
    LOGGER.info(
        "Cadastro: %d contratos, %d beneficiários, %d movimentações",
        len(cad.contratos),
        len(cad.beneficiarios),
        len(movimentacoes),
    )

    rede = assistencial.Rede.montar(prestadores, procedimentos)
    planos_idx = {p["cod_plano"]: p for p in planos}
    assist = assistencial.gerar_utilizacao(config, cad.beneficiarios, planos, rede)
    fin = financeiro.gerar_mensalidades(rng, config, cad.beneficiarios, precos)
    guias_por_numero = {g["numero_guia"]: g for g in assist.guias}
    for item in assist.itens:
        guia = guias_por_numero[item["numero_guia"]]
        item["_beneficiario_valido"] = guia["_beneficiario"]["_valido"]
        item["_tipo_guia"] = guia["tipo_guia"]
    estatisticas = _estatisticas_naturais(assist, fin)
    itens_naturais = [dict(i) for i in assist.itens]
    mensalidades_naturais = list(fin.mensalidades)
    guias_naturais = list(assist.guias)
    itens_por_guia: dict[str, list[dict]] = {}
    for item in assist.itens:
        itens_por_guia.setdefault(item["numero_guia"], []).append(item)
    LOGGER.info(
        "Natural: %d guias, %d itens, %d mensalidades; sinistralidade %.1f%%, glosa %.1f%%, internação %.1f%% da despesa",
        estatisticas["guias"],
        estatisticas["itens"],
        estatisticas["mensalidades"],
        100 * estatisticas["sinistralidade"],
        100 * estatisticas["taxa_glosa"],
        100 * estatisticas["participacao_internacao"],
    )

    ctx = casos_borda.ContextoInjecao(
        rng=rng, config=config, rede=rede, planos=planos_idx, cadastro=cad, assist=assist, fin=fin, precos=precos
    )
    casos_borda.registrar_cascata_orfaos(ctx, movimentacoes)
    casos_borda.injetar_fora_vigencia(ctx, e04, len(guias_naturais))
    casos_borda.injetar_internacao_ambulatorial(ctx)
    casos_borda.injetar_erros_de_guia(ctx, guias_naturais)
    casos_borda.injetar_erros_de_item(ctx, guias_naturais, itens_por_guia)
    casos_borda.injetar_duplicatas_assistenciais(ctx)
    casos_borda.injetar_mensalidades(ctx, e04)
    beneficiarios_saida = casos_borda.preparar_beneficiarios_saida(ctx, e04)
    empresas_saida = [dict(e) for e in empresas]
    prestadores_saida = [dict(p) for p in prestadores]
    casos_borda.sujar_empresas_e_prestadores(ctx, empresas_saida, prestadores_saida)

    tabela_saida = [dict(t, valor_mensalidade=centavos_para_texto(t["_valor_centavos"])) for t in tabela]
    tabelas = {
        "planos": planos,
        "tabela_precos": tabela_saida,
        "empresas": empresas_saida,
        "contratos": cad.contratos,
        "beneficiarios": beneficiarios_saida,
        "movimentacoes_plano": movimentacoes,
        "prestadores": prestadores_saida,
        "procedimentos": procedimentos,
        "guias": assist.guias,
        "guia_itens": _texto_monetario(assist.itens, ["valor_apresentado", "valor_glosado", "valor_pago"]),
        "mensalidades": _texto_monetario(fin.mensalidades, ["valor_emitido", "valor_pago"]),
        "casos_borda_esperados": ctx.manifesto.linhas(),
        "controle_carteira_esperada": _controle_carteira(cad.beneficiarios),
    }
    return ResultadoGeracao(
        tabelas=tabelas,
        estatisticas=estatisticas,
        planos=planos,
        tabela_precos=tabela,
        beneficiarios=cad.beneficiarios,
        itens_naturais=itens_naturais,
        mensalidades_naturais=mensalidades_naturais,
        qtd_guias_naturais=len(guias_naturais),
    )


def gravar(resultado: ResultadoGeracao, saida: Path) -> None:
    """Grava cada tabela em CSV UTF-8, separador vírgula, com as colunas da seção 2.1 do plano."""
    saida.mkdir(parents=True, exist_ok=True)
    for nome, colunas in COLUNAS.items():
        df = pd.DataFrame(
            [{c: linha.get(c) for c in colunas} for linha in resultado.tabelas[nome]], columns=colunas, dtype=object
        )
        df.to_csv(saida / f"{nome}.csv", index=False, lineterminator="\n", encoding="utf-8")
        LOGGER.info("%-28s %8d linhas", f"{nome}.csv", len(df))


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera os dados fictícios da Vida Plena Saúde.")
    parser.add_argument("--seed", type=int, default=SEED_PADRAO, help="semente aleatória (padrão: 42)")
    parser.add_argument("--saida", type=Path, default=Path("data/raw"), help="pasta de saída dos CSVs")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    inicio = time.perf_counter()
    resultado = gerar(Configuracao(seed=args.seed))
    gravar(resultado, args.saida)
    LOGGER.info("Geração concluída em %.1f s (seed %d) em %s", time.perf_counter() - inicio, args.seed, args.saida)


if __name__ == "__main__":
    main()
