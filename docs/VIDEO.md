# Roteiro de vídeo — MVP 3 (≤ 3 minutos)

> **O vídeo é gravado pelo aluno.** Este documento é apenas o roteiro:
> o que mostrar, em que ordem e o que falar em cada momento.
> Duração total alvo: **2 min 45 s** (limite do MVP: 3 min).

## Antes de gravar

1. Backend no ar: `flask --app "app:create_app()" run --port 5000` (repo `backend`).
2. Frontend no ar: `npm run dev` (repo `frontend`, com `.env.local` apontando para `http://localhost:5000`).
3. Navegador em `http://localhost:5000/docs` (Swagger) e uma aba em `http://localhost:3000`.
4. Zoom da UI em ~110% para os campos ficarem legíveis no vídeo.

## Bloco 1 — Propósito da aplicação (0:00 – 0:45)

| Tempo | Imagem | Fala (sugestão) |
| --- | --- | --- |
| 0:00–0:20 | Página inicial do frontend (formulário vazio) | "Este MVP prevê inadimplência de cartão de crédito: a partir de 23 características do cliente — limite, idade, histórico de pagamento e faturas — o modelo classifica o cliente como adimplente ou inadimplente." |
| 0:20–0:45 | Notebook aberto no Colab/GitHub (células de treinamento) | "O modelo foi treinado em um notebook com quatro algoritmos — KNN, árvore de decisão, Naive Bayes e SVM — comparados por validação cruzada. O vencedor, uma árvore de decisão em pipeline com scaler, foi exportado em joblib e é carregado pelo backend." |

## Bloco 2 — API no ar via Swagger (0:45 – 1:50)

| Tempo | Imagem | Fala (sugestão) |
| --- | --- | --- |
| 0:45–1:00 | Swagger UI em `/docs`, mostrando as 5 rotas | "A API Flask documenta cada rota: previsão, histórico, detalhe, exclusão e metadados do modelo." |
| 1:00–1:25 | `POST /api/predictions` → Try it out → corpo de exemplo → Execute → 201 | "Envio as 23 features via POST: a API valida o contrato, carrega o modelo uma única vez na inicialização e devolve a classe prevista com a probabilidade — e persiste o resultado no SQLite." |
| 1:25–1:40 | `GET /api/predictions` e `GET /api/predictions/{id}` → 200 | "O histórico fica disponível para listagem e consulta individual." |
| 1:40–1:50 | `GET /api/model/info` → 200 | "E esta rota expõe os metadados do modelo em produção, incluindo os limiares de desempenho do gate de qualidade." |

## Bloco 3 — Frontend ponta a ponta (1:50 – 2:45)

| Tempo | Imagem | Fala (sugestão) |
| --- | --- | --- |
| 1:50–2:10 | Frontend: botão "Preencher exemplo" → "Prever" → card de resultado | "No frontend, preencho o formulário — agora via POST `/api/predictions` — e o resultado aparece com a classe e a confiança: 83% de confiança para adimplente, por exemplo." |
| 2:10–2:25 | Navegar para "Histórico" (cards) | "O histórico carrega por GET `/api/predictions` e renderiza cada previsão como um card." |
| 2:25–2:40 | Clicar "Detalhes" (tabela das 23 features) → "Excluir registro" | "O detalhe consulta GET `/api/predictions/{id}` e mostra todas as features enviadas; o botão de exclusão dispara DELETE e o registro sai do histórico." |
| 2:40–2:45 | Rodapé com metadados do modelo | "E o rodapé mostra, via GET `/api/model/info`, qual modelo está servindo cada previsão." |

## Fecho (2:45 – 2:55, opcional se o tempo apertar)

Terminal do backend executando `pytest`: "Antes de servir este modelo, um gate automatizado de
desempenho verifica métricas mínimas no conjunto de teste — um modelo abaixo dos limiares
bloqueia o deploy."

## Dicas de gravação

- Fale em pt-BR; cortes secos entre blocos são bem-vindos.
- Se exceder 3 minutos, corte o bloco de fecho e encurte a parte do Swagger.
- Mostre o status code de cada requisição no Swagger (201/200) — é evidência de que a API funciona.