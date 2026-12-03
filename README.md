# Fake News Detection API — Back-end

Funciona em **Linux, macOS e Windows**. Quando o comando muda entre os sistemas, há uma versão para cada um. No Windows, use o **PowerShell**.

**Pré-requisitos:** Python 3.12 e Docker (no Windows, [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)).

| Arquivo | Quando usar |
|---|---|
| `requirements.txt` | Produção (é o que a imagem Docker instala) |
| `requirements-dev.txt` | Desenvolvimento (inclui `pytest` e `ruff`) |

## Desenvolvimento

### 1. Ambiente Python

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

- Ative o venv em **todo terminal novo**: o prompt passa a mostrar `(.venv)`.
- No Windows, se o PowerShell bloquear o `Activate.ps1`, rode uma vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- Se a pasta do projeto for renomeada ou movida, o `.venv` quebra. Apague a pasta `.venv` e repita os comandos.

### 2. Configuração

Linux/macOS: `cp .env.example .env` · Windows: `copy .env.example .env`

No `.env`, defina:
- `POSTGRES_PASSWORD`, usando a mesma senha dentro de `DATABASE_URL`;
- `ADMIN_API_KEY`, gerada com `python -c "import secrets; print(secrets.token_urlsafe(32))"`;
- `GOOGLE_FACT_CHECK_API_KEY` (opcional): no [Google Cloud Console](https://console.cloud.google.com/), crie um projeto, ative a "Fact Check Tools API" em *APIs e serviços → Biblioteca* e crie uma chave em *Credenciais*, restrita a essa API. É gratuita e não precisa de conta de faturamento.

### 3. Banco de dados

```bash
docker compose up -d db            # PostgreSQL em localhost:5432
alembic upgrade head               # cria/atualiza as tabelas
```

Para acessar o banco:

```bash
docker compose exec db psql -U fakenews -d fakenews
```

Em um cliente gráfico (DBeaver, pgAdmin), use `localhost:5432` com o usuário, a senha e o banco do `.env`.

### 4. Back-end

```bash
python -m app
```

Na primeira execução, a API baixa o modelo de inferência textual (~1,1 GB) para `.models/`. Para rodar sem ele, defina `NLI_ENABLED=false` no `.env`.

- API: http://localhost:8000/api/v1
- Documentação: http://localhost:8000/docs
- Status: http://localhost:8000/health

### 5. Front-end

O front-end fica em `frontend/` (React, Vite e Tailwind) e precisa do Node.js 22 ou mais novo. Com a API rodando, em outro terminal:

```bash
cd frontend
npm install
cp .env.example .env               # no Windows: copy .env.example .env
npm run dev                        # http://localhost:5173
```

- `VITE_API_URL` no `frontend/.env` aponta para a API (padrão `http://localhost:8000/api/v1`).
- A origem do front (`http://localhost:5173`) precisa estar em `CORS_ORIGINS` no `.env` do back-end.
- Outros comandos: `npm run build` (gera `frontend/dist`), `npm test`, `npm run lint` e `npm run typecheck`.

### 6. Testes

```bash
pytest                             # automatizados (sem banco e sem internet)
ruff check .                       # lint
pytest tests/services/test_claim_extraction_service.py -k dataset -s   # acerto da interpretação do texto
```

### 7. Avaliação e ajuste (usam a internet)

```bash
python -m training.evaluate_verification --split all                 # grava as buscas (sem data da notícia)
python -m training.evaluate_verification --split all --event-date    # grava as buscas (com a data do evento)
python -m training.evaluate_verification --offline                   # avalia só com as buscas gravadas
python -m training.tune_parameters                                   # procura os melhores parâmetros
```

Rode os dois primeiros comandos uma vez antes do `pytest`, para a trava de erros graves funcionar. O `tune_parameters` mostra as linhas para colocar no `.env`.

## Acesso às análises

Os textos enviados podem ter dados pessoais (uma mensagem de WhatsApp encaminhada, por exemplo), então:

| Rota | Acesso |
|---|---|
| `POST /api/v1/news-analyses` | Público (com limite de requisições) |
| `GET /api/v1/news-analyses/{id}` | Quem tem o link. O `id` é um identificador aleatório de 22 caracteres, devolvido no `POST` (campo `id` e header `Location`); o id numérico do banco não sai da API e não abre a análise |
| `GET /api/v1/news-analyses` (listagem) | Só administração, com o header `X-API-Key: <ADMIN_API_KEY>` |
| Todas as rotas de `/api/v1/news` | Só administração, com o mesmo header |

Sem `ADMIN_API_KEY` no `.env`, as rotas administrativas respondem `403`.

## Produção

### 1. Configuração

Crie o `.env` a partir do `.env.example` e ajuste:

| Variável | Valor em produção |
|---|---|
| `ENVIRONMENT` | `production` |
| `RELOAD` | `false` |
| `DOCS_ENABLED` | `false` |
| `CORS_ORIGINS` | Só o domínio real do front, ex.: `["https://meusite.com.br"]` |
| `POSTGRES_PASSWORD` | Senha forte (e igual à de `DATABASE_URL`) |
| `ADMIN_API_KEY` | Chave nova |
| `NLI_ENABLED` | `true` (exige ~1,5 GB de RAM livre) |
| `FORWARDED_IP_HOPS` | `1` no Cloud Run; `0` atrás de proxy próprio (aí use `TRUSTED_PROXIES`) |
| `TRUSTED_PROXIES` | IP do proxy reverso: `["127.0.0.1"]` sem Docker; com Docker, o gateway de `docker network inspect backend_default` (ex.: `172.18.0.1`). Nunca `*` |

### 2. Com Docker (recomendado)

```bash
docker compose --profile api up -d --build
```

O container aplica as migrações e sobe a API em `127.0.0.1:8000`. Para publicar, coloque um proxy reverso com HTTPS (Nginx, Caddy) na frente. Para atualizar depois de um `git pull`, rode o mesmo comando.

### 3. Sem Docker

Com o PostgreSQL disponível e o `DATABASE_URL` apontando para ele:

```bash
pip install -r requirements.txt
alembic upgrade head
python -m app
```

### 4. Google Cloud Run + Supabase (grátis para uso baixo)

A API roda no Cloud Run, em São Paulo, e o banco fica no Supabase. O modelo NLI vai dentro da imagem (o `Dockerfile` baixa no build), então o contêiner não baixa 1,1 GB a cada partida. Os comandos abaixo rodam na raiz do projeto, com o [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) instalado.

**Banco no Supabase**

1. Crie um projeto na região **South America (São Paulo)**, com senha forte.
2. Desligue a **Data API** nas configurações do projeto. A API do Fakely não usa, e com ela ligada as tabelas do schema `public` ficariam expostas por REST.
3. Em **Connect**, copie a URI do **Session pooler** (porta `5432`). A conexão direta só funciona por IPv6, e o Cloud Run sai por IPv4. Não use o *Transaction pooler* (`6543`): ele quebra os comandos preparados do psycopg.
4. Monte a `DATABASE_URL` trocando o começo para `postgresql+psycopg://` e acrescentando `?sslmode=require`:

   ```
   postgresql+psycopg://postgres.<projeto>:<senha>@aws-0-sa-east-1.pooler.supabase.com:5432/postgres?sslmode=require
   ```

O projeto grátis pausa depois de uma semana sem uso: antes de uma apresentação, abra o painel ou faça uma análise de teste.

**Projeto no Google Cloud**

1. Crie um projeto, ative o faturamento (exige cartão, mesmo dentro da cota grátis) e crie um **alerta de orçamento** em *Faturamento → Orçamentos e alertas*.
2. Configure o CLI e ative os serviços:

   ```bash
   gcloud init
   gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com
   ```

**Segredos no Secret Manager** (nunca em variável de ambiente comum nem no repositório):

```bash
printf '%s' 'postgresql+psycopg://...' | gcloud secrets create fakely-database-url --data-file=-
python -c "import secrets; print(secrets.token_urlsafe(32), end='')" | gcloud secrets create fakely-admin-key --data-file=-
```

Opcional, se tiver a chave da Google Fact Check: `printf '%s' 'SUA_CHAVE' | gcloud secrets create fakely-fact-check-key --data-file=-` e acrescente `,GOOGLE_FACT_CHECK_API_KEY=fakely-fact-check-key:latest` no `--set-secrets` abaixo.

Dê ao Cloud Run permissão de ler os segredos:

```bash
PROJECT_ID=$(gcloud config get-value project)
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role=roles/secretmanager.secretAccessor
```

**Deploy**

```bash
gcloud run deploy fakely-api \
  --source . \
  --region southamerica-east1 \
  --allow-unauthenticated \
  --cpu 2 --memory 4Gi --cpu-boost \
  --min-instances 0 --max-instances 1 \
  --timeout 120 \
  --set-env-vars '^@^ENVIRONMENT=production@DOCS_ENABLED=false@FORWARDED_IP_HOPS=1@CORS_ORIGINS=["http://localhost:5173"]' \
  --set-secrets 'DATABASE_URL=fakely-database-url:latest,ADMIN_API_KEY=fakely-admin-key:latest'
```

- O `--source .` envia o código (o `.gcloudignore` deixa de fora `.env`, `.models`, `frontend` e testes) e o Cloud Build monta a imagem. Na primeira vez ele pergunta se pode criar o repositório no Artifact Registry: responda `Y`.
- A cada partida o contêiner aplica as migrações (`alembic upgrade head`) no Supabase e sobe a API.
- `--max-instances 1` mantém o limite de análises por minuto valendo (ele é contado na memória da instância) e impede gasto inesperado.
- `FORWARDED_IP_HOPS=1` faz o limite por IP ler o endereço que o Cloud Run acrescenta no fim do `X-Forwarded-For`, e não o que o cliente pode forjar no começo.
- O `^@^` no início de `--set-env-vars` troca o separador para `@`, porque `CORS_ORIGINS` tem vírgulas.

No fim, o comando mostra a URL do serviço. Teste:

```bash
curl https://<url-do-servico>/health
```

Sem uso, o Cloud Run desliga a API. A primeira requisição depois disso demora mais (a API carrega o modelo de novo).

**Depois do deploy do front**, libere o domínio dele no CORS:

```bash
gcloud run services update fakely-api --region southamerica-east1 \
  --update-env-vars '^@^CORS_ORIGINS=["https://<seu-front>.vercel.app"]'
```

Para publicar uma nova versão do código, rode de novo o `gcloud run deploy`. Cada deploy guarda uma imagem de ~2 GB no Artifact Registry; apague as antigas em *Artifact Registry → cloud-run-source-deploy* para não pagar armazenamento.

## Problemas comuns

| Problema | Solução |
|---|---|
| `No module named 'pydantic'` ao rodar `alembic` | Ative o venv. Se não resolver, recrie o `.venv` |
| Windows: `python` abre a Microsoft Store ou não é encontrado | Instale o Python 3.12 de python.org marcando "Add to PATH", ou use `py -3.12` |
| Windows: `docker` não é reconhecido ou não conecta | Abra o Docker Desktop e espere ele iniciar |
| `/health` retorna 503 ou `connection refused` | Suba o banco: `docker compose up -d db` |
| `relation ... does not exist` ou `column ... does not exist` | `alembic upgrade head` |
| 503 "Muitas análises em andamento" | Tente de novo ou aumente `NLI_QUEUE_TIMEOUT_SECONDS` |
| Erro de CORS no front | Adicione a origem em `CORS_ORIGINS` e reinicie a API |
| 429 | Limite de análises por minuto (`RATE_LIMIT_CREATE`) |
| Cloud Run: `connection refused` ou `Network is unreachable` no banco | A `DATABASE_URL` usa a conexão direta do Supabase (IPv6). Use a do *Session pooler*, porta `5432` |
| Cloud Run: 429 para todo mundo ao mesmo tempo | Falta `FORWARDED_IP_HOPS=1`: sem ele, todas as requisições parecem vir do mesmo IP (o proxy do Google) |
| `Não foi possível carregar o modelo NLI` no log | Sem internet na primeira execução ou pouca RAM. A API continua, só com a comparação por palavras |
