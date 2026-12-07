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
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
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

Enquanto roda, a API lê a cada 30 minutos (`FEED_INDEX_REFRESH_MINUTES`) os feeds RSS da Agência Brasil, da Folha e do Poder360 e guarda título, link e data de cada notícia na tabela `feed_items`. A busca nesses veículos é feita nesse índice local. Os feeds trazem só as últimas notícias, então o índice começa vazio e cresce enquanto a API fica no ar. Para atualizar sem subir a API (primeira carga ou agendamento no sistema):

```bash
python -m app.refresh_feeds
```

Só entram feeds cujo robots.txt e termos de uso permitem a leitura por programas (conferidos em 07/12/2026). Ficaram de fora O Globo, g1, UOL, Metrópoles e Estadão (os termos proíbem robôs ou coleta automatizada), BBC (os termos proíbem extrair títulos do feed) e CNN Brasil (os termos proíbem reproduzir o conteúdo, mesmo em parte).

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
- `npm run tunnel` gera o build e o serve em http://localhost:4173, repassando `/api` para a API (veja abaixo).

#### Apresentação: acesso pelo celular com Cloudflare Tunnel

O público abre o sistema rodando no seu computador por um QR code, de qualquer rede (inclusive 4G). O túnel rápido do Cloudflare é gratuito e não precisa de conta.

Os comandos rodam a partir da pasta do projeto (`Backend-Fakely`). Onde Linux e Windows diferem, há um bloco para cada um; no Windows, use o PowerShell.

**1. Instalar as ferramentas (só uma vez)**

Linux (Ubuntu/Debian):

```bash
curl -L -o /tmp/cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i /tmp/cloudflared.deb
sudo apt install qrencode
```

Windows (PowerShell; feche e abra o terminal depois, para o `cloudflared` entrar no PATH):

```powershell
winget install --id Cloudflare.cloudflared
.venv\Scripts\Activate.ps1
python -m pip  install "qrcode[pil]"
```

No Windows, o QR code é gerado pelo pacote Python `qrcode` (o `qrencode` não tem instalador oficial). Outros sistemas: [instruções do cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/).

**2. Ajustar o `.env` do back-end**

```
HOST=127.0.0.1
FORWARDED_IP_HOPS=2
RATE_LIMIT_CREATE=120/minute
ANALYSIS_CACHE_TTL_SECONDS=14400
ANALYSIS_CACHE_PARTIAL_TTL_SECONDS=300
```

- `FORWARDED_IP_HOPS=2`: o Cloudflare e o `vite preview` acrescentam o IP de quem chamou no `X-Forwarded-For`. Sem isso, a plateia inteira divide o mesmo limite de análises por minuto.
- `RATE_LIMIT_CREATE` maior: quem está no mesmo Wi-Fi sai pelo mesmo IP público e divide o limite, inclusive para os exemplos que vêm do cache. A proteção da CPU fica com o limite de análises simultâneas (abaixo).
- `HOST=127.0.0.1`: com `FORWARDED_IP_HOPS=2`, um acesso direto pela rede local poderia forjar o IP do limite.
- `ANALYSIS_CACHE_TTL_SECONDS=14400`: a mesma análise fica 4 h no cache e responde em menos de 1 s.
- `ANALYSIS_CACHE_PARTIAL_TTL_SECONDS=300`: resultado com algum site fora do ar (ou que estourou o tempo sob carga) também fica no cache, por 5 min (por padrão não fica, e cada clique refaria a análise).

Com muita gente ao mesmo tempo, a API calcula no máximo `ANALYSIS_MAX_CONCURRENT` análises novas (3) e as outras esperam uma vaga por até `ANALYSIS_QUEUE_TIMEOUT_SECONDS` (10 s). Depois disso, a pessoa vê "Muita gente analisando agora. Tente de novo em alguns segundos." em vez de uma tela parada. Pedidos com o mesmo texto ao mesmo tempo viram uma análise só (quem espera desiste com a mesma mensagem depois de `ANALYSIS_WAIT_TIMEOUT_SECONDS`, 45 s), e o que já está no cache sai na hora, mesmo com as vagas ocupadas.

**3. Terminal 1: banco e API**

Linux:

```bash
source .venv/bin/activate
docker compose up -d db
alembic upgrade head
python -m app
```

Windows (com o Docker Desktop aberto):

```powershell
.venv\Scripts\Activate.ps1
docker compose up -d db
alembic upgrade head
python -m app
```

Espere aparecer `Application startup complete`.

**4. Terminal 2: front-end** (igual nos dois sistemas)

```bash
cd frontend
npm run tunnel
```

Gera o build e o serve em http://127.0.0.1:4173, repassando `/api` para a API.

**5. Terminal 3: túnel** (igual nos dois sistemas)

```bash
cloudflared tunnel --url http://localhost:4173
```

Depois de alguns segundos ele mostra um endereço `https://<nome>.trycloudflare.com`. Avisos sobre `ping_group_range`, `ICMP proxy` e `receive buffer size` podem ser ignorados.

**6. Terminal 4: QR code**

Troque `SEU-LINK` pelo endereço mostrado no passo 5. A imagem vai para `docs/apresentacao/qrcode-fakely.png`, pronta para o slide.

Linux:

```bash
mkdir -p docs/apresentacao
qrencode -s 20 -m 4 -o docs/apresentacao/qrcode-fakely.png "https://SEU-LINK.trycloudflare.com"
```

Para conferir direto no terminal (o celular lê da tela): `qrencode -t ANSIUTF8 "https://SEU-LINK.trycloudflare.com"`. Para imprimir grande (banner, cartaz), gere também o vetorial: troque o final do arquivo para `.svg` e acrescente `-t SVG`.

Windows:

```powershell
.venv\Scripts\Activate.ps1
New-Item -ItemType Directory -Force docs\apresentacao | Out-Null
python -c "import qrcode; qrcode.make('https://SEU-LINK.trycloudflare.com', box_size=20, border=4).save('docs/apresentacao/qrcode-fakely.png')"
```

**7. Testar antes de apresentar**

1. Pré-aqueça os exemplos: abra o link e clique em cada botão de "Teste um exemplo" (os textos ficam em `frontend/src/features/analysis/data/examples.ts`). A primeira vez leva alguns segundos; depois, quem clicar recebe o resultado na hora. Se um exemplo voltar com algum site fora do ar, ele fica só 5 min no cache: clique de novo pouco antes de mostrar o QR code.
2. No celular, desligue o Wi-Fi, abra o link pelo 4G e faça uma análise. A primeira demora mais (carrega o modelo NLI).
3. Opcional, conferir o limite por IP: o comando abaixo envia 121 análises e deve terminar em `429`. Depois disso, o celular pelo 4G precisa continuar conseguindo analisar; se também for bloqueado, o túnel está acrescentando outro IP no caminho e `FORWARDED_IP_HOPS` precisa de ajuste.

   Linux:

   ```bash
   for i in $(seq 1 121); do curl -s -o /dev/null -w "%{http_code} " -X POST -H "Content-Type: application/json" -d '{"text":"teste de limite de requisicoes do sistema"}' https://SEU-LINK.trycloudflare.com/api/v1/news-analyses; done; echo
   ```

   Windows:

   ```powershell
   1..121 | ForEach-Object { try { (Invoke-WebRequest -UseBasicParsing -Method Post -ContentType "application/json" -Body '{"text":"teste de limite de requisicoes do sistema"}' -Uri "https://SEU-LINK.trycloudflare.com/api/v1/news-analyses").StatusCode } catch { [int]$_.Exception.Response.StatusCode } }
   ```

**8. Encerrar**

`Ctrl+C` nos terminais 3, 2 e 1, nessa ordem, e depois (nos dois sistemas):

```bash
docker compose stop db
```

Depois da apresentação, volte `FORWARDED_IP_HOPS=0`, o `RATE_LIMIT_CREATE` e o `ANALYSIS_CACHE_TTL_SECONDS` originais e `ANALYSIS_CACHE_PARTIAL_TTL_SECONDS=0` no `.env`.

**Observações**

- O endereço muda toda vez que o `cloudflared` reinicia: gere o QR code no dia, com o túnel já aberto. Por isso `docs/apresentacao/` fica fora do Git.
- Só `/api` chega à API; `/docs` e `/health` continuam acessíveis só na sua máquina. O `vite preview` só aceita o host `*.trycloudflare.com` (e `localhost`).
- O túnel rápido aceita até 200 requisições simultâneas e não tem garantia de disponibilidade.
- O modelo roda na CPU, uma inferência por vez: com muita gente ao mesmo tempo, as análises novas entram em fila (veja o passo 2). Incentive a plateia a começar pelos exemplos.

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
