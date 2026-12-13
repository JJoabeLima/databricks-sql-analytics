# Databricks SQL Analytics → Parquet Pipeline

> **Aviso de Portfólio:** Este é um projeto demonstrativo e educacional desenvolvido para portfólio técnico. Todas as tabelas, catálogos, métricas, unidades operacionais e registros utilizados no modo de demonstração são **100% fictícios**, não contendo dados corporativos, credenciais ou informações de clientes reais.

## Problema Resolvido

Equipes de dados e Business Intelligence frequentemente precisam extrair grandes volumes de ordens de serviço de campo do **Databricks SQL** para consumo rápido em ferramentas analíticas (como Power BI, Excel ou DuckDB), evitando:
- timeouts e expiração de links de download em consultas longas (resolvido via particionamento em **janelas temporais**);
- duplicidade de registros operacionais (resolvido via `ROW_NUMBER()` no SQL e deduplicação em `pandas`);
- inconsistência de tipagem entre extrações (resolvido com **schema explícito em PyArrow** e compressão **Snappy** em Apache Parquet).

## Arquitetura e Fluxo

```text
Databricks SQL Warehouse (ou Gerador Sintético --demo)
        │  [Extração em janelas de N dias + leitura em blocos]
        ▼
   pandas DataFrame
        │  [Deduplicação, normalização de status, cálculo de SLA e ciclo total]
        ▼
  PyArrow Table (Schema explícito)
        │  [Compressão Snappy]
        ▼
Arquivo .parquet em outputs/ (pronto para BI)
```

## Stack Tecnológica

- **Python 3.10+**
- **Databricks SQL Connector** (`databricks-sql-connector`)
- **pandas** (tratamento e enriquecimento tabular)
- **PyArrow** (tipagem forte e escrita em Apache Parquet)
- **unittest** (testes automatizados com biblioteca padrão)

## Estrutura do Projeto

```text
databricks-sql-analytics/
├── .env.example              # Modelo de variáveis de ambiente (valores fictícios)
├── .gitignore                # Protege segredos, saídas .parquet/.xlsx e caches
├── README.md                 # Documentação do projeto
├── requirements.txt          # Dependências Python
├── scripts/
│   └── run_pipeline.py       # CLI de execução (--demo ou Databricks)
├── src/
│   ├── __init__.py
│   ├── config.py             # Leitura de .env e geração de janelas de datas
│   ├── databricks_client.py  # Montagem da query SQL e leitura em lotes
│   ├── parquet_writer.py     # Schema PyArrow e gravação Parquet
│   ├── pipeline.py           # Orquestração do fluxo completo
│   ├── synthetic_data.py     # Gerador determinístico de dados fictícios
│   └── transform.py          # Regras de limpeza, deduplicação e SLA
└── tests/
    └── test_pipeline.py      # Testes unitários e de integração local
```

## Como Executar

### 1. Instalar dependências

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Modo Demonstração 100% Local (sem Databricks)

Gera dados sintéticos determinísticos (com `seed` fixa), aplica todas as transformações e grava um arquivo `.parquet` em `outputs/`:

```bash
python scripts/run_pipeline.py --demo --rows 500 --seed 42
```

### 3. Modo Produção / Databricks SQL (usando `.env`)

1. Copie o modelo de ambiente:
   ```bash
   cp .env.example .env
   ```
2. Preencha no `.env` o `DATABRICKS_SERVER_HOSTNAME`, `DATABRICKS_HTTP_PATH`, `DATABRICKS_ACCESS_TOKEN` e o catálogo/schema/tabela desejados.
3. Execute sem a flag `--demo`:
   ```bash
   python scripts/run_pipeline.py --start-date 2026-01-01 --end-date 2026-02-01
   ```

## Como Rodar os Testes

```bash
python -m unittest discover -s tests -v
```
