# Segurança — reflexão do item 6

Reflexão sobre a aplicação de práticas de desenvolvimento seguro neste
projeto,
com foco em (a) anonimização de dados e (b) práticas aplicadas neste
repositório.

## 1. Anonimização de dados (LGPD/GDPR)

O dataset escolhido (*Default of Credit Card Clients*, UCI 350) já nasce
**anonimizado por desenho do estudo original**: não há nome, documento,
endereço ou qualquer identificador direto. As 23 features são cadastrais
agregadas (limite de crédito, escolaridade, estado civil, idade em códigos) e
comportamentais (histórico de faturas e pagamentos). Ainda assim, aplicamos:

| Técnica | Onde | Por quê |
|---|---|---|
| **Remoção de identificador** | notebook: coluna `ID` descartada antes do treino (`df.drop(columns=["ID", ...])`) | ID sequencial não tem valor preditivo e viraria pseudo-identificador se vinculado a clientes |
| **Minimização de dados** | API aceita exatamente as 23 features do contrato; o SQLite guarda só o necessário para o histórico (timestamp, input, classe, probabilidade, versão) | guardar menos dados = menor superfície LGPD |
| **Generalização ordinal preservada** | `SEX`, `EDUCATION`, `MARRIAGE` já chegam codificados pelo estudo | evita reidentificação por valores brutos |

Moldura LGPD/GDPR: sem dado pessoal identificável, o dataset está fora do
escopo de tratamento de dados pessoais. Se a instituição o usasse com dados
reais, as técnicas adequadas por coluna seriam: hashing para identificadores
diretos, masking para nome/contato, generalização (faixas de idade/renda) para
quase-identificadores e remoção para campos sem uso analítico.

## 2. Práticas aplicadas neste repositório

- **SQL parametrizado** (`app/database.py`): todo statement usa placeholders
  `?` — injeção SQL estruturalmente impossível; nenhum dado do usuário é
  interpolado em string SQL.
- **Validação de entrada** (`app/ml_service.py` + `validate=True` em
  `app/routes.py`): o contrato de features (contagem, nomes, tipos numéricos
  finitos) é checado antes de prever; violações retornam **400** com mensagem
  útil, nunca stack trace.
- **CORS restrito** (`app/__init__.py`): apenas a origem do frontend
  (`http://localhost:3000`, configurável) — não é `*`.
- **Sem segredos no código** (`app/config.py`): nenhuma credencial
  versionada; `SECRET_KEY` e caminhos vêm de variáveis de ambiente.
- **Erros que não vazam internals** (`app/__init__.py`): o handler global
  loga o traceback no servidor e devolve 500 genérico; 404/400 trazem
  mensagens controladas.
- **Integridade do modelo**: artefato commitado com sha256 publicado
  (`cfc7e584…`, impresso na célula de exportação do notebook); versões de
  scikit-learn/numpy pinadas idênticas ao treinamento; gate `pytest` bloqueia
  deploy de modelo degradado.
- **Persistência mínima**: o SQLite guarda apenas o necessário para o
  histórico — nenhum dado pessoal.

## 3. Para produção

- **HTTPS** terminado em proxy reverso (certificado + HSTS).
- **Rate limiting** nas rotas de escrita (ex.: Flask-Limiter) contra abuso.
- Autenticação nas rotas de escrita se a API for exposta além da rede local.
- Backup/rotação do arquivo SQLite.
- Monitoramento de drift: retreinar/revalidar quando as métricas do gate
  caírem sobre dados recentes.