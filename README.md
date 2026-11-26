# Fake News Detection API — Back-end

API em FastAPI que recebe uma notícia (texto, título e/ou URL), identifica a afirmação principal, busca evidências em agências de checagem e veículos jornalísticos e devolve:
- a classificação (`likely_true`, `likely_false` ou `inconclusive`);
- a justificativa, as evidências com links e as limitações;
- a intenção do texto (`intent`): o que o usuário quer com ele.

| Intenção | Exemplo | O que a API faz |
|---|---|---|
| `claim` | "O STF condenou Bolsonaro" | Verifica a afirmação |
| `yes_no_question` | "É verdade que vão taxar o Pix?" | Verifica a afirmação da pergunta |
| `open_question` | "Quem ganhou a eleição de 2022?" | Não busca: explica que verifica afirmações e sugere como reescrever |
| `opinion` | "Acho que o Ancelotti vai fracassar" | Não busca: opinião não é fato verificável |
| `prediction` | "O dólar vai passar de 10 reais" | Verifica mesmo assim (boatos sobre o futuro são checados); sem evidência, avisa que é algo que ainda aconteceria |
| `multiple_claims` | "A vacina tem chip, o 5G espalha o vírus e..." | Verifica a principal e avisa que há outras |

> Sem evidências suficientes, o resultado é **inconclusivo**, nunca "falso".

Padrões de código: [`.claude/skills/backend/SKILL.md`](.claude/skills/backend/SKILL.md).

## Como executar

Funciona em **Linux, macOS e Windows**. Quando o comando muda entre os sistemas, há uma versão para cada um. No Windows, use o **PowerShell**.

**Pré-requisitos:** Python 3.12 e Docker (no Windows, [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)).

As dependências ficam em dois arquivos:

| Arquivo | Conteúdo | Quando usar |
|---|---|---|
| `requirements.txt` | Só o necessário para a API rodar | Produção (é o que a imagem Docker instala) |
| `requirements-dev.txt` | Tudo do `requirements.txt` + `pytest` e `ruff` | Desenvolvimento |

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
- `GOOGLE_FACT_CHECK_API_KEY` (opcional), para consultar as checagens da Google Fact Check Tools API. A API é gratuita e não precisa de conta de faturamento: no [Google Cloud Console](https://console.cloud.google.com/), crie um projeto, ative a "Fact Check Tools API" em *APIs e serviços → Biblioteca* e crie uma chave em *Credenciais*, restrita a essa API. Sem a chave, o provedor fica desativado.

O `.env.example` já vem pronto para desenvolvimento: `RELOAD=true` (reinicia a API ao salvar um arquivo) e `DOCS_ENABLED=true` (libera o `/docs`).

### 3. Banco de dados

Os comandos abaixo são iguais nos dois sistemas:

```bash
docker compose up -d db            # PostgreSQL em localhost:5432
alembic upgrade head               # cria/atualiza as tabelas
```

Para acessar o banco:

```bash
docker compose exec db psql -U fakenews -d fakenews
```

Em um cliente gráfico (DBeaver, pgAdmin), use `localhost:5432` com o usuário, a senha e o banco do `.env`.

Tabelas: `news` (notícias), `news_analyses` (resultados) e `evidences` (fontes consultadas).

### 4. Back-end

```bash
python -m app
```

Na **primeira execução**, a API baixa o modelo de inferência textual (~1,1 GB) para a pasta `.models/`. Depois disso, ele só é carregado do disco (alguns segundos). Para rodar sem o modelo, defina `NLI_ENABLED=false` no `.env`.

O modelo de classe gramatical do spaCy (`pt_core_news_sm`, ~15 MB), usado para escolher as palavras-chave da busca, já vem no `pip install` e carrega em menos de 1 segundo. Para desligar, defina `POS_TAGGER_ENABLED=false`.

- API: http://localhost:8000/api/v1
- Documentação: http://localhost:8000/docs
- Status: http://localhost:8000/health

### 5. Front-end

**Página de teste:** com a API rodando, abra outro terminal (com o venv ativo) e execute:

```bash
python scripts/playground.py       # http://localhost:5173
```

**Projeto React:** use a URL base `http://localhost:8000/api/v1`. A origem do front precisa estar em `CORS_ORIGINS` no `.env`.

### 6. Testes

```bash
pytest                             # automatizados (sem banco e sem internet)
ruff check .                       # lint (imports sem uso, ordem, estilo)
```

**Interpretação do texto do usuário:** 250 casos com fatos reais e boatos que circularam (mensagens de WhatsApp, perguntas, textos em maiúsculas, opiniões, previsões, perguntas abertas e mensagens com várias afirmações), em `tests/data/claim_extraction_cases.json`. Mostra quanto a afirmação e as palavras-chave da busca acertam em cada categoria:

```bash
pytest tests/services/test_claim_extraction_service.py -k dataset -s
```

O teste falha, listando os erros caso a caso, se o resultado ficar abaixo do piso definido em `tests/services/test_claim_extraction_service.py`. Ao melhorar a interpretação, suba esse piso.

**Treinamento, validação e teste:** cada caso tem o campo `split` e o campo `intent` (o que o usuário quer: verificar uma afirmação, pergunta de sim ou não, pergunta aberta, várias afirmações, previsão ou opinião). Os grupos:

| Grupo | Casos | Para quê | O que aparece nos relatórios |
|---|---|---|---|
| `train` | ~140 | ajustar regras e parâmetros | totais e erros caso a caso |
| `validation` | ~60 | confirmar que a melhora é real | só os totais |
| `test` | ~50 | medir ao fechar uma versão | só os totais, e só quando pedido |

Se a validação ficar bem abaixo do treinamento, as regras estão feitas sob medida. Caso novo entra como `train`; nunca mude um caso de `validation` ou `test` para `train` depois de ver o erro dele.

**Avaliação completa:** passa os mesmos casos pela verificação inteira (frase, busca, evidências e decisão) e compara a classificação final com a veracidade conhecida. Mostra o acerto por categoria, os erros graves (fato marcado como falso ou boato como verdadeiro) e em que etapa cada erro aconteceu. Usa a internet, por isso fica fora do `pytest`:

```bash
python -m training.evaluate_verification                 # como o usuário usa (sem data da notícia)
python -m training.evaluate_verification --event-date    # com a data do evento como data da notícia
python -m training.evaluate_verification --offline       # só com as buscas já gravadas
```

As respostas das buscas ficam gravadas em `training/cache/search_results.json` e as notas do modelo de inferência textual em `training/cache/entailment_scores.json`. As duas são reaproveitadas: a medição é repetível, só buscas novas vão à internet e o modelo só é carregado quando aparece uma comparação nova. O cache fica **fora do Git** (`.gitignore`): ele guarda títulos e trechos de matérias de terceiros, que não podem ser redistribuídos. Cada pessoa gera o seu rodando a avaliação com internet (`--split all`, com e sem `--event-date`). Sem o cache, a trava dos erros graves (`tests/training/test_serious_errors.py`) é pulada com um aviso. Com tudo gravado, a avaliação dos 250 casos leva poucos segundos. As notas gravadas valem só para a mesma versão do modelo; ao trocar de versão, elas são descartadas e recalculadas.

**Busca de parâmetros:** testa combinações dos limiares de evidência e de decisão (nota mínima do modelo, semelhança mínima, janela de data, número de fontes) e guarda sempre a melhor:

```bash
python -m training.tune_parameters                 # sem internet
python -m training.tune_parameters --with-search   # inclui o número de palavras-chave (faz buscas novas)
```

Uma combinação só substitui a melhor se não tiver nenhum erro grave, acertar mais no treinamento e não acertar menos na validação. A melhor fica em `training/tuning/best_params.json` e cada tentativa em `training/tuning/history.jsonl`; a busca seguinte parte da melhor guardada (use `--from-settings` para partir do `.env`). A API não muda sozinha: o script mostra as linhas para colocar no `.env`. Por padrão a avaliação roda só o treinamento; use `--split validation` ou `--split test` para conferir (só os totais aparecem) ou `--split all` para todos. Use `--refresh` para buscar tudo de novo, e `--category` e `--limit` para rodar só parte dos casos.

Para testar requisição por requisição, use a documentação interativa em http://localhost:8000/docs.

## Produção

### 1. Configuração

Crie o `.env` a partir do `.env.example` e ajuste:

| Variável | Valor em produção |
|---|---|
| `ENVIRONMENT` | `production` |
| `RELOAD` | `false` |
| `DOCS_ENABLED` | `false` (não expõe `/docs` nem `/openapi.json`) |
| `CORS_ORIGINS` | Só o domínio real do front, ex.: `["https://meusite.com.br"]` |
| `POSTGRES_PASSWORD` | Senha forte, diferente da de desenvolvimento (e igual à de `DATABASE_URL`) |
| `ADMIN_API_KEY` | Chave nova, gerada com o comando do passo 2 de desenvolvimento |
| `NLI_ENABLED` | `true` (exige ~1,5 GB de RAM livre para o modelo) |
| `TRUSTED_PROXIES` | IP(s) do proxy reverso, ex.: `["127.0.0.1"]`. Com Docker, o gateway da rede (veja abaixo) |

Nunca versione o `.env` (ele já está no `.gitignore`).

### 2. Execução com Docker (recomendado)

```bash
docker compose --profile api up -d --build
```

- A imagem instala só o `requirements.txt` (sem `pytest` e `ruff`) e roda sem usuário root.
- Ao iniciar, o container aplica as migrações (`alembic upgrade head`) e depois sobe a API.
- O modelo NLI é baixado na primeira inicialização e fica no volume `models`; os próximos builds não baixam de novo.
- A API fica em `127.0.0.1:8000`, acessível só pela própria máquina. Para publicar, coloque um proxy reverso com HTTPS (Nginx, Caddy) na frente.

Para atualizar depois de um `git pull`, rode o mesmo comando: ele reconstrói a imagem e aplica as migrações novas.

### 3. Execução sem Docker

Com o PostgreSQL já disponível e o `DATABASE_URL` apontando para ele:

```bash
pip install -r requirements.txt    # só as dependências de produção
alembic upgrade head
python -m app
```

### Observações

- **Proxy reverso:** sem `TRUSTED_PROXIES`, a API vê o IP do proxy, e o limite por minuto passa a valer para todos os usuários juntos. Cadastre o IP de quem chega na API: `127.0.0.1` sem Docker; com Docker, o gateway da rede, que aparece em `docker network inspect backend_default` (ex.: `172.18.0.1`). Nunca use `*`: qualquer cliente poderia forjar o IP e fugir do limite.
- O limite de análises por minuto (`RATE_LIMIT_CREATE`) fica na memória do processo (`RATE_LIMIT_STORAGE_URI=memory://`). Ele zera quando a API reinicia e não é compartilhado entre várias instâncias.
- **Análises simultâneas:** o modelo atende uma análise por vez (`NLI_MAX_CONCURRENT=1`), porque já usa todos os núcleos. As outras esperam na fila; depois de `NLI_QUEUE_TIMEOUT_SECONDS`, a API responde `503` e o cliente pode tentar de novo.

## Endpoints (`/api/v1`)

| Método | Rota | Descrição |
|---|---|---|
| POST | `/news-analyses` | Analisa uma notícia: `text` e/ou `url` (obrigatório um dos dois), `title`, `source`, `published_at` |
| GET | `/news-analyses` | Lista análises (`page`, `page_size`, `classification`, `verification_status`, `order_by`) |
| GET | `/news-analyses/{id}` | Relatório completo |
| GET | `/news` · `/news/{id}` | Notícias |
| GET · POST | `/news/{id}/analyses` | Histórico da notícia · reanalisar |
| PATCH · DELETE | `/news/{id}` | Editar · remover (exige o cabeçalho `X-API-Key`) |

Os erros seguem o formato `{"detail": "...", "errors": [{"field": "...", "message": "..."}]}`.

A análise (`GET /news-analyses/{id}`) vem agrupada por finalidade:

| Bloco | Conteúdo |
|---|---|
| `result` | Classificação, nível de confiança, justificativa e quantas fontes independentes sustentam ou contradizem |
| `evidences` | Só as publicações que decidem, em dois grupos: `supporting` e `contradicting`. Cada uma traz `scores` (relevância e implicação) para auditoria. As que não confirmam nem contradizem ficam gravadas no banco, mas não vêm na resposta |
| `warnings` | Limitações, sinais de estilo e avaliação do site de origem |
| `verification` | Status da busca, sites consultados e com falha, palavras-chave e versão das regras |

Na listagem, cada item traz só `id`, `analyzed_at`, `news`, `claim` e o resumo de `result`.

## Como a classificação é decidida

| Situação | Resultado |
|---|---|
| Fontes confiáveis contradizem a afirmação | `likely_false` |
| Fontes confiáveis sustentam a afirmação | `likely_true` |
| Fontes divergem, nenhuma evidência, fontes fora do ar ou texto curto | `inconclusive` |

- **Fontes consultadas:** Boatos.org (checagem); Folha de S.Paulo e Veja (jornalismo); e, com `GOOGLE_FACT_CHECK_API_KEY`, a [Google Fact Check Tools API](https://developers.google.com/fact-check/tools/api), API oficial que reúne as checagens que as agências publicam com a marcação ClaimReview (Aos Fatos, Agência Lupa, AFP Checamos, Estadão Verifica e outras). Dela vêm a alegação julgada, a classificação da agência ("Falso", "Enganoso") e o link para a checagem, sempre creditada à agência. A lista fica em `app/data/verification_sources.json`. Só entram sites cujos `robots.txt` e termos de uso não proíbem a busca por programas. Ficam de fora até haver autorização: CNN Brasil e Projeto Comprova (o `robots.txt` veda a API de busca, `/wp-json/`) e Agência Lupa e Exame (os termos de uso proíbem coleta automatizada). Folha, Veja e Boatos.org reservam os direitos sobre o conteúdo; o sistema mostra só título, trecho curto e link para a matéria.
- **O que conta:** só evidências relevantes, de fontes cadastradas em `app/data/source_registry.json` e independentes entre si.
- **Quando uma reportagem sustenta:** um modelo local de inferência textual ([mDeBERTa multilíngue](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7), licença MIT) estima se a manchete implica a afirmação, mesmo com outras palavras ("anunciado como piloto da Haas na F1" × "contratado para a Fórmula 1"). A manchete também precisa citar os nomes próprios da afirmação, e não pode desmentir o fato ("nega", "descarta").
- **Data:** uma reportagem só sustenta se foi publicada até `EVIDENCE_SUPPORT_WINDOW_DAYS` (60) dias da data da notícia, ou da análise quando a notícia não tem data. Assim, a passagem anterior de um técnico não confirma que ele é "o novo técnico". As mais distantes aparecem como contexto.
- **Quando contradiz:** só pelo veredito das agências de checagem ("é falso que...", "foi gerada por IA", "fora de contexto"). Nas checagens da Google Fact Check, o veredito é a classificação da agência, desde que ela esteja cadastrada como agência de checagem e a classificação seja exatamente uma das listadas em `rating_patterns` (classificações como "Verdadeiro, mas..." ou "Sem contexto" não decidem). A alegação julgada também precisa citar ao menos `VERDICT_MIN_CLAIM_COVERAGE` (70%) das palavras da afirmação: "STF liberou a maconha" (falso) não desmente "O STF liberou o porte de maconha para uso pessoal". Manchete em forma de pergunta não conta como veredito. O veredito vale sem limite de data, porque boatos antigos voltam a circular. O modelo nunca conclui que algo é falso.
- **Nível de confiança** (não é probabilidade):

  | Nível | Regra |
  |---|---|
  | Alta | Ao menos `CONFIDENCE_HIGH_MIN_SOURCES` (2) fontes independentes concordam, nenhuma discorda e todos os sites responderam |
  | Média | Só 1 fonte independente, ou algum site não respondeu |
  | Baixa | Resultado inconclusivo |
- **O que não decide:** o estilo do texto só gera alertas. Estar em um site conhecido não torna a notícia verdadeira.

## Problemas comuns

| Problema | Solução |
|---|---|
| `No module named 'pydantic'` ao rodar `alembic` | Ative o venv (passo 1). Se não resolver, recrie o `.venv`. |
| Windows: `python` abre a Microsoft Store ou não é encontrado | Instale o Python 3.12 de python.org marcando "Add to PATH", ou use `py -3.12` |
| Windows: `docker` não é reconhecido ou não conecta | Abra o Docker Desktop e espere ele iniciar |
| `/health` retorna 503 ou `connection refused` | Suba o banco: `docker compose up -d db` |
| `relation ... does not exist` ou `column ... does not exist` | `alembic upgrade head` |
| 503 "Muitas análises em andamento" | Fila do modelo cheia. Tente de novo ou aumente `NLI_QUEUE_TIMEOUT_SECONDS` |
| Erro de CORS no front | Adicione a origem em `CORS_ORIGINS` e reinicie a API |
| 429 | Limite de análises por minuto (`RATE_LIMIT_CREATE`) |
| `Não foi possível carregar o modelo NLI` no log | Sem internet na primeira execução ou pouca RAM. A API continua funcionando, só com a comparação por palavras |
