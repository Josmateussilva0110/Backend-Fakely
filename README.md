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
- `npm run build:demo` gera `frontend/dist-demo`: o mesmo site com quatro análises reais gravadas, sem API, para publicar como página estática (rotas depois do `#` e um aviso de demonstração no topo). As análises ficam em `frontend/src/demo/fixtures/`.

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
