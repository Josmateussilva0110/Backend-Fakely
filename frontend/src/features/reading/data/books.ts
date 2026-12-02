export type Book = {
  id: string;
  title: string;
  author: string;
  category: string;
  summary: string;
  reflection: string;
};

export const BOOKS: Book[] = [
  { id: "ap", title: "Apologia de Sócrates", author: "Platão", category: "Dúvida e método", summary: "Acusado de corromper a juventude, Sócrates se defende diante de Atenas e explica que sua sabedoria está em reconhecer o que não sabe. Um convite a examinar as próprias certezas.", reflection: "Você tem certeza do que acabou de compartilhar? Como saberia?" },
  { id: "dm", title: "Discurso do Método", author: "René Descartes", category: "Dúvida e método", summary: "Descartes propõe regras simples para buscar a verdade: aceitar só o que é evidente, dividir os problemas e avançar com ordem. A dúvida vira ferramenta, não fim.", reflection: "Divida uma notícia em afirmações menores e teste uma por vez." },
  { id: "hu", title: "Investigação sobre o Entendimento Humano", author: "David Hume", category: "Dúvida e método", summary: "Hume examina de onde vêm nossas crenças e mostra como o hábito nos leva a ver causas onde talvez haja apenas coincidência. Um treino de ceticismo moderado.", reflection: "Correlação não é causa: o que liga de fato os dois fatos da manchete?" },
  { id: "po", title: "Conjecturas e Refutações", author: "Karl Popper", category: "Dúvida e método", summary: "Popper defende que o conhecimento avança quando tentamos refutar nossas ideias, e não apenas confirmá-las. Uma teoria que nada pode contradizer pouco nos ensina.", reflection: "Que evidência faria você mudar de opinião sobre isso?" },
  { id: "re", title: "A República (Alegoria da Caverna)", author: "Platão", category: "Verdade e política", summary: "Prisioneiros acorrentados tomam sombras na parede por realidade. Ao sair da caverna, um deles descobre o quanto a aparência engana e o quanto custa buscar a verdade.", reflection: "Quais sombras chegam até você todos os dias pelo celular?" },
  { id: "vp", title: "Verdade e Política", author: "Hannah Arendt", category: "Verdade e política", summary: "Arendt analisa a relação frágil entre fatos e poder, mostrando como a mentira organizada corrói o espaço público e por que verdades factuais precisam ser defendidas.", reflection: "Distinga o que é fato, o que é opinião e o que é conveniência." },
  { id: "ot", title: "Origens do Totalitarismo", author: "Hannah Arendt", category: "Verdade e política", summary: "Estudo sobre como propaganda, isolamento e medo foram usados por regimes totalitários para fazer as pessoas duvidarem até da própria experiência.", reflection: "Repetição constante torna algo verdadeiro? Observe seus feeds." },
  { id: "sl", title: "Sobre a Liberdade", author: "John Stuart Mill", category: "Ética e sociedade", summary: "Mill defende que ideias, mesmo as erradas, devem circular livremente, pois só o confronto com opiniões contrárias mantém uma verdade viva e bem compreendida.", reflection: "Você lê com frequência quem discorda de você?" },
  { id: "ce", title: "Ensaio sobre a Cegueira", author: "José Saramago", category: "Ética e sociedade", summary: "Uma epidemia súbita de cegueira branca derruba as regras de uma cidade e expõe o pior e o melhor das pessoas. Romance sobre responsabilidade e o ato de enxergar de verdade.", reflection: "Em que situações você olha, mas não enxerga?" },
  { id: "19", title: "1984", author: "George Orwell", category: "Mídia e sociedade", summary: "Em um Estado que reescreve o passado e controla a linguagem, Winston tenta preservar a memória e o pensamento próprio. Clássico sobre manipulação da informação.", reflection: "Quem controla o que você considera fato?" },
  { id: "am", title: "Admirável Mundo Novo", author: "Aldous Huxley", category: "Mídia e sociedade", summary: "Numa sociedade que troca a verdade pelo entretenimento e pelo prazer constante, poucos têm interesse em questionar. Uma visão de controle por distração.", reflection: "O excesso de informação também pode nos deixar passivos?" },
  { id: "f4", title: "Fahrenheit 451", author: "Ray Bradbury", category: "Mídia e sociedade", summary: "Bombeiros queimam livros em um futuro de telas e respostas rápidas. Quando um deles começa a ler, passa a questionar o mundo ao redor.", reflection: "Quanto tempo você dedica a leituras longas e profundas?" },
  { id: "se", title: "A Sociedade do Espetáculo", author: "Guy Debord", category: "Mídia e sociedade", summary: "Debord sustenta que a vida social passou a ser mediada por imagens e que representações acabam substituindo a experiência direta.", reflection: "Aquilo que viraliza é importante ou apenas visível?" },
];

export const BOOK_CATEGORIES = [...new Set(BOOKS.map((book) => book.category))];
