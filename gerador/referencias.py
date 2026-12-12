"""Tabelas de referência: planos, tabela de preços RN 63, empresas, prestadores e procedimentos.

Todos os nomes, CNPJs, CPFs, registros ANS e códigos de procedimento são fictícios.
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from faker import Faker

from gerador.config import FAIXAS_RN63, MULTIPLICADORES_FAIXA, Configuracao
from gerador.util import apenas_digitos, data_aleatoria, escolher_ponderado, reais_para_centavos

# --- Geografia -------------------------------------------------------------------------------

MUNICIPIOS_POR_UF: dict[str, list[tuple[str, float]]] = {
    "AM": [
        ("Manaus", 0.80),
        ("Parintins", 0.05),
        ("Itacoatiara", 0.05),
        ("Manacapuru", 0.05),
        ("Tefé", 0.03),
        ("Coari", 0.02),
    ],
    "PA": [("Belém", 0.6), ("Santarém", 0.25), ("Ananindeua", 0.15)],
    "RR": [("Boa Vista", 1.0)],
    "RO": [("Porto Velho", 0.75), ("Ji-Paraná", 0.25)],
    "AC": [("Rio Branco", 1.0)],
    "AP": [("Macapá", 1.0)],
    "TO": [("Palmas", 1.0)],
    "SP": [("São Paulo", 1.0)],
    "DF": [("Brasília", 1.0)],
    "CE": [("Fortaleza", 1.0)],
    "PE": [("Recife", 1.0)],
    "RJ": [("Rio de Janeiro", 1.0)],
}
PESOS_UF: dict[str, float] = {
    "AM": 0.70,
    "PA": 0.09,
    "RR": 0.05,
    "RO": 0.05,
    "AC": 0.03,
    "AP": 0.03,
    "TO": 0.01,
    "SP": 0.01,
    "DF": 0.01,
    "CE": 0.007,
    "PE": 0.007,
    "RJ": 0.006,
}


def sortear_local(rng: random.Random, pesos_uf: dict[str, float] | None = None) -> tuple[str, str]:
    """Sorteia (UF, município) com a distribuição da carteira (~70% AM)."""
    pesos = pesos_uf or PESOS_UF
    ufs = list(pesos.keys())
    uf = escolher_ponderado(rng, ufs, [pesos[u] for u in ufs])
    municipios = MUNICIPIOS_POR_UF[uf]
    municipio = escolher_ponderado(rng, [m for m, _ in municipios], [p for _, p in municipios])
    return uf, municipio


def nome_limpo(texto: str) -> str:
    """Nome sem espaços duplicados nem nas pontas (forma canônica antes da sujeira do E17)."""
    return " ".join(texto.split())


# --- Planos e preços -------------------------------------------------------------------------

# cod_plano, nome, segmentação, acomodação, abrangência, tipo de contratação,
# preço base da 1ª faixa (vigência mai/2023), início de comercialização.
PLANOS_BASE: list[tuple[str, str, str, str, str, str, float, str]] = [
    (
        "VPI01",
        "Vida Plena Essencial Ambulatorial",
        "AMBULATORIAL",
        "NAO_SE_APLICA",
        "MUNICIPAL",
        "INDIVIDUAL",
        135.0,
        "2012-03-01",
    ),
    (
        "VPI02",
        "Vida Plena Individual Enfermaria",
        "AMB_HOSP_OBST",
        "ENFERMARIA",
        "ESTADUAL",
        "INDIVIDUAL",
        228.0,
        "2010-06-01",
    ),
    (
        "VPI03",
        "Vida Plena Individual Apartamento",
        "AMB_HOSP_OBST",
        "APARTAMENTO",
        "NACIONAL",
        "INDIVIDUAL",
        308.0,
        "2010-06-01",
    ),
    (
        "VPE01",
        "Vida Plena Empresa Enfermaria",
        "AMB_HOSP_OBST",
        "ENFERMARIA",
        "ESTADUAL",
        "COLETIVO_EMPRESARIAL",
        168.0,
        "2011-01-01",
    ),
    (
        "VPE02",
        "Vida Plena Empresa Apartamento",
        "AMB_HOSP_OBST",
        "APARTAMENTO",
        "ESTADUAL",
        "COLETIVO_EMPRESARIAL",
        214.0,
        "2011-01-01",
    ),
    (
        "VPE03",
        "Vida Plena Empresa Executivo",
        "AMB_HOSP_OBST",
        "APARTAMENTO",
        "NACIONAL",
        "COLETIVO_EMPRESARIAL",
        290.0,
        "2014-08-01",
    ),
    (
        "VPA01",
        "Vida Plena Adesão Enfermaria",
        "AMB_HOSP_OBST",
        "ENFERMARIA",
        "ESTADUAL",
        "COLETIVO_ADESAO",
        200.0,
        "2013-02-01",
    ),
    (
        "VPA02",
        "Vida Plena Adesão Apartamento",
        "AMB_HOSP_OBST",
        "APARTAMENTO",
        "NACIONAL",
        "COLETIVO_ADESAO",
        268.0,
        "2013-02-01",
    ),
]

VIGENCIAS_PRECO: list[date] = [date(2023, 5, 1), date(2024, 5, 1), date(2025, 5, 1)]
FIM_ULTIMA_VIGENCIA = date(2026, 4, 30)


def gerar_planos(rng: random.Random) -> list[dict]:
    """Os 8 planos da operadora (1 ambulatorial, 3 individuais, 3 empresariais, 2 adesão)."""
    planos = []
    for cod, nome, segmentacao, acomodacao, abrangencia, tipo, base, inicio in PLANOS_BASE:
        planos.append(
            {
                "cod_plano": cod,
                "nome_plano": nome,
                "registro_ans": f"4{rng.randint(10_000_000, 99_999_999)}",
                "segmentacao": segmentacao,
                "acomodacao": acomodacao,
                "abrangencia": abrangencia,
                "tipo_contratacao": tipo,
                "data_inicio_comercializacao": inicio,
                "_preco_base": base,
            }
        )
    return planos


def gerar_tabela_precos(rng: random.Random, planos: list[dict]) -> list[dict]:
    """240 linhas: 8 planos × 10 faixas × 3 vigências, reajuste anual de 6% a 9% em maio."""
    linhas = []
    for plano in planos:
        fator = 1.0
        for i, inicio in enumerate(VIGENCIAS_PRECO):
            if i > 0:
                fator *= 1 + rng.uniform(0.06, 0.09)
            fim = VIGENCIAS_PRECO[i + 1] - timedelta(days=1) if i + 1 < len(VIGENCIAS_PRECO) else FIM_ULTIMA_VIGENCIA
            base_vigencia = plano["_preco_base"] * fator
            for (codigo, _, _), multiplicador in zip(FAIXAS_RN63, MULTIPLICADORES_FAIXA, strict=True):
                linhas.append(
                    {
                        "cod_plano": plano["cod_plano"],
                        "faixa_etaria": codigo,
                        "vigencia_inicio": inicio.isoformat(),
                        "vigencia_fim": fim.isoformat(),
                        "_valor_centavos": reais_para_centavos(base_vigencia * multiplicador),
                    }
                )
    return linhas


def indexar_precos(tabela: list[dict]) -> dict[tuple[str, int, str], int]:
    """Índice (cod_plano, faixa, vigencia_inicio) -> valor em centavos."""
    return {(t["cod_plano"], t["faixa_etaria"], t["vigencia_inicio"]): t["_valor_centavos"] for t in tabela}


def vigencia_do_preco(competencia: date) -> str:
    """Início da vigência de preço que vale para a competência (reajuste em maio)."""
    escolhida = VIGENCIAS_PRECO[0]
    for inicio in VIGENCIAS_PRECO:
        if inicio <= competencia:
            escolhida = inicio
    return escolhida.isoformat()


# --- Empresas --------------------------------------------------------------------------------

SETORES = [
    "COMERCIO",
    "INDUSTRIA",
    "SERVICOS",
    "TECNOLOGIA",
    "EDUCACAO",
    "LOGISTICA",
    "CONSTRUCAO",
    "SAUDE",
    "AGRONEGOCIO",
]
ENTIDADES_ADESAO = [
    "Associação dos Profissionais de Contabilidade",
    "Sindicato dos Comerciários",
    "Associação dos Engenheiros",
    "Conselho dos Profissionais de Administração",
    "Associação dos Servidores Municipais",
    "Sindicato dos Professores",
    "Associação Comercial",
    "Associação dos Advogados",
    "Sindicato dos Bancários",
    "Associação dos Arquitetos",
    "Associação dos Farmacêuticos",
    "Sindicato dos Metalúrgicos",
    "Associação dos Corretores de Imóveis",
    "Associação dos Profissionais de TI",
    "Sindicato dos Rodoviários",
    "Associação dos Nutricionistas",
    "Associação dos Psicólogos",
    "Sindicato dos Jornalistas",
    "Associação dos Agrônomos",
    "Associação dos Economistas",
]


def gerar_empresas(rng: random.Random, fake: Faker, config: Configuracao) -> list[dict]:
    """Empresas contratantes (coletivo empresarial) e entidades de classe (coletivo por adesão)."""
    empresas: list[dict] = []
    cnpjs: set[str] = set()

    def novo_cnpj() -> str:
        while True:
            cnpj = apenas_digitos(fake.cnpj())
            if cnpj not in cnpjs:
                cnpjs.add(cnpj)
                return cnpj

    for _ in range(config.volumes.empresas_empresariais):
        nome_base = nome_limpo(
            fake.last_name()
            + " "
            + rng.choice(
                [
                    "Comércio",
                    "Indústria",
                    "Serviços",
                    "Tecnologia",
                    "Logística",
                    "Engenharia",
                    "Distribuidora",
                    "Alimentos",
                ]
            )
        )
        uf, municipio = sortear_local(rng, {"AM": 0.85, "PA": 0.07, "RR": 0.03, "RO": 0.03, "AC": 0.02})
        empresas.append(
            {
                "cnpj": novo_cnpj(),
                "razao_social": f"{nome_base} Ltda",
                "nome_fantasia": nome_base,
                "porte": escolher_ponderado(rng, ["MEI", "PEQUENA", "MEDIA", "GRANDE"], [0.05, 0.45, 0.35, 0.15]),
                "setor": rng.choice(SETORES),
                "uf": uf,
                "municipio": municipio,
                "_tipo": "COLETIVO_EMPRESARIAL",
            }
        )
    for i in range(config.volumes.entidades_adesao):
        nome = f"{ENTIDADES_ADESAO[i % len(ENTIDADES_ADESAO)]} do Norte"
        empresas.append(
            {
                "cnpj": novo_cnpj(),
                "razao_social": nome,
                "nome_fantasia": nome.split(" do")[0].replace("Associação", "Assoc."),
                "porte": "MEDIA",
                "setor": "ASSOCIATIVO",
                "uf": "AM",
                "municipio": "Manaus",
                "_tipo": "COLETIVO_ADESAO",
            }
        )
    return empresas


# --- Prestadores -----------------------------------------------------------------------------

ESPECIALIDADES = [
    "CLINICA_MEDICA",
    "PEDIATRIA",
    "GINECOLOGIA_OBSTETRICIA",
    "CARDIOLOGIA",
    "ORTOPEDIA",
    "DERMATOLOGIA",
    "OFTALMOLOGIA",
    "OTORRINOLARINGOLOGIA",
    "ENDOCRINOLOGIA",
    "PSIQUIATRIA",
    "NEUROLOGIA",
    "UROLOGIA",
    "CIRURGIA_GERAL",
    "GASTROENTEROLOGIA",
]


def gerar_prestadores(rng: random.Random, fake: Faker, config: Configuracao) -> list[dict]:
    """Rede credenciada: hospitais, clínicas, laboratórios, centros de diagnóstico e médicos."""
    v = config.volumes
    tipos = (
        [("HOSPITAL", "Hospital")] * v.hospitais
        + [("CLINICA", "Clínica")] * v.clinicas
        + [("LABORATORIO", "Laboratório")] * v.laboratorios
        + [("CENTRO_DIAGNOSTICO", "Centro de Diagnóstico")] * v.centros_diagnostico
        + [("MEDICO", "")] * v.prestadores_medicos
    )
    documentos: set[str] = set()
    prestadores = []
    for i, (tipo, prefixo) in enumerate(tipos, start=1):
        while True:
            documento = apenas_digitos(fake.cpf() if tipo == "MEDICO" else fake.cnpj())
            if documento not in documentos:
                documentos.add(documento)
                break
        if tipo == "MEDICO":
            nome = nome_limpo(fake.name())
        else:
            nome = nome_limpo(
                f"{prefixo} {fake.last_name()} {rng.choice(['', 'Saúde', 'Vida', 'Norte', 'Amazônia', 'Central'])}"
            )
        uf, municipio = sortear_local(rng, {"AM": 0.82, "PA": 0.06, "RR": 0.04, "RO": 0.04, "AC": 0.02, "AP": 0.02})
        especialidade = rng.choice(ESPECIALIDADES) if tipo in ("MEDICO", "CLINICA") else None
        credenciamento = data_aleatoria(rng, date(2008, 1, 1), date(2023, 6, 30))
        prestadores.append(
            {
                "id_prestador": f"P{i:05d}",
                "cnpj_cpf": documento,
                "nome": nome,
                "tipo_prestador": tipo,
                "especialidade": especialidade,
                "uf": uf,
                "municipio": municipio,
                "data_credenciamento": credenciamento.isoformat(),
                "data_descredenciamento": None,
                "_credenciamento": credenciamento,
                "_descredenciamento": None,
                "_fator_glosa": min(rng.lognormvariate(0, 0.55), 4.0),
            }
        )
    # Uma parte da rede sai durante o período (nunca hospitais, para não esvaziar a rede hospitalar).
    candidatos = [p for p in prestadores if p["tipo_prestador"] != "HOSPITAL"]
    qtd = round(len(prestadores) * config.proporcoes.prestadores_descredenciados)
    for p in rng.sample(candidatos, qtd):
        fim = data_aleatoria(rng, date(2024, 2, 1), date(2025, 9, 30))
        p["_descredenciamento"] = fim
        p["data_descredenciamento"] = fim.isoformat()
    return prestadores


# --- Procedimentos TUSS fictícios ------------------------------------------------------------

# (grupo, subgrupo, papel interno, prefixo do código, lista de descrições, faixa de valor de referência)
CATALOGO_PROCEDIMENTOS: list[tuple[str, str, str, str, list[str], tuple[float, float]]] = [
    (
        "CONSULTA",
        "ELETIVA",
        "consulta",
        "1",
        [
            "Consulta em consultório - clínica médica",
            "Consulta em consultório - pediatria",
            "Consulta em consultório - ginecologia",
            "Consulta em consultório - cardiologia",
            "Consulta em consultório - ortopedia",
            "Consulta em consultório - dermatologia",
            "Consulta em consultório - oftalmologia",
            "Consulta em consultório - endocrinologia",
            "Consulta em consultório - psiquiatria",
            "Consulta em consultório - neurologia",
        ],
        (110.0, 190.0),
    ),
    (
        "CONSULTA",
        "URGENCIA",
        "consulta_ps",
        "1",
        [
            "Consulta em pronto-socorro - adulto",
            "Consulta em pronto-socorro - pediátrico",
        ],
        (160.0, 240.0),
    ),
    (
        "TERAPIA",
        "REABILITACAO",
        "terapia",
        "2",
        [
            "Sessão de fisioterapia motora",
            "Sessão de fisioterapia respiratória",
            "Sessão de RPG",
            "Sessão de fonoaudiologia",
            "Sessão de terapia ocupacional",
            "Sessão de psicoterapia individual",
            "Sessão de psicoterapia infantil",
            "Sessão de acupuntura",
            "Consulta de nutrição",
            "Sessão de hidroterapia",
            "Sessão de psicopedagogia",
            "Sessão de fisioterapia pélvica",
            "Sessão de fisioterapia neurológica",
            "Sessão de terapia ABA",
            "Sessão de musicoterapia",
            "Sessão de osteopatia",
            "Sessão de pilates clínico",
            "Avaliação neuropsicológica",
            "Sessão de terapia cognitivo-comportamental",
            "Sessão de fonoterapia infantil",
            "Sessão de reabilitação cardíaca",
            "Sessão de reabilitação pulmonar",
        ],
        (70.0, 160.0),
    ),
    (
        "TERAPIA",
        "ALTA_COMPLEXIDADE",
        "terapia_alto_custo",
        "2",
        [
            "Sessão de hemodiálise",
            "Sessão de quimioterapia ambulatorial",
            "Sessão de radioterapia",
            "Imunoterapia ambulatorial",
            "Infusão de medicamento imunobiológico",
            "Sessão de diálise peritoneal",
            "Sessão de oxigenoterapia hiperbárica",
            "Braquiterapia",
        ],
        (700.0, 4800.0),
    ),
    (
        "EXAME",
        "LABORATORIAL",
        "exame_lab",
        "4",
        [
            "Hemograma completo",
            "Glicemia de jejum",
            "Hemoglobina glicada",
            "Colesterol total e frações",
            "Triglicerídeos",
            "Creatinina",
            "Ureia",
            "TSH",
            "T4 livre",
            "Urina tipo 1",
            "Urocultura",
            "TGO",
            "TGP",
            "Gama GT",
            "Ácido úrico",
            "Vitamina D",
            "Vitamina B12",
            "Ferritina",
            "Proteína C reativa",
            "VHS",
            "Sódio",
            "Potássio",
            "Cálcio",
            "Magnésio",
            "PSA total",
            "Beta HCG",
            "Parasitológico de fezes",
            "Coagulograma",
            "Tipagem sanguínea",
            "Sorologia para dengue",
            "Sorologia para hepatite B",
            "Sorologia para hepatite C",
            "Sorologia para HIV",
            "Teste rápido de COVID-19",
            "Bilirrubinas",
            "Fosfatase alcalina",
            "Amilase",
            "Lipase",
            "Albumina",
            "Ferro sérico",
            "Insulina",
            "Cortisol",
            "Testosterona total",
            "Estradiol",
            "Prolactina",
            "FSH",
            "LH",
            "Progesterona",
            "Anti-TPO",
            "Hemocultura",
            "Cultura de secreção",
            "Exame de malária (gota espessa)",
            "Sorologia para toxoplasmose",
            "Sorologia para rubéola",
            "Eletroforese de proteínas",
            "Clearance de creatinina",
            "Microalbuminúria",
            "Ácido fólico",
            "Zinco",
            "D-dímero",
            "Troponina",
            "CK-MB",
            "BNP",
            "Gasometria arterial",
            "Lactato",
        ],
        (8.0, 75.0),
    ),
    (
        "EXAME",
        "IMAGEM",
        "exame_imagem",
        "4",
        [
            "Radiografia de tórax",
            "Radiografia de coluna lombar",
            "Radiografia de joelho",
            "Radiografia de mão",
            "Radiografia de seios da face",
            "Ultrassonografia de abdome total",
            "Ultrassonografia pélvica",
            "Ultrassonografia transvaginal",
            "Ultrassonografia obstétrica",
            "Ultrassonografia de tireoide",
            "Ultrassonografia de mamas",
            "Ultrassonografia de rins e vias urinárias",
            "Mamografia bilateral",
            "Densitometria óssea",
            "Eletrocardiograma",
            "Ecocardiograma transtorácico",
            "Holter 24 horas",
            "MAPA 24 horas",
            "Teste ergométrico",
            "Doppler de carótidas",
            "Doppler venoso de membros inferiores",
            "Eletroencefalograma",
            "Espirometria",
            "Audiometria",
            "Mapeamento de retina",
            "Tonometria",
            "Colposcopia",
            "Citologia oncótica",
        ],
        (45.0, 320.0),
    ),
    (
        "EXAME",
        "ALTA_COMPLEXIDADE",
        "exame_alto_custo",
        "4",
        [
            "Tomografia de crânio",
            "Tomografia de tórax",
            "Tomografia de abdome",
            "Tomografia de coluna",
            "Ressonância magnética de crânio",
            "Ressonância magnética de joelho",
            "Ressonância magnética de coluna",
            "Ressonância magnética de abdome",
            "Ressonância magnética de ombro",
            "Angiotomografia coronariana",
            "Cintilografia miocárdica",
            "Endoscopia digestiva alta",
            "Colonoscopia",
            "PET-CT oncológico",
            "Cateterismo cardíaco diagnóstico",
            "Biópsia guiada por ultrassom",
        ],
        (380.0, 2400.0),
    ),
    (
        "CIRURGIA",
        "GERAL",
        "cirurgia",
        "3",
        [
            "Apendicectomia",
            "Colecistectomia videolaparoscópica",
            "Herniorrafia inguinal",
            "Herniorrafia umbilical",
            "Histerectomia",
            "Miomectomia",
            "Laqueadura tubária",
            "Vasectomia",
            "Artroscopia de joelho",
            "Reconstrução de ligamento cruzado",
            "Artroplastia total de quadril",
            "Artroplastia total de joelho",
            "Osteossíntese de fêmur",
            "Osteossíntese de rádio",
            "Facectomia com implante de lente",
            "Amigdalectomia",
            "Adenoidectomia",
            "Septoplastia",
            "Tireoidectomia",
            "Prostatectomia",
            "Ressecção transuretral de próstata",
            "Nefrolitotripsia",
            "Ureterolitotripsia",
            "Hemorroidectomia",
            "Fistulectomia anal",
            "Mastectomia",
            "Quadrantectomia",
            "Angioplastia coronariana",
            "Revascularização do miocárdio",
            "Implante de marcapasso",
            "Safenectomia",
            "Cirurgia de varizes",
            "Craniotomia",
            "Microdiscectomia",
            "Artrodese de coluna",
            "Gastrectomia",
            "Colectomia",
            "Hernioplastia incisional",
            "Bariátrica (gastroplastia)",
            "Exérese de lesão de pele",
            "Drenagem de abscesso",
            "Curetagem uterina",
            "Conização do colo uterino",
            "Correção de estrabismo",
            "Timpanoplastia",
            "Orquiectomia",
            "Postectomia",
            "Debridamento cirúrgico",
        ],
        (650.0, 7500.0),
    ),
    (
        "CIRURGIA",
        "OBSTETRICIA",
        "parto",
        "3",
        ["Cesariana", "Parto normal"],
        (1800.0, 3600.0),
    ),
    (
        "INTERNACAO",
        "DIARIA",
        "diaria_enfermaria",
        "6",
        [
            "Diária de enfermaria (2 leitos)",
            "Diária de enfermaria (3 ou mais leitos)",
            "Diária de enfermaria pediátrica",
        ],
        (430.0, 620.0),
    ),
    (
        "INTERNACAO",
        "DIARIA",
        "diaria_apartamento",
        "6",
        [
            "Diária de apartamento standard",
            "Diária de apartamento luxo",
            "Diária de apartamento pediátrico",
        ],
        (720.0, 1050.0),
    ),
    (
        "INTERNACAO",
        "DIARIA",
        "diaria_obstetrica_enfermaria",
        "6",
        ["Diária de enfermaria obstétrica"],
        (430.0, 620.0),
    ),
    (
        "INTERNACAO",
        "DIARIA",
        "diaria_obstetrica_apartamento",
        "6",
        ["Diária de apartamento obstétrico"],
        (720.0, 1050.0),
    ),
    (
        "INTERNACAO",
        "DIARIA",
        "diaria_uti",
        "6",
        [
            "Diária de UTI adulto",
            "Diária de UTI neonatal",
            "Diária de UTI pediátrica",
            "Diária de unidade semi-intensiva",
        ],
        (2100.0, 3600.0),
    ),
    (
        "INTERNACAO",
        "TAXA",
        "taxa",
        "6",
        [
            "Taxa de sala cirúrgica (porte 1)",
            "Taxa de sala cirúrgica (porte 2)",
            "Taxa de sala cirúrgica (porte 3)",
            "Taxa de sala de recuperação anestésica",
            "Taxa de observação",
            "Taxa de administração de medicamentos",
            "Taxa de enfermagem",
            "Taxa de nutrição enteral",
            "Taxa de equipamentos",
            "Taxa de gases medicinais",
        ],
        (220.0, 1600.0),
    ),
    (
        "INTERNACAO",
        "MATERIAL",
        "material",
        "6",
        [
            "Materiais descartáveis (kit básico)",
            "Materiais descartáveis (kit cirúrgico)",
            "Fios de sutura",
            "Cateteres e sondas",
            "Curativos especiais",
            "Equipos e seringas",
        ],
        (180.0, 1400.0),
    ),
    (
        "INTERNACAO",
        "MEDICAMENTO",
        "medicamento",
        "6",
        [
            "Medicamentos hospitalares (antibióticos)",
            "Medicamentos hospitalares (analgésicos)",
            "Medicamentos hospitalares (anestésicos)",
            "Medicamentos hospitalares (anticoagulantes)",
            "Soluções e soros",
            "Hemoderivados",
        ],
        (250.0, 2600.0),
    ),
    (
        "INTERNACAO",
        "OPME",
        "opme",
        "6",
        [
            "Órtese/prótese (stent)",
            "Órtese/prótese (placa e parafusos)",
            "Prótese de quadril",
            "Prótese de joelho",
            "Lente intraocular",
            "Marcapasso",
        ],
        (2500.0, 16000.0),
    ),
]


# Restrições clínicas de sexo e idade por procedimento. A fonte única é o seed do dbt, que o DW usa no teste
# assert_procedimento_compativel_com_sexo_e_idade; o gerador lê o mesmo arquivo para só sortear o que é possível.
ARQUIVO_RESTRICOES = (
    Path(__file__).resolve().parents[1] / "dbt_vida_plena" / "seeds" / "seed_restricoes_procedimento.csv"
)


@dataclass(frozen=True)
class Restricao:
    """Quem pode receber um procedimento: sexo permitido (None = ambos) e idade completa mínima e máxima."""

    sexo: str | None
    idade_min: int
    idade_max: int | None

    def permite(self, sexo: str, idade: int) -> bool:
        if self.sexo is not None and sexo != self.sexo:
            return False
        return idade >= self.idade_min and (self.idade_max is None or idade <= self.idade_max)


SEM_RESTRICAO = Restricao(None, 0, None)


def carregar_restricoes(caminho: Path = ARQUIVO_RESTRICOES) -> dict[str, Restricao]:
    """Lê o seed de restrições (descrição do procedimento -> Restricao)."""
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        return {
            linha["descricao"]: Restricao(
                sexo=linha["sexo_permitido"] or None,
                idade_min=int(linha["idade_minima"] or 0),
                idade_max=int(linha["idade_maxima"]) if linha["idade_maxima"] else None,
            )
            for linha in csv.DictReader(arquivo)
        }


def gerar_procedimentos(rng: random.Random) -> list[dict]:
    """Cerca de 250 códigos TUSS fictícios de 8 dígitos, com prefixo por grupo e restrição de sexo e idade."""
    restricoes = carregar_restricoes()
    procedimentos = []
    codigos: set[str] = set()
    for grupo, subgrupo, papel, prefixo, descricoes, (minimo, maximo) in CATALOGO_PROCEDIMENTOS:
        for descricao in descricoes:
            while True:
                codigo = f"{prefixo}{rng.randint(0, 9_999_999):07d}"
                if codigo not in codigos:
                    codigos.add(codigo)
                    break
            valor = round(rng.uniform(minimo, maximo), 2)
            procedimentos.append(
                {
                    "cod_tuss": codigo,
                    "descricao": descricao,
                    "grupo": grupo,
                    "subgrupo": subgrupo,
                    "valor_referencia": f"{valor:.2f}",
                    "_papel": papel,
                    "_valor_centavos": reais_para_centavos(valor),
                    "_restricao": restricoes.get(descricao, SEM_RESTRICAO),
                }
            )
    return procedimentos
