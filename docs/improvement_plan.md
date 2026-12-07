# Plano de melhoria: acertar mais sem decorar os dados

Criado em 27/11/2026. Atualize a tabela "Andamento" a cada fase concluída.

## Ponto de partida

Avaliação completa offline (`python -m training.evaluate_verification --offline --split <grupo>`), sem data da notícia:

| O que o caso é | Casos | Resposta certa | O sistema acertou |
|---|---|---|---|
| Notícia verdadeira | 154 | provavelmente verdadeira | 34 (22%) |
| Notícia falsa | 116 | provavelmente falsa | 13 (11%) |
| Opinião | 24 | inconclusivo | 24 (100%) |
| Previsão | 26 | inconclusivo | 26 (100%) |
| **Total** | **320** | | **97 (30%)** |

| Métrica | Sem data | Com a data do evento |
|---|---|---|
| Acerto nas notícias verificáveis (verdadeiras + falsas) | 47 de 270 (17%) | 58 de 270 (22%) |
| Cobertura (o sistema decide, não diz inconclusivo) | 48 (18%) | 59 (22%) |
| Precisão quando decide | 47 de 48 (98%) | 58 de 59 (98%) |
| Erros graves (verdadeira ↔ falsa) | 1 (grupo de teste) | 1 (grupo de teste) |

Ligação das evidências nos 489 pares rotulados (`python -m training.evidence_pairs`):

| Tipo | Recall | Precisão |
|---|---|---|
| Checagem | 9% (7 de 77) | 88% a 100% |
| Reportagem | 52% (34 de 66) | 77% |

### Onde os erros estão (primeira etapa que falha)

| Etapa | Treino | Validação | Teste |
|---|---|---|---|
| Busca não traz o resultado certo | 36% | 32% | 35% |
| Checagem não ligada à frase | 23% | 25% | 20% |
| Resultados sem relação | 10% | 16% | 20% |
| Frase errada | 10% | 11% | 15% |
| Reportagem fraca ou neutra | 9% | 11% | 5% |
| Reportagem fora da janela de data | 9% | 5% | 0% |

## Regras para não decorar os dados (valem para todas as fases)

1. **Nenhuma regra com termos de um caso.** Nada de pôr "Collor", "Faustão" ou "HAARP" em listas do `analysis_rules.json`. Toda mudança precisa ser um mecanismo geral da língua ou da busca.
2. **A validação decide e o teste só confirma.** Uma mudança só fica se melhorar a validação sem erro grave. O teste só é rodado ao fechar uma versão, e nunca se ajusta nada olhando para ele.
3. **Um conjunto novo, de fora do tempo.** Coletar de 50 a 80 casos de notícias posteriores ao conjunto atual (de dezembro de 2026 em diante), rotulados antes de rodar o sistema.
4. **Dados e modelos externos no lugar dos nossos.** Frequência de palavras de um corpus geral do português, modelos treinados em bases públicas (como o ASSIN2) e checagens de agências. Nada ajustado nos 320 casos.
5. **Diário de mudanças.** Para cada mudança, registrar o acerto no treino e na validação na tabela "Andamento". Se o treino sobe e a validação não, a mudança é revertida.

## Fase 0: medição (base) — concluída em 27/11/2026

- Métricas principais: **cobertura** (hoje 18%) e **precisão quando decide** (hoje 98%). Meta: subir a cobertura mantendo a precisão em 95% ou mais e zero erro grave.
  - Feito: o relatório da avaliação completa abre com a seção "Notícias verificáveis" (acerto, cobertura, precisão quando decide, erros graves), só com verdadeiras e falsas.
- Montar o conjunto fora do tempo da regra 3.
  - Feito: `tests/data/out_of_time_cases.json`, com 60 casos de outubro e novembro de 2026 (30 verdadeiros e 30 falsos), escritos no estilo do usuário e rotulados pela fonte antes de rodar o sistema. Rodar com `python -m training.evaluate_verification --split out_of_time`; como o teste, só mostra totais.
  - Fontes: verdadeiras da Agência Brasil (termos da EBC: reprodução com indicação da fonte, uso sem fins comerciais; robots.txt libera as matérias; o sistema **não** consulta essa fonte); falsas das checagens do Boatos.org (o sistema **consulta** essa fonte).

### Resultado no conjunto fora do tempo (27/11/2026)

| | Sem data | Com data |
|---|---|---|
| Acerto nas verificáveis | 27 de 60 (45%) | 27 de 60 (45%) |
| Verdadeiras certas | 9 de 30 (30%) | 9 de 30 (30%) |
| Falsas certas | 18 de 30 (60%) | 18 de 30 (60%) |
| Precisão quando decide | 27 de 27 (100%) | 27 de 27 (100%) |
| Erros graves | 0 | 0 |

Leitura:
- **O sistema não perdeu desempenho em fatos novos.** Ficou acima do conjunto principal (45% × 17%) e não teve nenhum erro grave. Isso indica que as regras não ficaram presas aos 320 casos.
- **O número das falsas está inflado por viés de seleção:** os boatos vieram do Boatos.org, que o sistema consulta, então a checagem certa quase sempre existe na busca. O número que compara melhor com o conjunto principal é o das **verdadeiras: 30% × 22%**.
- Onde os 33 erros aconteceram: busca sem o resultado certo, 45%; checagem não ligada à frase, 27%; frase errada, 9%; reportagem fraca, 9%; resultados sem relação, 6%; evidências conflitantes, 3%.
- Melhoria futura: acrescentar boatos de agências que o sistema só alcança pela Google Fact Check (Aos Fatos, Lupa, Comprova), para reduzir o viés.

### Lote 2 do conjunto fora do tempo e medição sem a fonte de origem (02/12/2026)

Validação pequena (68 notícias verificáveis, cada caso vale 1,5 ponto) não separa mudança real de ruído. O conjunto fora do tempo passou de 60 para 120 casos, mais 12 distorções. Período: outubro e novembro de 2026 (decisão do usuário: dezembro só tinha 2 dias), com casos que não estavam em nenhum conjunto, escritos no estilo do usuário e rotulados pela fonte antes de rodar.

- **30 verdadeiras da Agência Brasil** (02/10 a 02/12), tiradas das listagens do site.
- **30 falsas pela API do Google Fact Check** (AFP Checamos, Comprova), não pelo Boatos.org. Aos Fatos ficou de fora (robots.txt bloqueia robôs de IA e os termos proíbem coleta automatizada); Estadão, UOL e g1 não puderam ser conferidos e não foram lidos diretamente.
- **12 distorções** (grupo `distortion`): fatos verdadeiros do lote com um dado trocado (número, nome, sentido). Não há checagem publicada, então o certo é inconclusivo; o grupo mede só erro grave.
- Cada caso tem `origin_source`, a fonte consultada pelo sistema de onde ele saiu (`boatos` no lote 1, `google_fact_check` no lote 2). Com `--without-origin`, a avaliação desliga essa fonte no caso, como se ela não existisse.

| Lote | Verdadeiras | Falsas | Falsas sem a fonte de origem | Erros graves |
|---|---|---|---|---|
| 1 (Boatos.org + Agência Brasil) | 11 de 30 | 18 de 30 | **1 de 30** | 0 |
| 2 (Google Fact Check + Agência Brasil) | 7 de 30 | 21 de 30 | **1 de 30** | 0 |

Com a data do evento, os números são os mesmos.

- **O acerto nas falsas é quase todo da fonte que publicou a checagem.** Sem ela, o sistema não acha o boato em outra fonte. O conjunto fora do tempo, como medido antes (47% a 50%), superestimava o sistema; o número sem viés nas falsas é ~3%.
- As verdadeiras do lote 2 (23%) ficam no nível do conjunto principal (~22% a 25%).
- **Distorções: 1 erro grave em 12.** "O surto de ebola no Congo já matou mais de 40 mil pessoas" saiu "provavelmente verdadeira", sustentada por "Surto de ebola deixa 65 mortos no Congo" (modelo 0,87). A trava de números só compara idade, pena, porcentagem, dinheiro e ano; **número de mortos não é medida**. Correção geral possível, mas, se feita a partir deste caso, o grupo de distorções deixa de ser independente para ela.

Comandos:
```bash
python -m training.evaluate_verification --split out_of_time --without-origin
python -m training.evaluate_verification --split distortion
```

### Mortos e casos na trava de números (02/12/2026, aguardando decisão)

Correção do erro grave achado nas distorções. "N mortos/mortes/óbitos", "matou N pessoas" e "N casos" viram medida; como a imprensa atualiza essas contagens ("mais de 4 mil mortes" e depois "5,3 mil mortos"), só conflitam quando um valor passa do dobro do outro.

| Grupo | Sem data: antes → depois | Com data: antes → depois | Erros graves |
|---|---|---|---|
| Treino | 39 → 39 | 53 → 53 | 0 → 0 |
| Validação | 16 → **15** | 17 → 17 | 0 → 0 |
| Fora do tempo (120 casos) | 57 → 57 | 57 → 57 | 0 → 0 |
| Distorções | — | — | **1 → 0** |
| Teste (só erros graves) | — | — | 1 → 1 |

- A validação sem data perde 1 caso, então pela regra 2 a mudança não ficaria. Ela é proteção contra erro grave, não ganho de acerto: a decisão de manter ficou com o usuário.
- O grupo de distorções deixa de ser independente para esta regra (o erro foi achado nele).
- Revisão de desempenho: sem risco novo. As regex novas seguem o padrão das antigas (custo quadrático só em entradas artificiais como "1.1.1..." com milhares de caracteres; afirmação e títulos são curtos).

## Fase 1: busca (cerca de 1/3 dos erros)

| Ação | Por que é geral |
|---|---|
| Escolher as palavras-chave pela raridade (IDF) calculada num corpus externo do português, e manter números ("50%", "27 anos") | Hoje entram palavras genéricas ("presidente", "estados", "comitê"); a raridade vem da língua, não dos casos |
| Fazer mais de uma consulta por fonte (nomes + verbo principal; substantivos da frase) | Já testado: a busca subiu de 71% para 75%, mas trouxe 1 erro grave. Reavaliar junto com as travas atuais |
| Lematizar ("morreu" → "morrer", "taxado" → "taxar") com o spaCy, que já está no projeto | Aproxima variações da mesma palavra em qualquer frase |
| Fontes para notícias verdadeiras: índice local do RSS da Agência Brasil (termos da EBC: republicação gratuita citando a fonte; uso comercial pede licença). Feito em 07/12/2026, com Folha e Poder360 (veja "Índice local dos feeds RSS"). **Wikipedia/Wikimedia: não usar (decisão de 30/11/2026)** | Só 22% das verdadeiras são reconhecidas |

**Meta:** o resultado certo vir na busca em 75% dos casos da validação (hoje 69%).

### Achados da fase 1 (em andamento)

- **Nos 46 casos de treino em que a busca falha, as palavras esperadas quase sempre já estão entre as escolhidas.** Por exemplo, as esperadas `papa, francisco, morre` estão dentro das escolhidas `papa, francisco, morre, vaticano`. O problema principal não é a escolha das palavras.
- **Causa provável: só 5 resultados por fonte** (`VERIFICATION_MAX_RESULTS=5`, valor da configuração inicial, nunca ajustado). Para "papa francisco morre vaticano", os 5 primeiros da Veja são sobre o conclave; a matéria da morte fica fora.
- Não rodar duas gravações ao mesmo tempo: cada uma regrava o arquivo de cache inteiro.

### 10 resultados por fonte + piso de relevância das reportagens — adotado em 30/11/2026

Buscas dos 320 casos gravadas de novo com 10 resultados (cerca de 30 minutos nas duas passagens). Acerto nas notícias verificáveis, **sem data**, e erros graves (treino / validação / teste):

| Combinação | Treino | Validação | Teste | Erros graves |
|---|---|---|---|---|
| A. 5 resultados, sem piso (antes) | 19% | 18% | 11% | 0 / 0 / 1 |
| B. 10 resultados, sem piso | 23% | 21% | 16% | **1** / 0 / 1 |
| C. 5 resultados, piso 0,3 | 16% | 16% | 9% | 0 / 0 / 0 |
| **D. 10 resultados, piso 0,3 (adotada)** | 18% | 19% | 11% | 0 / 0 / 1 |

Com a data do evento, a D fica em 29% / 19% / 13% (antes, 27% / 16% / 11%).

- **A B acerta mais, mas criou um erro grave:** "A partir de agora o governo vai taxar o Pix" (falso) saiu verdadeiro. A manchete da Folha "EUA decidem taxar produtos do Brasil em 25% após investigação comercial sobre Pix e etanol" recebeu 0,88 do modelo, com relevância de só 0,25. As reportagens podiam sustentar só pela nota do modelo, sem mínimo de palavras em comum (as checagens já tinham `verdict_min_relevance = 0,4`).
- **Piso novo `REPORT_MIN_RELEVANCE = 0,3`**, escolhido nos pares rotulados de treino (nunca na validação): precisão das reportagens de 77% para 84% (6 ligações erradas em vez de 10, com 31 certas em vez de 34).
- **A D é a única que melhora a validação sem erro grave novo.** Por isso foi a adotada (regra 2).
- **Custo:** cada análise passa 5,1 candidatos pelo modelo NLI, contra 3,4 antes (cerca de 50% a mais de inferências). As buscas continuam em paralelo.
- A busca achar o resultado certo foi de 63% para 69% no treino e de 56% para 62% no teste, mas caiu de 69% para 67% na validação.
- Versão das regras: `evidence-rules-6` (config, `.env` e `.env.example`).
- Conjunto fora do tempo (60 casos de 2026) com a configuração nova: **45%**, com 100% de precisão e nenhum erro grave, igual a antes. A mudança não piorou nada em fatos novos.

### Consulta extra por fonte — adotada em 30/11/2026

`VERIFICATION_EXTRA_QUERY_KEYWORDS=3`: além da consulta principal, cada site recebe uma consulta com a palavra principal e as 3 seguintes que não couberam. Antes estava desligada porque criava 1 erro grave na validação. Com o piso de relevância das reportagens, isso não acontece mais.

| Grupo | Sem data: antes → depois | Com data: antes → depois | Erros graves |
|---|---|---|---|
| Treino | 18% → **22%** | 29% → **31%** | 0 → 0 |
| Validação | 19% → **21%** | 19% → 19% | 0 → 0 |
| Teste | 11% → 11% | 13% → **16%** | 1 → 1 (o mesmo) |
| Fora do tempo (2026) | 45% → **47%** | 45% → **47%** | 0 → 0 |

- A busca achar o resultado certo: treino de 69% para 72%; teste de 62% para 67%; validação igual (67%).
- **Custo:** cada site pode fazer até 4 consultas em sequência. A busca da Folha demora 9 s em algumas combinações de palavras (contra 3 s numa consulta comum), acima do limite de 5 s por requisição. Nos 320 casos, isso aconteceu com 1 consulta (`uppercase-lula-sosia`); nesse caso a análise sai "parcial", sem a Folha. Essa resposta foi gravada uma vez com limite maior, só para o cache ficar completo e a trava de erros graves funcionar.
- Versão das regras: `evidence-rules-7` (config, `.env` e `.env.example`).

### Balanço da fase 1 (30/11/2026)

Meta: o resultado certo vir na busca em 75% dos casos da validação. **Não atingida:** ficou em 67%, contra 69% no início. Mesmo assim, o acerto nas verificáveis subiu em todos os grupos sem nenhum erro grave novo:

| Acerto nas verificáveis, sem data | Início | Fim da fase 1 |
|---|---|---|
| Treino | 19% | **22%** |
| Validação | 18% | **21%** |
| Teste | 11% | 11% |
| Fora do tempo (2026) | 45% | **47%** |

Ações da fase 1 que não foram feitas: palavras-chave por raridade (IDF) com corpus externo (os achados mostraram que a escolha das palavras não é o problema principal), lematização e índice do RSS da Agência Brasil. A Wikipedia foi descartada por decisão do usuário.

Onde os erros de treino estão agora: busca sem o resultado certo, 28% (era 36%); checagem não ligada à frase, 28%; reportagem fraca ou fora da janela, 22%; resultados sem relação, 9%; frase errada, 9%. **A ligação das checagens empatou com a busca como maior gargalo**, o que reforça a fase 3 (juiz local).

### Para retomar a fase 1 (concluído em 30/11/2026; mantido como referência)

Rodar uma gravação de cada vez, nesta ordem. Cada comando reaproveita o cache e busca só o que falta; para interromper sem perder nada, use Ctrl+C (o cache é salvo ao sair).

1. Terminar os casos de 2026 com a configuração adotada e medir o conjunto fora do tempo:
   ```bash
   python -m training.evaluate_verification --split out_of_time
   python -m training.evaluate_verification --split out_of_time --event-date
   ```
2. Testar a consulta extra por fonte (última ação da fase 1), sem mudar o `.env`:
   ```bash
   VERIFICATION_EXTRA_QUERY_KEYWORDS=3 python -m training.evaluate_verification --split all
   VERIFICATION_EXTRA_QUERY_KEYWORDS=3 python -m training.evaluate_verification --split all --event-date
   ```
   Depois comparar com `--offline` por grupo (treino, validação, teste), com e sem a variável, e só adotar se a validação melhorar sem erro grave novo.
3. Se algum teste de `test_serious_errors` reclamar de "busca sem gravação", rodar de novo a gravação do grupo indicado (sem `--offline`): ela completa só as buscas que falharam.

## Fase 2: reportagens com o mesmo sujeito e outro fato (precisão)

Nos pares rotulados, 10 reportagens sustentam de forma errada, como "STF condena **Eduardo** Bolsonaro a **1 ano**" × "STF condena Bolsonaro a **27 anos**".

- Aplicar às reportagens a comparação de números que hoje só vale para checagens.
- Quando a frase traz o nome completo do sujeito, exigir que a manchete não traga outro nome junto ("Eduardo").

**Meta:** precisão nas reportagens de 77% para 90% ou mais, medida nos pares.

### Resultado da fase 2 — concluída em 30/11/2026

Precisão das reportagens nos pares rotulados:

| Etapa | Ligadas certas | Ligadas erradas | Precisão |
|---|---|---|---|
| Início do plano | 34 | 10 | 77% |
| Piso de relevância 0,3 (feito na fase 1) | 31 | 6 | 84% |
| **+ pena de prisão e trava de números nas reportagens** | 31 | 5 | **86%** |

**Meta de 90% não atingida.**

O que foi feito:
- **Pena de prisão como medida** (`sentence`): "N ano(s) [e M meses] de prisão/reclusão/detenção". Antes só eram comparadas idade ("aos 96 anos"), porcentagem e dinheiro. "70 anos no trono" e "30 anos de debate" continuam ignorados: o teste antigo registrava que números sem unidade clara não dizem o que medem.
- **A trava de números passou a valer para reportagens** (antes só para checagens): idade, pena, porcentagem ou valor diferentes deixam a reportagem neutra.

O que não foi feito, e por quê:
- **Sujeito com outro nome junto ("Eduardo"):** não resolve o caso real. A frase "STF CONDENA BOLSONARO" traz só o sobrenome, e o sistema não tem como saber se é o Jair ou o Eduardo; exigir o mesmo nome barraria também "Jair Bolsonaro" sustentando "Bolsonaro". A pena (27 × 1 ano) resolve o caso.
- **Subir o limiar do modelo nas reportagens:** as 5 ligações erradas restantes têm notas de 0,55 a 0,99, misturadas com as certas ("Trump fica atrás de Kamala em Iowa" sustenta "Trump venceu Kamala"; "STF retoma julgamento sobre porte" sustenta "STF liberou o porte"). Nenhum limiar separa: é o limite do NLI, o mesmo das checagens.

Avaliação completa (acerto nas verificáveis):

| Grupo | Sem data: antes → depois | Com data: antes → depois | Erros graves |
|---|---|---|---|
| Treino | 22% → 21% | 31% → 30% | 0 → 0 |
| Validação | 21% → 21% | 19% → 19% | 0 → 0 |
| Teste | 11% → 11% | 16% → 16% | 1 → 1 |
| Fora do tempo (2026) | 47% → 47% | 47% → 47% | 0 → 0 |

O caso perdido no treino (`uppercase-bolsonaro-condenado`) era um **acerto por sorte**: "STF CONDENA BOLSONARO A 27 ANOS" saía verdadeiro por causa da matéria sobre Eduardo Bolsonaro condenado a 1 ano. Confirmar uma notícia com a prova errada é o que a fase quer evitar, então a perda é correta. Versão das regras: `evidence-rules-8`.

## Fase 3: ligação das checagens (cerca de 1/4 dos erros)

Nem o NLI (mDeBERTa e bge-m3) nem a similaridade semântica (MiniLM) distinguem "o mesmo boato" de "outro boato sobre o mesmo tema". Detalhes em "Já testado e descartado".

- **Juiz local:** um modelo de linguagem pequeno rodando na máquina, por exemplo o Qwen2.5-7B-Instruct via Ollama (licença Apache 2.0, gratuito). Ele seria chamado só para as checagens que passam pelas travas, com uma pergunta fechada: "a checagem desmente a mesma alegação? MESMA / OUTRA / SÓ UM DETALHE".
- **Antes de integrar, medir nos 489 pares.** Só entra se a precisão for de 95% ou mais. "Faustão furou fila" × "Faustão conseguiu o transplante" e "Bolsonaro inocentado" × "Bolsonaro inelegível" servem como trava.
- **Custo:** cerca de 5 a 8 GB de RAM e alguns segundos por checagem na CPU.

**Meta:** recall das checagens de 9% para 40% ou mais, sem nenhuma ligação errada nos pares de risco.

## Fase 4: frase e data

- **Várias afirmações** (hoje 14% de acerto da frase): separar e verificar cada uma, devolvendo a mais verificável.
- **Sem data:** estimar a data do fato pela data da evidência mais forte, em vez de usar a data da análise.

### Parte 1 (várias afirmações) — concluída em 30/11/2026

Os 18 casos com várias afirmações do conjunto são todos boatos falsos, e antes nenhum tinha o veredito certo. A detecção exige 3 ou mais partes (com 2, frases normais viravam alarme falso) e reconhece 9 dos 18; essa regra foi mantida.

Como ficou (`VerificationService.check_parts` e `IntentService.claims_to_verify`):
1. **A frase inteira é verificada primeiro**, como antes.
2. **Só se ela ficar inconclusiva**, as partes são verificadas na ordem (no máximo `MULTIPLE_CLAIMS_MAX_CHECKED = 3`). **A primeira parte desmentida decide**, e o resultado mostra essa parte. Uma parte confirmada nunca decide pelo texto todo.
3. **Parte sem sujeito recebe o da primeira**, só quando a concordância é segura: infinitivo só com auxiliar ("O PT **vai**" + "distribuir mamadeira…" vira "O PT vai distribuir mamadeira…"); verbo conjugado só se singular e plural combinarem ("colocaram um sósia" não recebe "O Lula"). Sem análise morfológica, por terminação (-ar/-er/-ir; -am/-em/-ão).

Por que a frase inteira vem antes: a detecção dá **12 alarmes falsos** em notícias verdadeiras ("Terremoto de magnitude 7,7 atinge Mianmar…", "A ponte que liga Tocantins e Maranhão desabou"). Verificar só os pedaços pioraria esses casos; com a frase inteira primeiro, eles mantêm o resultado de antes.

| Acerto nas verificáveis | Sem data: antes → depois | Com data: antes → depois | Erros graves |
|---|---|---|---|
| Treino | 21% → **23%** | 30% → **32%** | 0 → 0 |
| Validação | 21% → **24%** | 19% → **22%** | 0 → 0 |
| Teste | 11% → **18%** | 16% → **22%** | 1 → 1 (o mesmo) |
| Fora do tempo (2026) | 47% → 47% | 47% → 47% | 0 → 0 |

Só os textos com várias afirmações: acerto de 0% para 43% (treino), 50% (validação) e 29% (teste).

**Custo:** texto com várias afirmações e frase inteira inconclusiva faz até 4 verificações em sequência (frase + 3 partes), cada uma com sua busca, então pode levar várias vezes o tempo de uma análise comum. Nos demais textos, nada muda. Versão das regras: `evidence-rules-9`.

### Ano na frase (correção de 30/11/2026, a partir de um teste manual)

"Lula venceu as eleições de 2026 ?" saía inconclusiva, embora a busca trouxesse matérias certas ("os 13 estados em que Lula venceu Flávio no 2º turno"). O ano ficava na hipótese do modelo, e nenhuma manchete o cita: 0,001 com "de 2026" contra 0,95 sem o ano.

- **O ano sai da hipótese** ("de/em/no ano de 2026"), como já acontecia com datas completas. A data continua sendo conferida pela janela de publicação.
- **O ano virou medida na trava de números**, só com preposição ("de 2026", "em 2022", "desde", "até") ou dentro de data ("14/11/2026"); número solto ("pagar 2000") não conta. Frase e manchete com anos diferentes não se ligam.
- Resultado: verificáveis sem data, treino 23% → 24% e validação igual (24%); com data, validação 22% → 24%. Teste e 2026 iguais, nenhum erro grave novo. Nos pares, reportagens ligadas certas de 31 para 32, erradas iguais (5). O caso do teste manual passou a sair "provavelmente verdadeira". Versão `evidence-rules-10`.
- **Teste instável já existente (corrigido em 30/11/2026):** `test_create_returns_report_with_evidences` falhava conforme a ordem dos testes. A resposta do POST trazia a data de acesso com fuso ("Z"); a leitura do SQLite de teste, sem fuso. Correção: o tipo `UtcDateTime` (`app/schemas/common.py`) faz toda data da resposta sair em UTC (data sem fuso é tratada como UTC, que é como o sistema grava). Usado em `created_at`, `analyzed_at` e `accessed_at`. O teste novo `test_dates_are_utc_whether_read_from_memory_or_database` força a releitura do banco e falha sem a correção.

### Parte 2 (data estimada) — não feita

A avaliação com a data **real** do evento é o teto dessa ideia, e ela não melhora a validação (21% sem data × 19% com data) nem os casos de 2026 (47% × 47%). Uma data estimada seria pior que a real, então a mudança não passaria pela regra 2.

## Plano Fakely 2.0 (01/12/2026)

Roadmap em cinco etapas, uma de cada vez, cada uma medida no treino e confirmada na validação, sem erro grave novo. Restrição do projeto: **nada externo** (sem API de modelo de linguagem; fontes só com robots.txt **e** termos de uso permitindo).

| # | Etapa | Status |
|---|---|---|
| 1 | Instrumentação: motivo de cada candidato e latência por fonte | **concluída em 01/12/2026** |
| 2 | Correspondência: apelidos e siglas, cobertura parcial, rótulos das agências; uma trava por vez | em andamento |
| 3 | Busca progressiva: consultas alternativas e temporais só quando a principal não cobre a frase | testada e **descartada** em 02/12/2026 (só o treino subiu) |
| 4 | Texto informal: normalizar caixa (maiúsculas têm 0% de acerto) preservando o original | **caixa recuperada em 01/12/2026** |
| 5 | Fontes oficiais (gov.br, IBGE, STF, TSE), após conferir permissão; a decisão já cobre o resto do PDF | — |

### Etapa 1: instrumentação — concluída em 01/12/2026

- `EvidenceService.assess` devolve as evidências e, para **cada candidato**, o motivo: a trava que segurou o veredito (`names`, `fact_not_in_title`, `numbers`, `polarity`, `claim_coverage`), `verdict_weak_match`, `no_verdict`, `out_of_window`, `entailment_low`, `low_relevance`, `duplicate_url` etc. O motivo vem de `classify_stance`, o mesmo código que decide a posição (`detect_stance` passou a chamá-lo), então não há regra duplicada.
- `DecisionService.why_not_decisive` diz por que uma evidência que sustenta ou desmente não conta (republicação, fonte não cadastrada, pouca força).
- `SearchOutcome.timings`: tempo e situação (ok, erro, tempo esgotado) de cada site, com uma linha de log por busca. Na avaliação, a latência só aparece para buscas feitas na hora (as gravadas não têm tempo de rede).
- Relatório da avaliação: seções "Resultados da busca: o que aconteceu com cada um" e "Por fonte" (agregadas, valem para validação e teste). `--trace arquivo.jsonl` grava cada candidato de cada caso, **só no treino**.
- Nenhum resultado mudou: as seções antigas da avaliação ficaram idênticas no treino, validação, treino com data e casos de 2026.

**Achados no treino (candidatos das notícias verificáveis):**

| Motivo | Em verdadeiras | Em falsas |
|---|---|---|
| Veredito com pouca semelhança (relevância/modelo abaixo do mínimo) | 7 | **27** |
| Trava de nomes | 22 | 21 |
| Checagem sem veredito reconhecido | 22 | 22 |
| Sustenta ou desmente, mas é republicação (não conta) | 13 | 5 |
| Reportagem fora da janela de data | 71 | 8 |

- **Próximo alvo da etapa 2:** "veredito com pouca semelhança" aparece quase só nas falsas (27 × 7), então é a trava com menos risco de erro grave para trabalhar. A trava de nomes é simétrica (21 × 22): mexer nela libera os dois lados.
- **E-farsas:** 254 candidatos e 40 evidências, mas nenhuma decisão. Vale olhar o formato dos títulos e do veredito dessa fonte.

### Etapa 2: correspondência — em andamento (01/12/2026)

**Testado e descartado: "a checagem contém a afirmação inteira".** Para checagens com veredito barradas por pouca semelhança, aceitar quando todos os radicais da afirmação aparecem no boato julgado. No treino disparava só em falsas (13 × 0), mas a validação decide:

| Grupo | Sem data: antes → com a regra | Erros graves |
|---|---|---|
| Treino | 24% → 25% | 0 → 0 |
| Validação | 24% → 24% | **0 → 2** |
| Fora do tempo (2026) | 47% → 50% | 0 → 0 |

Revertida pela regra 2. Mortes reais são o risco típico: um boato antigo de morte contém a notícia verdadeira da morte.

**Adotado: veredito do E-farsas pela categoria do WordPress.** O E-farsas escreve o título como pergunta ("O Governo vai mesmo confiscar todas as poupanças?"), que por regra não tem veredito; o resumo da API também não traz. O veredito está na categoria do post (Falso, Verdadeiro, Fora de contexto, Montagem). `rating_categories` na configuração da fonte faz o cliente WordPress ler a categoria como a classificação da agência, tratada como a do Google Fact Check (mesmas travas). Buscas gravadas preenchidas com `python -m training.backfill_wordpress_ratings` (o cache fica fora do git: rodar em cada cópia).

- Checagens sem veredito reconhecido no treino: 44 → 5.
- Acerto e erros graves **iguais** em treino, validação (com e sem data) e 2026: as checagens do E-farsas agora param nas travas seguintes, sobretudo a de nomes ("covid" × "coronavírus", "PT" × "Haddad").
- Mantido por corrigir a leitura do veredito (não é ajuste de parâmetro) e não mudar nenhum resultado.

**Gargalo agora:** trava de nomes (29 candidatos em falsas × 33 em verdadeiras) e de cobertura (11 × 7). As duas são simétricas: afrouxar libera os dois lados.

**Testado e descartado: lista de equivalências de nomes.** Sigla e nome por extenso contando como o mesmo nome na comparação das evidências (trava de nomes, relevância e cobertura).

- Variante A, critério geral e fechado antes de medir: cada sigla da lista `acronyms` com o nome oficial ("STF" = "Supremo Tribunal Federal", "EUA" = "Estados Unidos"), sem as ambíguas ("MP"). Nenhuma classificação mudou em nenhum grupo; só contagens internas. Avaliação offline ~0,9 s mais lenta (a troca roda a cada comparação).
- Variante B, A + nomes da covid ("covid-19", "coronavírus", "Sars-CoV-2"): treino 37 → 38 (com data 50 → 51), validação e 2026 iguais, 0 erro grave.
- As duas revertidas (regra 5: treino sobe e validação não). O gargalo não é a forma do nome: os candidatos que passam pela trava de nomes param na cobertura ou no modelo.

### Etapa 3: busca progressiva — testada e descartada (02/12/2026)

**Ideia.** Os sites exigem todas as palavras da consulta; uma só que a manchete não usa tira a matéria certa da lista. Quando nenhuma manchete (de todos os sites juntos) cita as palavras-chave com no máximo 1 faltando, uma segunda rodada faz até 3 consultas com uma palavra a menos (tirando primeiro as do fim), todas em paralelo, só no tempo que sobrou do limite de 12 s (mínimo de 3 s); falha ou atraso nessa rodada não derruba o site.

Gatilho escolhido no treino: faltando 2 ou mais palavras na melhor manchete, a busca ficou sem o resultado certo em 27 de 55 casos; com 1 ou menos, em 19 de 102. A rodada disparou em 44 casos do treino, 17 da validação e 14 de 2026.

| Grupo (acertos nas verificáveis) | Sem data: antes → depois | Com data: antes → depois | Busca achou o certo | Erros graves |
|---|---|---|---|---|
| Treino | 39 → 39 | 53 → **55** | 72% → **75%** | 0 → 0 |
| Validação | 16 → 16 | 17 → 17 | 71% → 71% | 0 → 0 |
| Fora do tempo (2026) | 29 → 29 | 29 → 29 | 71% → 71% | 0 → 0 |
| Teste (só erros graves) | — | — | — | 1 → 1 |

- No treino, 4 casos passaram a trazer a matéria certa ("Botafogo ganha Libertadores pela primeira vez", a checagem do boato do mRNA e do papa com Trump, o apagão na Espanha), mas param depois: fora da janela de data sem a data da notícia, checagem não ligada à frase, resultado sem relação. Com a data, 2 viraram acertos.
- Na validação, as 17 rodadas não trouxeram o resultado certo em nenhum caso. **Revertida pela regra 5** (o treino sobe e a validação não).
- Custo medido nas gravações: a rodada soma uma consulta de cerca de 1,5 s (Veja 0,5 s; Folha até 6 s) por site nos casos em que dispara.
- Leitura: o gargalo da busca na validação não é uma palavra a mais na consulta; nos casos de lá, a matéria certa não aparece nem com 3 palavras. As buscas gravadas continuam no cache local, então dá para reavaliar a ideia junto com outra mudança sem ir à internet.

### Etapa 4: texto informal — caixa das letras (01/12/2026)

**Problema.** Em texto todo em maiúsculas (ou todo em minúsculas) a caixa não diz quem é nome: o spaCy não acha nomes próprios, a trava de nomes passa a exigir palavras-chave quaisquer ("enchentes", "mídia") e o modelo NLI recebe a frase gritada ("STF CONDENA BOLSONARO..."). Maiúsculas tinham 0% de acerto no treino.

**Mudança (geral, sem lista de termos).** Quando a frase ou o título não têm caixa (`lacks_case`), a caixa de cada palavra é recuperada pelos títulos que a própria busca trouxe (`restore_case`): conta-se como a palavra aparece no meio dos títulos (a primeira palavra de um título não conta; títulos gritados ou com toda palavra em maiúscula são ignorados); palavra que os títulos não citam fica em minúscula. A versão recuperada vai só para a trava de nomes e para o modelo; a frase original continua sendo a exibida e gravada. Texto com caixa normal não muda.

| Grupo | Antes → depois | Erros graves |
|---|---|---|
| Treino, sem data | 24% → **25%** (37 → 39) | 0 → 0 |
| Treino, com data | 32% → **34%** (50 → 53) | 0 → 0 |
| Validação, sem data | 24% → 24% | 0 → 0 |
| Validação, com data | 24% → **25%** (16 → 17) | 0 → 0 |
| Fora do tempo (2026) | 47% → **48%** (28 → 29) | 0 → 0 |

- Maiúsculas: treino 0% → 15%; 2026: 25% → 50%. As demais categorias não mudaram.
- Adotada: a validação sem data não caiu, e a validação com data e o conjunto de 2026 (independentes do treino) subiram, sem erro grave.
- 733 notas novas do modelo gravadas (frases com a caixa recuperada).

### Pares rotulados para a ligação das checagens (01/12/2026)

- Página local de rotulagem (`python -m training.evidence_pairs --label-page`, gerada em `training/cache/`, fora do Git) e junção com `--merge` (só casos de treino; não sobrescreve rótulos).
- As 292 checagens sem rótulo foram rotuladas pelo assistente de IA (Claude), pelo critério do arquivo e calibrado com os rótulos humanos (atribuição como "X diz que Y" conta como a mesma alegação quando Y é a frase). Marcadas com `"annotator": "claude"` em `tests/data/evidence_pairs.json`; os 489 pares antigos (sem o campo) são humanos. 30 pares ficaram como duvidosos para revisão.
- Resultado: 63 "mesma alegação" e 229 "outra"; todos os 63 em notícias falsas.

| Rótulos | Checagens | Devem ligar | Ligou certo | Ligou errado | Recall | Precisão |
|---|---|---|---|---|---|---|
| À mão | 279 | 72 | 6 | 1 | 8% | 86% |
| Claude | 292 | 63 | 3 | 0 | 5% | 100% |
| Todos | 571 | 135 | 9 | 1 | 7% | 90% |

Base para ajustar o modelo NLI à pergunta "mesma alegação?" (fase 3), sem nada externo. Ao medir, separar os dois conjuntos de rótulos.

**Revisão humana dos 30 duvidosos (01/12/2026).** Página só com esses pares, sem mostrar o rótulo anterior (`--label-page --only`), e junção com `--merge --replace`: o rótulo revisado substitui o do assistente e o par passa a contar como humano. Concordância com o assistente: 15 de 30. O revisor foi mais estrito com atribuições ("Bill Gates afirmou que a vacina altera o DNA" e "Moraes assumiu que houve fraude" viraram "outra") e marcou como "mesma" dois boatos antigos de internação de Lula para a notícia verdadeira da cirurgia; os dois voltaram para "outra" (o veredito falso de um boato antigo não vale para a notícia verdadeira).

| Rótulos | Checagens | Devem ligar | Ligou certo | Ligou errado | Recall | Precisão |
|---|---|---|---|---|---|---|
| Humanos | 309 | 84 | 6 | 1 | 7% | 86% |
| Claude | 262 | 44 | 3 | 0 | 7% | 100% |
| Todos | 571 | 128 | 9 | 1 | 7% | 90% |

### Fase 3: modelo ajustado para "mesma alegação?" — testado e descartado (02/12/2026)

Medido nos 571 pares de checagem (126 "mesma alegação"), com validação cruzada em 5 dobras **agrupadas por caso** (o mesmo caso nunca fica no treino e na medição). Hoje o sistema liga 9 certos e 1 errado.

Por que os 126 positivos não ligam hoje: trava de nomes 61, sem nota do modelo 20, nota do modelo abaixo de 0,5 em 32, fato fora do título 4; ligados 9.

| O quê | AUC | Certos com 0 / 1 / 3 / 5 errados |
|---|---|---|
| NLI atual sem as travas, só a nota (menor das duas direções / maior) | 0,54 / 0,68 | — |
| Só a semelhança de palavras (relevância) | 0,76 | — |
| Regressão logística, características lexicais | 0,79 | 0 / 3 / 8 / 14 |
| + notas do NLI nas duas direções | 0,79 | 4 / 10 / 16 / 27 |
| + representação do NLI congelado (pooler nas duas ordens) | 0,83 a 0,84 | 4 a 15 / 5 a 15 / 13 a 19 / 15 a 22 |

- **Ajuste fino do mDeBERTa inteiro não cabe na máquina de desenvolvimento** (CPU de 4 núcleos, 7 GB): 122 s por passo de 8 pares (34 s treinando só as 4 últimas camadas), mais de 8 horas para as 5 dobras, com uso de swap. Ficou a variante com o modelo congelado e um classificador por cima.
- **Os erros do classificador são justamente os perigosos:** checagens de boatos antigos em notícias **verdadeiras**, com nota acima de 0,95: "Lula passou por uma cirurgia" × "Lula é levado às pressas ao hospital", "Bolsonaro ficou inelegível" × "TSE rejeitou o processo de inelegibilidade", "Marília Mendonça morreu" × "Marília Mendonça não morreu e está bem", "Papa Francisco morreu" × "estaria morto há semanas", "OMS declarou emergência" × "decretou lockdown". Cada um viraria um erro grave.
- O melhor resultado (15 certos sem erro) depende da regularização escolhida depois de ver os números (com C = 0,1 o primeiro erro aparece na 8ª posição) e acrescenta só cerca de 5 casos novos (vários positivos são do mesmo caso já ligado).
- Leitura: com 126 positivos, **todos em notícias falsas**, o classificador aprende "assunto de boato", não "mesma alegação". Descartado pela regra de zero erro grave; nada foi integrado ao app.
- Scripts do experimento ficaram fora do repositório (ambiente separado com PyTorch).

## Índice local dos feeds RSS (07/12/2026)

Veículos sem API de busca entram por um índice local: a API lê os feeds RSS a cada 30 minutos e guarda só título, link e data de cada notícia (tabela `feed_items`). A busca nesses veículos é feita no índice, com a mesma regra dos sites (todas as palavras-chave, cada uma pelo começo), em cerca de 0,01 s e sem depender da rede.

Feeds conferidos (robots.txt e termos de uso) em 07/12/2026:

| Feed | Situação | Motivo |
|---|---|---|
| Agência Brasil | entra | Termos permitem republicar citando a fonte |
| Folha de S.Paulo | entra | Termos não proíbem robôs; proíbem só reproduzir o conteúdo, e o índice guarda só o título |
| Poder360 | entra | Termos não proíbem robôs; pedem autorização só para reproduzir textos, fotos e vídeos |
| CNN Brasil | fora | Termos proíbem reproduzir o conteúdo, mesmo em parte |
| O Globo, UOL, Metrópoles, Estadão | fora | Termos proíbem robôs ou coleta automatizada (o feed do Estadão também está parado desde junho) |
| g1 | fora | Sem termos do site, só dos serviços com login; o O Globo, do mesmo grupo, proíbe robôs |
| BBC Brasil | fora | Termos proíbem extrair metadados (títulos) do feed; uso por empresa exige licença |

Medição: mesmo cache de buscas, base rodada de novo offline (uma busca da Folha que falhara na primeira rodada foi gravada na segunda e mudaria a comparação). **Nenhum número mudou** em treino (33 de 157 verificáveis), validação (12 de 68), fora do tempo (49 de 120; sem a fonte de origem, 13 de 120) e distorções, com 0 erro grave em todos. Era o esperado: os casos são de outubro e novembro, antes de o índice existir. A medição só confirma que os feeds não pioram nada.

- **O ganho só pode ser medido com casos novos** (regra 3): notícias de dezembro em diante, coletadas depois de o índice estar acumulando, rotuladas antes de rodar e tiradas de fontes que o sistema não consulta (a Agência Brasil não serve mais de origem das verdadeiras).
- Limitações: o índice só conhece o que foi publicado com a API no ar (os feeds cobrem de 1,5 h a 14 h); exige todas as palavras-chave, como a busca nos sites ("conquista" não acha "fatura").
- Nesta máquina (07/12/2026), a Veja responde 403 em toda busca: `test_serious_errors` falha por "busca sem gravação" até a Veja voltar ou sair da configuração. Com as fontes de feed, o cache da avaliação precisa ser gravado de novo uma vez (`--split all` e `--split all --event-date`).

## Preparação para a entrega: qualquer texto (01/12/2026)

Bateria permanente em `tests/controllers/test_robustness.py`: 35 textos que um usuário pode colar (emojis, só link, HTML, formatação do WhatsApp, corrente encaminhada, outras línguas, caracteres invisíveis e de controle, texto no limite de 100 mil caracteres, piada, receita) e 13 entradas inválidas. Nenhum 500; inválidas saem com 422 no formato único. A mesma bateria rodou no pipeline real (spaCy, NLI e buscas de verdade).

Correções:
- **Entrada da API:** caractere nulo, de controle e invisíveis saem antes de gravar (o nulo quebrava o PostgreSQL); texto só com eles vira 422.
- **Texto para a análise** (`clean_for_analysis`; o gravado e exibido é o original): sem HTML, sem marcas do WhatsApp (`*`, `_`, `~`, crases), emojis como quebra de frase (regra que a escolha da frase já usava). "O <b>STF</b> condenou..." vira a frase certa, sem "stf</b" na busca.
- **Frase curta só** ("Lula morreu?"): aceita a partir de 2 palavras de conteúdo (`SHORT_TEXT_MIN_CONTENT_WORDS`); entre várias frases continua valendo `MIN_WORDS=5`. Ao vivo, "Lula morreu?" saiu "provavelmente falsa".
- **Várias afirmações:** partes checadas em paralelo, decidindo pela primeira desmentida na ordem da frase; 25 s → 17 s ao vivo. Buscas simultâneas configuráveis (`VERIFICATION_CONCURRENT_SEARCHES=3`): análises ao mesmo tempo não esperam mais na fila dentro dos 12 s.
- **Revisão de desempenho:** a regex de HTML levava 47 s num "<" seguido de 100 mil espaços; corrigida (17 ms). A limpeza de emojis por categoria Unicode pegava "°" e "®"; passou às faixas de emoji.
- Avaliação offline idêntica em treino, validação (com e sem data) e 2026; nenhuma frase dos 380 casos mudou.

## Ordem sugerida

| # | Fase | Custo | Impacto esperado |
|---|---|---|---|
| 1 | Fase 0 (medição) — **concluída** | baixo | base para tudo |
| 2 | Fase 2 (reportagens) — **concluída** (precisão 77% → 86%; meta de 90% não atingida) | baixo | precisão, protege contra erro grave |
| 3 | Fase 1 (busca) — **concluída** | médio | o maior volume de erros |
| 4 | Fase 3 (juiz local) — classificador sobre o NLI congelado **descartado** em 02/12/2026; ajuste fino completo e juiz local exigem GPU ou mais RAM | alto | o maior ganho nas notícias falsas |
| 5 | Fase 4 (frase e data) — parte 1 **concluída**; parte 2 descartada (o teto com a data real não melhora a validação) | médio | complementar |

Estimativa cautelosa, se as fases 1 a 3 baterem as metas na validação: acerto nas notícias verificáveis de 17% para algo entre 35% e 45%. O teste e o conjunto fora do tempo dizem se isso se mantém.

## Já testado e descartado

| O quê | Resultado | Por que não ficou |
|---|---|---|
| Modelo NLI maior (bge-m3-zeroshot-v2.0) | Mesmo acerto nos pares (checagem 1 de 7, reportagem 4 de 6), 3× mais lento | Sem ganho |
| Classificador (regressão logística) no lugar dos limiares | Empatou nas reportagens; nas checagens, precisão de 50% a 60% × 88% das regras | Falta um sinal de "mesmo boato"; as características são lexicais |
| Similaridade semântica (paraphrase-multilingual-MiniLM-L12-v2) | Separa um pouco (mediana 0,67 × 0,53), mas dá 0,92 para "Faustão furou fila" × "conseguiu o transplante" | Ligaria quase tantas checagens erradas quanto certas |
| Resumo da checagem na conferência de nomes e na relevância | 1 erro grave na validação | Ficou só na nota do modelo |
| Poder360 como fonte (pela API) | API leva cerca de 20 s por consulta | Acima do limite de 12 s da verificação. Voltou em 07/12/2026 pelo feed RSS, no índice local |
| Classificador "mesma alegação" sobre o NLI congelado (fase 3, 02/12/2026) | AUC 0,84 nos pares; até 15 certos sem erro, mas instável | Erros com nota > 0,95 em boatos antigos de notícias verdadeiras (erro grave); ajuste fino completo inviável na CPU |
| Wikipedia como fonte (pelo api.wikimedia.org) | Cliente chegou a ser escrito e testado em 30/11/2026, mas não foi medido | Decisão do usuário: não usar a Wikimedia. Código removido |

## Andamento

| Data | Fase | Mudança | Treino (sem data) | Validação (sem data) | Erros graves | Ficou? |
|---|---|---|---|---|---|---|
| 27/11/2026 | — | Ponto de partida | 29% | 31% | 0 / 0 / 1 | — |
| 27/11/2026 | 0 | Métricas de cobertura e precisão no relatório; conjunto fora do tempo (60 casos de 2026): 45% de acerto, 100% de precisão, 0 erro grave | 29% | 31% | 0 / 0 / 1 / 0 | sim |
| 30/11/2026 | 1 | 10 resultados por fonte + piso de relevância 0,3 nas reportagens. Verificáveis sem data: treino 19% → 18%, validação 18% → 19%, teste 11% → 11%. Com data: 27% → 29%, 16% → 19%, 11% → 13% | 28% | 32% | 0 / 0 / 1 | sim |
| 30/11/2026 | 1 | 10 resultados por fonte sem o piso: verificáveis 23% / 21% / 16% | — | — | **1** / 0 / 1 | não (erro grave novo) |
| 30/11/2026 | 1 | Consulta extra por fonte (3 palavras). Verificáveis sem data: treino 18% → 22%, validação 19% → 21%, teste 11% → 11%, 2026: 45% → 47% | 31% | 33% | 0 / 0 / 1 / 0 | sim |
| 30/11/2026 | 2 | Pena de prisão como medida + trava de números nas reportagens. Precisão das reportagens nos pares: 84% → 86%. Verificáveis sem data: treino 22% → 21% (acerto por sorte perdido), validação, teste e 2026 iguais | 30% | 33% | 0 / 0 / 1 / 0 | sim |
| 30/11/2026 | 4 | Várias afirmações verificadas por parte (frase inteira primeiro; parte desmentida decide). Verificáveis sem data: treino 21% → 23%, validação 21% → 24%, teste 11% → 18%, 2026 igual | 32% | 36% | 0 / 0 / 1 / 0 | sim |
| 30/11/2026 | 4 | Ano fora da hipótese do modelo + ano na trava de números. Verificáveis sem data: treino 23% → 24%; com data, validação 22% → 24% | 33% | 36% | 0 / 0 / 1 / 0 | sim |
| 01/12/2026 | — | Revisão de desempenho (consultas em paralelo, cache da classe gramatical, avaliação sem regravar cache). Avaliação offline do treino 9,1 s → 6,45 s; resultado idêntico | 33% | 36% | 0 / 0 / 1 / 0 | sim |
| 01/12/2026 | 2.0 / 1 | Instrumentação: motivo de cada candidato, latência por fonte, seções "Resultados da busca" e "Por fonte", `--trace`. Nenhum resultado mudou | 33% | 36% | 0 / 0 / 1 / 0 | sim |
| 01/12/2026 | 2.0 / 2 | Afirmação contida no boato julgado vale como mesma afirmação. Verificáveis sem data: treino 24% → 25%, validação 24% → 24%, 2026: 47% → 50% | — | — | 0 / **2** / — / 0 | não (erro grave novo na validação) |
| 01/12/2026 | 2.0 / 2 | Veredito do E-farsas pela categoria do WordPress. Checagens sem veredito reconhecido 44 → 5; acerto igual em todos os grupos | 33% | 36% | 0 / 0 / 1 / 0 | sim |
| 01/12/2026 | 2.0 / 2 | Equivalência sigla ↔ nome por extenso (A). Nenhuma classificação mudou; avaliação ~0,9 s mais lenta | 33% | 36% | 0 / 0 / — / 0 | não (sem ganho) |
| 01/12/2026 | 2.0 / 2 | A + nomes da covid (B). Verificáveis sem data: treino 24% → 24% (37 → 38 casos), validação 24% → 24%, 2026 igual | — | — | 0 / 0 / — / 0 | não (só o treino subiu) |
| 01/12/2026 | 2.0 / 4 | Caixa recuperada pelos títulos da busca em texto gritado ou em minúsculas. Verificáveis sem data: treino 24% → 25%, validação 24% → 24% (com data 24% → 25%), 2026: 47% → 48% | 34% | 36% | 0 / 0 / — / 0 | sim |
| 02/12/2026 | 3 | Classificador "mesma alegação" sobre o NLI congelado (validação cruzada por caso nos 571 pares de checagem): AUC 0,84, até 15 certos sem erro contra 9 certos e 1 errado hoje, mas os erros seguintes são boatos antigos ligados a notícias verdadeiras. Não integrado | 34% | 36% | — | não (risco de erro grave) |
| 02/12/2026 | 2.0 / 3 | Busca progressiva (até 3 consultas com uma palavra a menos quando nenhuma manchete cita a frase). Busca achou o certo no treino 72% → 75%; verificáveis: treino sem data igual (39), com data 53 → 55; validação e 2026 iguais (busca 71% → 71%) | 34% | 36% | 0 / 0 / 1 / 0 | não (só o treino subiu) |
| 02/12/2026 | 0 | Lote 2 do conjunto fora do tempo (30 verdadeiras da Agência Brasil, 30 falsas da AFP/Comprova via Google Fact Check) + 12 distorções + avaliação sem a fonte de origem. Sem a fonte de origem, falsas certas caem de 18 e 21 para 1 em cada lote; distorções: 1 erro grave (número de mortos) | 34% | 36% | 0 / 0 / 1 / 0 / dist. 1 | sim (medição) |
| 07/12/2026 | 1 | Índice local dos feeds RSS (Agência Brasil, Folha, Poder360). Medido no Windows, com a Veja fora do ar (403) e cache novo, por isso a base é outra (30% / 31%). Nenhum número mudou em nenhum grupo: os casos são anteriores ao índice. O ganho depende de casos de dezembro em diante | 30% | 31% | 0 / 0 / — / 0 / dist. 0 | sim (sem perda; ganho a medir) |
