# Imagem para reproduzir o projeto inteiro com um comando:
#   docker build -t vida-plena .
#   docker run --rm -v "$PWD/warehouse:/app/warehouse" -v "$PWD/docs:/app/docs" vida-plena
# Os volumes guardam o banco e docs/resultados.md na máquina; sem eles, somem com o contêiner (--rm).
# Não foi executada no ambiente de construção (sem Docker); o mesmo `make all` roda nativamente.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DBT_SEND_ANONYMOUS_USAGE_STATS=false

RUN apt-get update \
    && apt-get install -y --no-install-recommends make \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Só as dependências de execução; as de desenvolvimento (requirements-dev.txt) ficam fora da imagem.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Gera os dados, constrói o DW (dbt build com todos os testes), responde às 12 perguntas e gera a documentação.
CMD ["make", "all"]
