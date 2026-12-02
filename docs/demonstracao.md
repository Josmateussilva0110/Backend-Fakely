# Roteiro da demonstração

Textos testados em 02/12/2026 com a busca de verdade (sem cache), no mesmo serviço da API. Todos são casos do grupo de treino, que pode ser olhado caso a caso. A internet muda: rode a lista de novo no dia da apresentação, antes de começar.

## Mensagem principal

O sistema decide pouco, mas, quando decide, acerta: 100% de precisão quando decide e nenhum erro grave (verdadeira chamada de falsa, ou o contrário) no treino, na validação e nos 120 casos de outubro e novembro de 2026. No resto ele responde "inconclusiva" e mostra o que encontrou, em vez de arriscar.

| | Treino | Validação | Casos de 2026 |
|---|---|---|---|
| Acerto nas notícias verificáveis | 25% | 22% a 25% | 48% |
| Precisão quando decide | 100% | 100% | 100% |
| Erros graves | 0 | 0 | 0 |

Os 48% dos casos de 2026 contam com a fonte que publicou a checagem. Sem ela, o acerto cai para 17% (ver a seção "Lote 2" do [plano de melhoria](improvement_plan.md)).

## Textos para colar (nesta ordem)

| # | Texto | Resultado (02/12) | Evidência para mostrar |
|---|---|---|---|
| 1 | Vocês viram que o papa Francisco morreu? É verdade? | provavelmente verdadeira (13 s) | Veja: "Vaticano confirma data do funeral do papa Francisco" |
| 2 | Que notícia triste gente, a Preta Gil morreu nos Estados Unidos, ela tava tratando o câncer lá 😢 | provavelmente verdadeira (7 s) | Veja: "Preta Gil recebeu homenagens no Dia do Amigo antes de morrer" |
| 3 | O longa dirigido por Walter Salles venceu o Oscar de melhor filme internacional (texto do caso `news-oscar-ainda-estou-aqui`) | provavelmente verdadeira (8 s) | Veja: "Brasil festejou a conquista inédita do Oscar por 'Ainda Estou Aqui'" |
| 4 | Aviso importante!!! A partir de amanhã o WhatsApp vai cobrar 0,37 centavos por mensagem... (caso `whatsapp-whatsapp-pago`) | provavelmente falsa (10 s) | Boatos.org: "WhatsApp vai cobrar 0.37 centavos por mensagem a partir de amanhã #boato" |
| 5 | HAARP PROVOCOU AS ENCHENTES NO RIO GRANDE DO SUL, A MÍDIA ESCONDE | provavelmente falsa (9 s) | Boatos.org: "Antenas Haarp não foram responsáveis pelas enchentes no Rio Grande do Sul" |
| 6 | Tem fundamento essa história de que a ivermectina cura covid? | provavelmente falsa (8 s) | Boatos.org: "Ivermectina é descoberta como a cura contra o coronavírus #boato" |
| 7 | A Nasa confirmou seis dias de escuridão, a internet vai cair no mundo todo e os bancos vão fechar. | provavelmente falsa (7 s) | Boatos.org: "NASA confirma seis dias de escuridão na Terra #boato" (várias afirmações: a parte desmentida decide) |
| 8 | Lula morreu? | provavelmente falsa | Boatos antigos da morte de Lula |
| 9 | Pra mim o Trump está usando as tarifas só pra pressionar politicamente o Brasil. | inconclusiva: opinião (na hora) | Mostra que opinião não é julgada |
| 10 | Vai faltar gasolina nos postos na semana que vem, abasteçam logo!!! | inconclusiva: previsão | Mostra que previsão não é julgada |
| 11 | o surto de ebola no congo ja matou mais de 40 mil pessoas | inconclusiva | Número inventado: a matéria real ("65 mortos") não confirma o boato |

Os textos completos estão em `tests/data/claim_extraction_cases.json` (procure pelo id do caso).

## Cuidados

- **Mostre a primeira evidência que decide.** Nos casos verdadeiros, a lista também traz matérias que só citam o assunto (por exemplo, "Papa Francisco relata encontros com Diabo em diário" junto com o funeral). A decisão está certa, mas essas matérias chamam atenção se forem abertas.
- **Evite textos que deram inconclusivo hoje**, mesmo sendo verdadeiros: "Neymar assinou com o Santos" e "Rebeca Andrade ganha ouro e supera Simone Biles".
- **Boato checado só por uma agência fora das fontes** tende a sair inconclusivo. Se a banca testar um boato recente qualquer, explique: o sistema só desmente o que alguma agência consultada já desmentiu, e não inventa veredito.
- Cada análise leva de 5 a 13 s, por causa da busca nos sites. Avise antes do primeiro texto.

## Limitações para apresentar como próximos passos

1. Cobertura: cerca de 1 em 4 notícias verificáveis recebe veredito.
2. Boatos dependem da fonte que publicou a checagem; mais agências com permissão de acesso aumentariam o acerto nas falsas.
3. Notícias antigas sem data informada podem cair fora da janela de data das reportagens.
