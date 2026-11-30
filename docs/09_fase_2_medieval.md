# Angel and Dark: proposta da Fase 2, Medieval (montanhas e ventos)
Rascunho de 30/11/2026, escrito pelo Claude enquanto o Leonardo estava fora. **É só a proposta: nada foi programado.** Tudo aqui é sugestão para você aprovar, trocar ou cortar. Parte do docs/04 (a linha da fase 2) e segue as regras do jogo:
- **ensinar → testar → surpreender;**
- inimigos "legíveis": todo ataque tem aviso;
- vencível com os dois personagens;
- 3 secretos por fase.

## 1. A ideia da fase em uma frase
Um castelo no alto de uma montanha, com **rajadas de vento** que empurram o jogador. **Bandeiras** mostram para onde e quando o vento vai soprar.

## 2. A mecânica nova: rajadas de vento
**Como funciona:**
- **O vento é uma faixa da fase** (desenhada no Tiled, como a arena) que sopra em **ritmo**: sopra por 2 s e para por 2 s. Os números ficam no TOML.
- **O aviso (a regra do jogo):** 1 s antes de soprar, as **bandeiras** da faixa começam a tremular para o lado do vento, e passam folhas e poeira. Quem presta atenção sabe a hora de pular.
- **O empurrão:** quem está na faixa é empurrado para o lado do vento. No ar, o empurrão é mais forte. Contra o vento, o personagem anda mais devagar; a favor, pula mais longe.
- **Projéteis também são levados:** as flechas dos arqueiros e as sementes, e também a luz da Angel e o raio do Dark. Isso vira estratégia: atirar a favor do vento leva mais longe.

**Ensinar → testar → surpreender:**
| Trecho | O que acontece |
|---|---|
| Ensinar | Uma faixa de vento num chão sem buraco: só empurra, ninguém cai |
| Testar | Vento em cima de um abismo: pular quando ele para, ou usar o vento para chegar mais longe |
| Surpreender | Uma faixa que **troca de lado** (as bandeiras viram) no meio de uma subida |

**Os dois personagens contra o vento:**
| | Angel | Dark |
|---|---|---|
| Atravessar uma faixa forte | O **teletransporte** não é empurrado: ela aparece do outro lado | A **supervelocidade** vence o vento (anda contra ele) |
| Passar por baixo | — | Como **sombra**, ele fica rente ao chão e o vento não o leva |
| Achar o caminho escondido | A **inteligência** mostra as **correntes de ar para cima**, que levam a um secreto | — |

## 3. Os inimigos (do docs/04, com os padrões)
| Inimigo | Padrão | Aviso | Como vencer |
|---|---|---|---|
| **Cavaleiro com escudo** | Patrulha devagar com o escudo na frente. Ataques de frente **não pegam** (o escudo brilha). | Para e levanta a espada antes de golpear | Pelas **costas** (teletransporte para trás dele, ou pular por cima), ou logo **depois do golpe**, quando ele abaixa o escudo |
| **Arqueiro** | Fica parado no alto e atira **flechas em arco** (o mesmo projétil das sementes, com gravidade) | Puxa o arco por 0,6 s, brilhando | Chegar perto, ou rebater a flecha com o soco da Angel ou sugar com o buraco negro |
| **Gárgula** | Dorme na parede de pedra. Quando o jogador passa embaixo, **mergulha em linha** e volta | Os olhos acendem e ela abre as asas | Desviar do mergulho e acertar quando ela volta para a parede |

## 4. O sub-chefe: General do Vento
Um cavaleiro de armadura com uma lança, corrompido pelo vilão. A arena é o **topo de uma torre**, com o vento soprando para fora dela.
| Etapa | Ataques (sempre com aviso) |
|---|---|
| 1 (vida cheia) | **Investida com a lança** de um lado ao outro da arena: ele recua e brilha antes. **Rajada:** ele gira a lança e o vento empurra o jogador para a beirada; as bandeiras avisam. |
| 2 (metade da vida) | As rajadas ficam mais longas e trocam de lado. Ele **pula e cai com a lança**, e o chão racha onde vai cair (como as raízes da Árvore). |
| Purificado | A armadura perde a cor roxa, o vento vira uma brisa, e a bandeira do reino volta a tremular. |

## 5. O desenho da fase (6 a 7 telas, como a Floresta)
1. **Portão do castelo:** ensina o vento (sem buraco) e apresenta o cavaleiro sozinho.
2. **Muralha:** arqueiros no alto e plataformas de pedra. É o 1º checkpoint.
3. **Ponte levadiça sobre o abismo:** o vento em ritmo, para atravessar no tempo certo.
4. **Torre:** subida com a faixa que troca de lado e gárgulas nas paredes.
5. **Telhados:** dois caminhos. Por cima, com vento forte (teletransporte ou velocidade). Por baixo, por uma fresta (sombra) ou pela corrente de ar escondida (inteligência). É o 2º checkpoint.
6. **Topo da torre:** a arena do General do Vento.

**Os 3 secretos:**
- num nicho atrás de uma cachoeira de vento, que só a corrente de ar mostrada pela inteligência alcança;
- numa sala da muralha com a entrada por uma fresta (a sombra do Dark);
- no alto de um mastro, alcançável pulando a favor do vento no momento certo.

## 6. A arte (o que precisa de você)
O código da fase eu faço. **A arte precisa vir de você**, como nas Partes 14 e 15. Os prompts estão prontos abaixo. Use as **mesmas regras** de antes:
- fundo magenta liso (#FF00FF), sem sombra no chão, sem texto e sem moldura;
- quadros separados, sem se encostar;
- pixel art 16-bit;
- anexar a folha de sprites da Angel (`docs/conceitos/angel_sprites_v1.png`) para manter o estilo.

### 6.1 Inimigos (salvar como `docs/conceitos/inimigos_medieval_sprites_v1.png`)
> No mesmo estilo de pixel art 16-bit da folha de sprites anexada, crie uma folha de sprites dos inimigos de uma fase medieval (castelo na montanha, com vento) de um jogo de plataforma 2D. Visão de lado, sempre virados para a ESQUERDA, mesmo tamanho e proporção em todos os quadros de cada inimigo. Fundo totalmente magenta liso (#FF00FF), sem sombra no chão, sem textos, sem moldura. Os quadros não podem se encostar. Contorno escuro de 1 pixel. Personagens 100% originais. Organize em linhas:
> 1) cavaleiro de armadura cinza com escudo redondo na frente e espada: andando, 4 quadros;
> 2) o mesmo cavaleiro levantando a espada (prestes a golpear): 2 quadros;
> 3) o mesmo cavaleiro golpeando para a frente, com o escudo abaixado: 2 quadros;
> 4) arqueiro de capuz verde com arco: parado, 2 quadros; puxando o arco, 2 quadros; soltando a flecha, 1 quadro;
> 5) a flecha, sozinha, na horizontal: 1 quadro;
> 6) gárgula de pedra cinza com asas: dormindo grudada na parede, 1 quadro; acordando com olhos acesos, 1 quadro; mergulhando com as asas abertas, 2 quadros.
> Sem efeitos, sem vento e sem marcas de movimento (o jogo desenha os efeitos separados).

### 6.2 Sub-chefe (salvar como `docs/conceitos/general_do_vento_sprites_v1.png`)
> No mesmo estilo de pixel art 16-bit da folha de sprites anexada, crie uma folha de sprites de um sub-chefe de jogo de plataforma 2D: o General do Vento, um cavaleiro grande de armadura com capa e uma lança longa, corrompido por uma energia roxa (detalhes roxos e olhos vermelhos na viseira). Visão de lado, virado para a ESQUERDA. Fundo totalmente magenta liso (#FF00FF), sem sombra no chão, sem textos, sem moldura. Os quadros não podem se encostar. Contorno escuro de 1 pixel. Mesmo tamanho em todos os quadros. Organize em linhas:
> 1) corrompido, parado com a lança em pé: 2 quadros;
> 2) recuando e brilhando, prestes a investir: 1 quadro; investindo com a lança à frente: 2 quadros;
> 3) girando a lança acima da cabeça (a rajada de vento): 2 quadros;
> 4) pulando com a lança para baixo: 1 quadro; caindo com a lança cravando no chão: 1 quadro;
> 5) PURIFICADO: a mesma armadura em prata e azul, sem roxo, viseira aberta mostrando um rosto calmo, lança apoiada no chão: 1 quadro.
> Sem efeitos e sem vento desenhado.

### 6.3 O cenário (a decidir)
O cenário da Floresta é do pacote gratuito **Pixel Platformer**, da Kenney (CC0).
- **O que esse pacote já tem e serve:** chão com **neve**, que dá a montanha, e **bandeiras vermelhas**, que dão o aviso do vento.
- **O que ele não tem:** blocos de **pedra ou de castelo**. Conferi a folha.

Há duas opções para as paredes do castelo:
- **Outro pacote gratuito (CC0) da Kenney, com pedra:**
  - combina com a Floresta, porque segue o mesmo estilo;
  - baixar um arquivo de fora precisa da sua autorização: eu procuro, te mostro o nome, o tamanho e a licença, e só baixo depois do seu "ok".
- **ChatGPT:**
  - você gera um conjunto de blocos de castelo, mais no estilo dos sprites novos;
  - blocos feitos por IA costumam sair desalinhados e dão mais trabalho para encaixar.

## 7. O que preciso que você decida
1. **A mecânica do vento** como está acima, ou com mudanças?
2. **Os inimigos e o General do Vento:** aprova os padrões?
3. **As 2 folhas de arte** (6.1 e 6.2): quando puder, gere e me mande.
4. **O cenário:** Kenney ou ChatGPT?
5. **A música da fase:** sugestão no mesmo estilo Super Nintendo da Parte 17, com ar de aventura e um pouco de flauta e cordas. Uma marcha leve para o castelo e uma música própria para o General.
