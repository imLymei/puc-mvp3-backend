# MVP 3 — Backend (API Flask)

API REST que serve o modelo de classificação de **inadimplência de cartão de crédito**
exportado pelo notebook de treinamento (dataset *Default of Credit Card Clients*, UCI 350),
persiste o histórico de previsões em SQLite e documenta todas as rotas com Swagger UI em
`/docs`. O modelo é carregado de forma embarcada de `model/modelo_mvp3.joblib` no startup —
nenhum retreino acontece aqui.

[Notebook (treinamento)](https://github.com/imLymei/puc-mvp3-notebook) ·
[Frontend (Next.js)](https://github.com/imLymei/puc-mvp3-frontend)

## Requirements

- [Python 3.14+](https://www.python.org/downloads/)
- Dependências pinadas em `requirements.txt` (scikit-learn 1.10.0, numpy 2.5.5 — idênticas às
  do notebook que gerou o artefato joblib)

## Installation

1. Clone o repositório:

   ```bash
   git clone https://github.com/imLymei/puc-mvp3-backend.git
   cd puc-mvp3-backend
   ```

2. Crie o venv e instale as dependências:

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

   Com uv: `uv venv && uv pip install -r requirements.txt`.

3. Inicie o servidor:

   ```bash
   flask --app "app:create_app()" run --port 5000
   ```

   Sem ativar o venv: `.venv/bin/flask --app "app:create_app()" run --port 5000` ou
   `uv run flask --app "app:create_app()" run --port 5000`.

4. A API estará disponível em `http://localhost:5000`. Swagger docs em
   `http://localhost:5000/docs`.

### Passo opcional — NixOS

Necessário **somente** no NixOS: os wheels binários do PyPI
(numpy/scipy/scikit-learn) linkeiam `libstdc++.so.6`, que o NixOS não expõe no caminho
padrão do loader; sem esse ajuste, instalar/executar falha com
`libstdc++.so.6: cannot open shared object file`. O repo traz um `shell.nix` que exporta
a biblioteca do store — entre nele **antes dos passos acima**:

```bash
nix-shell shell.nix
```

Em Windows, macOS ou Linux com glibc, ignore esta seção.

Variáveis de ambiente opcionais: `DATABASE_PATH`, `MODEL_PATH`, `SECRET_KEY`, `CORS_ORIGINS`
(CORS padrão restrito a `http://localhost:3000`).

## API Endpoints

### Predictions (`/api/predictions`)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/predictions` | Valida as 23 features, prevê e persiste (201; 400 em violação de contrato) |
| GET | `/api/predictions` | Histórico de previsões, mais recentes primeiro (200) |
| GET | `/api/predictions/<id>` | Detalhe de um registro (200; 404 se ausente) |
| DELETE | `/api/predictions/<id>` | Remove um registro (200; 404 se ausente) |

### Model (`/api/model/info`)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/model/info` | Metadados: nome, versão, sklearn, thresholds e métricas do holdout (200) |

Todas as rotas com schema de request/response e status codes documentados em `/docs`.

## Arquitetura

```
routes.py (flask-restx) → ml_service.py (carga joblib, validação, predição)
                        → database.py (DAO sqlite3, consultas parametrizadas)
```

App factory em `app/__init__.py`: CORS, Swagger, schema do SQLite criado no startup e modelo
carregado uma única vez. Handlers de rota finos — lógica em `ml_service.py`/`database.py`.

## Testes — gate de desempenho (item 5 do enunciado)

```bash
pytest
```

Roda **offline** (dataset commitado em `data/UCI_Credit_Card.csv`; semente 42 reproduz o
holdout estratificado do notebook):

1. `test_model_loads` — o artefato carrega e prevê uma amostra conhecida com contrato de saída válido;
2. `test_performance_thresholds` — no holdout: `accuracy ≥ 0.80`, `f1_macro ≥ 0.66`,
   `f1_default ≥ 0.44`;
3. `test_feature_contract` — contagem/nome/tipo errados → 400 limpo;
4. `test_routes` — fumaça de todas as rotas, incluindo 400/404 e o Swagger.

**Racional dos thresholds:** o vencedor do notebook (DecisionTreeClassifier) obteve 0.8172 /
0.6759 / 0.4620 no holdout; os limites foram arredondados para baixo com margem de 0.02.
`f1_default` é a métrica robusta a desbalanceamento: 77,9% dos clientes adimplem, então
accuracy sozinha esconderia um modelo que nunca sinaliza inadimplentes.

**Fluxo de troca de modelo (objetivo do item 5):** substitua `model/modelo_mvp3.joblib` →
rode `pytest` → **só suba para produção se a suíte ficar verde**. Um modelo abaixo dos
requisitos derruba a suíte e bloqueia o deploy.

## Segurança

Ver [`SECURITY.md`](./SECURITY.md) (item 6 do enunciado): anonimização/LGPD, SQL
parametrizado, validação de entrada, CORS restrito, erros que não vazam internals e
integridade do modelo por versões pinadas.

## Vídeo

Roteiro de gravação (≤ 3 min): [`docs/VIDEO.md`](./docs/VIDEO.md).
Link do vídeo: _preencher após gravar_.