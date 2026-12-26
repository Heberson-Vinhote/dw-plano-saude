# Vida Plena Saúde — data warehouse fictício de operadora de plano de saúde.
# Ponto único de execução: `make all` gera os dados, constrói o DW, responde às 12 perguntas e gera a documentação.

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help

RAIZ    := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
VENV    := $(RAIZ)/.venv
# Com um ambiente virtual em .venv (criado por `make instalar`), as ferramentas vêm dele; sem ele, do PATH.
PYTHON  ?= $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)
DBT     ?= $(if $(wildcard $(VENV)/bin/dbt),$(VENV)/bin/dbt,$(shell command -v dbt 2>/dev/null || echo $(HOME)/.local/bin/dbt))
RUFF    ?= $(if $(wildcard $(VENV)/bin/ruff),$(VENV)/bin/ruff,ruff)
ACTIONLINT ?= $(if $(wildcard $(VENV)/bin/actionlint),$(VENV)/bin/actionlint,actionlint)
ZIZMOR  ?= $(if $(wildcard $(VENV)/bin/zizmor),$(VENV)/bin/zizmor,zizmor)
SEED    ?= 42
DBT_DIR := $(RAIZ)/dbt_vida_plena

# Caminhos absolutos lidos pelo profiles.yml e pelas sources do dbt.
# DW_PATH pode ser trocado, por exemplo para um disco local: make all DW_PATH=/tmp/vida_plena.duckdb
DW_PATH ?= $(RAIZ)/warehouse/vida_plena.duckdb
export DW_PATH
export DW_RAW_PATH := $(RAIZ)/data/raw
export DBT_PROFILES_DIR := $(DBT_DIR)
export DBT_SEND_ANONYMOUS_USAGE_STATS := false

.PHONY: help instalar instalar-execucao gerar dbt-debug dbt-seed dbt-build analises docs lint auditar-ci \
        testar-gerador testar-scripts verificar-reprodutibilidade verificar-resultados verificar limpar all

help: ## Lista os alvos disponíveis
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-28s %s\n", $$1, $$2}'

instalar: ## Cria .venv com as dependências de execução e de desenvolvimento (requirements-dev.txt; evita o erro PEP 668)
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install -r requirements-dev.txt

instalar-execucao: ## Cria .venv só com as dependências de execução (requirements.txt), as mesmas da imagem Docker
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install -r requirements.txt

gerar: ## Gera os CSVs fictícios em data/raw (seed 42, reproduzível)
	cd $(RAIZ) && $(PYTHON) -m gerador.gerar_dados --seed $(SEED) --saida data/raw

dbt-debug: ## Confere a configuração do dbt e a conexão com o DuckDB
	@mkdir -p $(dir $(DW_PATH))
	cd $(DBT_DIR) && $(DBT) debug

dbt-seed: ## Carrega só os seeds (faixas RN 63, UFs, motivos de glosa, feriados, restrições de procedimento)
	@mkdir -p $(dir $(DW_PATH))
	cd $(DBT_DIR) && $(DBT) seed

dbt-build: ## dbt build: seeds, modelos com contratos, testes de dados e unit tests
	@mkdir -p $(dir $(DW_PATH))
	cd $(DBT_DIR) && $(DBT) build

analises: ## Compila as análises Q01–Q12 e escreve docs/resultados.md
	cd $(DBT_DIR) && $(DBT) compile --select "path:analyses"
	cd $(RAIZ) && $(PYTHON) scripts/responder_perguntas.py

docs: ## Gera a documentação do dbt e confere se todo modelo e coluna está descrito
	cd $(DBT_DIR) && $(DBT) docs generate
	cd $(RAIZ) && $(PYTHON) scripts/checar_documentacao.py

lint: ## ruff (regras e formatação) no gerador, nos testes e nos scripts
	cd $(RAIZ) && $(RUFF) check gerador tests_gerador scripts tests_scripts && \
		$(RUFF) format --check gerador tests_gerador scripts tests_scripts

auditar-ci: ## Audita os workflows do GitHub Actions (actionlint + zizmor, sem rede)
	cd $(RAIZ) && $(ACTIONLINT) && $(ZIZMOR) --offline .github

testar-gerador: ## pytest do gerador
	cd $(RAIZ) && $(PYTHON) -m pytest tests_gerador

testar-scripts: ## pytest dos scripts (formatação, portões de documentação e reprodutibilidade, fechamento das respostas)
	cd $(RAIZ) && $(PYTHON) -m pytest tests_scripts

verificar-reprodutibilidade: ## Gera os dados duas vezes com a mesma seed e compara o sha256 de todos os CSVs
	cd $(RAIZ) && $(PYTHON) scripts/verificar_reprodutibilidade.py --seed $(SEED)

verificar-resultados: ## Roda as 12 análises duas vezes no DW já construído e confere que batem com docs/resultados.md
	cd $(DBT_DIR) && $(DBT) compile --select "path:analyses" --quiet
	cd $(RAIZ) && $(PYTHON) scripts/responder_perguntas.py --conferir

verificar: lint auditar-ci testar-gerador testar-scripts verificar-reprodutibilidade verificar-resultados ## Lint + auditoria dos workflows + pytest + reprodutibilidade dos CSVs e das análises

limpar: ## Apaga os CSVs gerados, o banco DuckDB e os artefatos do dbt
	rm -f $(RAIZ)/data/raw/*.csv $(DW_PATH) $(DW_PATH).wal
	rm -rf $(DBT_DIR)/target $(DBT_DIR)/logs $(DBT_DIR)/dbt_packages

all: ## Do zero: limpar → gerar → dbt build → análises → docs (mostra o tempo total)
	@inicio=$$(date +%s%N); \
	$(MAKE) --no-print-directory limpar gerar dbt-build analises docs; \
	fim=$$(date +%s%N); \
	echo ""; \
	echo "make all concluído em $$(( (fim - inicio) / 1000000000 )) s"
