# MVP 3 — Backend (API Flask)

API REST que serve o modelo de classificação de **inadimplência de cartão de
crédito** exportado pelo notebook de treinamento (dataset *Default of Credit
Card Clients*, UCI 350), persiste o histórico de previsões em SQLite e
documenta todas as rotas com Swagger UI.

Parte do MVP 3 (PUC). Repositórios irmãos: `notebook` (treinamento/exportação)
e `frontend` (aplicação Next.js).

## Stack

- Flask 3 + flask-restx (Swagger UI) + flask-cors
- SQLite via stdlib `sqlite3` (consultas parametrizadas)
- Pipeline scikit-learn carregado de artefato joblib (única vez, no startup)
- pytest — gate de desempenho (item 5 do enunciado)

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

As versões em `requirements.txt` estão pinadas e **devem** coincidir com as do
notebook que gerou `model/modelo_mvp3.joblib` (scikit-learn 1.10.0, numpy
2.5.5, pandas 3.1.2, joblib 1.6.0 — Python 3.14): artefatos joblib são
sensíveis à versão do scikit-learn/numpy.

## Execução

```bash
flask --app "app:create_app()" run --port 5000
```

- Swagger UI: <http://localhost:5000/docs>
- CORS restrito a `http://localhost:3000` (configurável via `CORS_ORIGINS`).
- Variáveis de ambiente opcionais: `DATABASE_PATH`, `MODEL_PATH`, `SECRET_KEY`,
  `CORS_ORIGINS` (ver `app/config.py`).

## Rotas

| Rota | Método | Propósito |
|---|---|---|
| `/api/predictions` | POST | Valida as 23 features → prevê → persiste (201; 400 em contrato violado) |
| `/api/predictions` | GET | Histórico de previsões, mais recentes primeiro |
| `/api/predictions/<id>` | GET | Detalhe de uma previsão (404 se ausente) |
| `/api/predictions/<id>` | DELETE | Remove uma previsão (404 se ausente) |
| `/api/model/info` | GET | Metadados: nome, versão, sklearn, thresholds e métricas |

Todas documentadas com schema de request/response e status codes em `/docs`.

## Testes e gate de desempenho (item 5)

```bash
pytest
```

A suíte roda **offline** (dataset commitado em `data/UCI_Credit_Card.csv`;
semente fixa 42 reproduz o holdout estratificado do notebook) e cobre:

1. `test_model_loads` — o artefato carrega e prevê uma amostra conhecida com
   contrato de saída válido;
2. `test_performance_thresholds` — no holdout: `accuracy ≥ 0.80`,
   `f1_macro ≥ 0.66`, `f1_default ≥ 0.44`;
3. `test_feature_contract` — contagem/nome/tipo errados → 400 limpo;
4. `test_routes` — fumaça de todas as rotas, incluindo 400/404 e o Swagger.

**Racional dos thresholds:** o vencedor do notebook (DecisionTreeClassifier)
obteve no holdout accuracy 0.8172, f1_macro 0.6759 e f1_default 0.4620; os
thresholds foram arredondados para baixo com margem de segurança de 0.02 —
reprovam modelos claramente piores sem punir variação natural de retreino ou
de versão do sklearn. O F1 da classe inadimplente (`f1_default`) é a métrica
robusta a desbalanceamento: 77,9% dos clientes adimplem, então accuracy sozinha
esconderia um modelo que nunca sinaliza inadimplentes.

**Fluxo de troca de modelo (o objetivo do item 5):**

1. Substitua `model/modelo_mvp3.joblib` pelo novo artefato (mesmo sha256
   impresso na célula de exportação do notebook);
2. Rode `pytest`;
3. **Só suba para produção se a suíte ficar verde** — um modelo abaixo dos
   requisitos derruba a suíte e bloqueia o deploy.

## Segurança

Ver `SECURITY.md` (reflexão do item 6): anonimização/LGPD, SQL parametrizado,
validação de entrada, CORS restrito, erros que não vazam internals e
integridade do modelo por versões pinadas.

## Estrutura

```
backend/
├── app/
│   ├── __init__.py      # app factory (CORS, Swagger, DB, modelo, erro global)
│   ├── config.py        # configuração via variáveis de ambiente
│   ├── database.py      # DAO sqlite3 (consultas parametrizadas)
│   ├── ml_service.py    # carga do joblib, validação de features, predição
│   └── routes.py        # blueprints flask-restx (5 rotas + modelos Swagger)
├── model/modelo_mvp3.joblib        # artefato exportado pelo notebook
├── data/UCI_Credit_Card.csv        # snapshot offline para o pytest
├── tests/                          # gate de desempenho + fumaça de rotas
├── SECURITY.md
└── requirements.txt                # versões pinadas
```