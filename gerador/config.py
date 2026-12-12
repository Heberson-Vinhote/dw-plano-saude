"""Parâmetros do gerador de dados fictícios da Vida Plena Saúde.

Tudo o que muda o volume, o período ou as proporções dos dados fica aqui,
para que o restante do código só descreva *como* gerar.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

SEED_PADRAO = 42

INICIO_PERIODO = date(2024, 1, 1)
FIM_PERIODO = date(2025, 12, 31)
DATA_CORTE = date(2026, 1, 31)

# Faixas etárias da RN 63 (código, idade mínima, idade máxima).
FAIXAS_RN63: list[tuple[int, int, int]] = [
    (1, 0, 18),
    (2, 19, 23),
    (3, 24, 28),
    (4, 29, 33),
    (5, 34, 38),
    (6, 39, 43),
    (7, 44, 48),
    (8, 49, 53),
    (9, 54, 58),
    (10, 59, 200),
]

# Multiplicador do preço de cada faixa sobre a 1ª faixa.
# Respeita a RN 63: 10ª ≤ 6 × 1ª e variação 7ª→10ª ≤ variação 1ª→7ª.
MULTIPLICADORES_FAIXA: list[float] = [1.00, 1.18, 1.36, 1.50, 1.66, 1.98, 2.46, 3.05, 3.80, 5.90]

# Motivos de glosa (iguais ao seed dbt seed_motivos_glosa.csv).
MOTIVOS_GLOSA_ROTINA: list[str] = [
    "VALOR_ACIMA_TABELA",
    "FALTA_AUTORIZACAO_PREVIA",
    "COBRANCA_DUPLICADA",
    "PROCEDIMENTO_INCOMPATIVEL",
    "DOCUMENTACAO_INCOMPLETA",
    "PRAZO_ENVIO_EXCEDIDO",
]
MOTIVO_BENEFICIARIO_INATIVO = "BENEFICIARIO_INATIVO"
MOTIVO_SEM_COBERTURA = "SEM_COBERTURA"


@dataclass(frozen=True)
class Volumes:
    """Volumes-alvo (seção 3 do plano)."""

    empresas_empresariais: int = 100
    entidades_adesao: int = 20
    familias_individuais: int = 400
    beneficiarios_empresariais: int = 3550
    beneficiarios_adesao: int = 600
    prestadores_medicos: int = 440
    hospitais: int = 20
    clinicas: int = 80
    laboratorios: int = 40
    centros_diagnostico: int = 20


@dataclass(frozen=True)
class Proporcoes:
    """Proporções usadas na geração e na injeção dos casos de borda."""

    adesao_antes_do_periodo: float = 0.78
    risco_cancelamento_mensal: float = 0.0095
    familias_que_mudam_plano: float = 0.08
    prestadores_descredenciados: float = 0.06

    # Utilização (taxas mensais por beneficiário, antes dos multiplicadores de idade/sexo).
    taxa_consulta: float = 0.30
    taxa_sadt: float = 0.33
    taxa_internacao: float = 0.0098
    prob_honorario_por_internacao: float = 0.42
    prob_glosa_item: float = 0.075

    # Mensalidades (E19 e E20).
    mensalidade_nunca_paga: float = 0.04
    mensalidade_paga_parcial: float = 0.02
    mensalidade_paga_atrasada: float = 0.08
    mensalidade_paga_duplicada: float = 0.002

    # Casos de borda (fração sobre o volume natural).
    e01_beneficiario_duplicado: float = 0.01
    e02_item_duplicado: float = 0.005
    e03_guia_duplicada: float = 0.003
    e04_dependentes_sem_titular: int = 20
    e05_dependentes_orfaos: int = 5
    e06_mensalidade_fora_vigencia: float = 0.002
    e07_guias_fora_vigencia: float = 0.01
    e08_guias_fora_vigencia_sem_glosa: int = 30
    e09_internacoes_ambulatorial: int = 40
    e09_proporcao_glosada: float = 0.80
    e10_glosa_maior: float = 0.002
    e11_valor_invalido: float = 0.001
    e12_data_fora_periodo: float = 0.0015
    e12_data_invalida: float = 0.0005
    e13_apresentacao_antes: float = 0.001
    e14_beneficiario_inexistente: float = 0.001
    e15_procedimento_desconhecido: float = 0.001
    e15_prestador_desconhecido: float = 0.001
    e16_prestador_descredenciado: float = 0.002
    e17_texto_sujo: float = 0.05
    e18_nascimento_nulo: float = 0.002


@dataclass(frozen=True)
class Configuracao:
    """Configuração completa de uma execução do gerador."""

    seed: int = SEED_PADRAO
    volumes: Volumes = field(default_factory=Volumes)
    proporcoes: Proporcoes = field(default_factory=Proporcoes)
