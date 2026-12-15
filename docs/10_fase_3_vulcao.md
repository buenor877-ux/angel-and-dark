# Angel and Dark: proposta da Fase 3, Vulcão (lava que sobe)
Rascunho de 15/12/2026, escrito pelo Claude. **É só a proposta: nada foi programado.** Tudo aqui é sugestão para você aprovar, trocar ou cortar. Parte do docs/04 (a linha da fase 3) e segue as regras do jogo:
- **ensinar → testar → surpreender;**
- inimigos "legíveis": todo ataque tem aviso;
- vencível com os dois personagens;
- 3 secretos por fase.

Com esta fase o jogo chega à **versão 0.3**, a primeira publicação (Floresta, Medieval e Vulcão).

## 1. A ideia da fase em uma frase
O interior e a borda de um vulcão ativo, onde a **lava sobe e desce em ritmo**, as **plataformas afundam** quando você pisa e os **gêiseres de fogo** disparam em intervalos. Quem aprende o ritmo atravessa; quem pula sem olhar se queima.

## 2. As mecânicas novas
Três coisas de cenário, todas **desenhadas no Tiled** (como o vento e a arena) e com os números no TOML.

### 2.1 Lava que sobe e desce
- **Uma faixa de lava** é um retângulo no mapa. O nível dela **sobe por 3 s, fica alto 1,5 s, desce por 3 s e fica baixa 2 s** (valores de partida).
- **O aviso:** 1 s antes de subir, a lava **borbulha e a tela da faixa avermelha**, e sobem **fagulhas**. Quem presta atenção sabe a hora de sair.
- **O dano:** encostar na lava tira **1 vida** e **joga o jogador de volta para cima**, no último chão seguro (como o espinho da Floresta). Nada de morte instantânea que irrita: o jogo continua o "recomeço rápido".
- **Perfis de lava:** uma faixa pode **subir tudo** (a lava toma o chão e o jogador sobe pelas plataformas) ou só **subir um pouco** (cobre o chão baixo e deixa as plataformas altas).

### 2.2 Plataformas que afundam
- Uma plataforma **afunda devagar** depois que o jogador pisa (0,6 s de tremor de aviso, depois cai) e **volta em 3 s**.
- Dá para **pular de uma para outra antes de afundar**, e o tremor é o aviso. No "surpreender", uma fila de plataformas afunda em **sequência**, uma depois da outra.

### 2.3 Gêiseres de fogo
- Um gêiser **dispara uma coluna de fogo para cima** em ritmo: **fica quieto 2 s, brilha 0,8 s (o aviso), jorra 1 s**. Os números mudam de um para outro, e dois gêiseres lado a lado podem estar **fora de fase**.
- Machuca quem estiver na coluna. Entre um jorro e outro, o jogador **atravessa por cima**.

**Ensinar → testar → surpreender:**
| Trecho | O que acontece |
|---|---|
| Ensinar | Uma poça de lava num vão curto, com ritmo lento, e uma plataforma que afunda sobre chão seguro: ninguém cai fundo |
| Testar | Lava subindo sob um vão largo, com plataformas que afundam e dois gêiseres fora de fase |
| Surpreender | A lava sobe **mais rápido** numa subida vertical (uma "fuga") e a faixa troca o ritmo no meio |

**Os dois personagens na lava:**
| | Angel | Dark |
|---|---|---|
| Atravessar uma faixa de gêiser ou de lava | O **teletransporte** (4 blocos) pula por cima de uma coluna de fogo ou de uma poça curta | A **supervelocidade** cruza o vão antes que a plataforma afunde |
| Passar por baixo ou pela beirada | — | Como **sombra**, ele passa rente ao chão por uma **fresta fria** entre as rochas |
| Achar o caminho escondido | A **inteligência** mostra as **plataformas de obsidiana** (escondidas) que levam aos secretos | — |

Regra para ficar justo: a lava **nunca** é o único caminho possível sem um segundo jeito de passar (teletransporte, velocidade ou plataforma).

## 3. Os inimigos (do docs/04, com os padrões)
| Inimigo | Padrão | Aviso | Como vencer |
|---|---|---|---|
| **Salamandra** | Vive numa poça de lava. **Salta da lava em arco** quando o jogador passa por perto e volta para dentro. | Os olhos acendem e a poça borbulha por 0,6 s | Esperar ela cair de volta e pisar nela (ela fica 0,5 s fora da lava), ou acertar de longe com a luz da Angel e o raio do Dark |
| **Golem de magma** | Anda devagar. Ao levar um golpe, **se divide em 2 golens menores** (que também andam). Os menores se rompem de uma vez. | Treme e esquenta (vermelho) antes de dar o soco no chão | Os golens menores são lentos: pisar neles ou atacar. O soco no chão machuca só na frente dele. |
| **Morcego de brasa** | Voa em zigue-zague pelo teto e **mergulha em linha** no jogador, como a vespa e a gárgula. | Brilha laranja e pára no ar por 0,5 s | Desviar e acertar quando ele sobe, ou usar o raio do Dark |

Os três **reaproveitam** os padrões que o jogo já tem (a vespa, a gárgula, a planta que cospe). Isso poupa trabalho, e o jogador reconhece a lógica.

## 4. O sub-chefe: Fênix corrompida
Um pássaro de fogo imenso, o guardião do vulcão, corrompido pelo vilão. A arena é **a boca da cratera**, com plataformas flutuantes sobre a lava.
| Etapa | Ataques (sempre com aviso) |
|---|---|
| 1 (vida cheia) | **Mergulho em linha:** ela sobe, brilha e cai em linha reta até o jogador (a linha aparece no chão antes). **Chuva de penas:** abre as asas e solta penas de fogo em arco. |
| 2 (metade da vida) | **A arena enche de lava:** o chão desaparece e **só sobram as plataformas**. Os mergulhos ficam mais rápidos e entram **explosões de fogo** onde o jogador pisa. |
| Purificada | A Fênix perde o roxo, as chamas viram **fogo dourado**, a lava abaixa e o vulcão se acalma. |

- **Vida:** 28 (a Árvore tem 20, o General, 24).
- **Os dois personagens** vencem: o teletransporte da Angel e a supervelocidade do Dark salvam dos mergulhos, e a luz e o raio acertam de longe.
- Como nas outras fases, uma bandeira de fim aparece na arena depois da purificação.

## 5. O desenho da fase (6 a 7 telas, como as outras)
1. **Boca do túnel:** ensina a lava num vão curto e a plataforma que afunda. Apresenta a salamandra sozinha.
2. **Galeria de pedra:** morcegos no teto e o golem de magma. É o 1º checkpoint.
3. **Rio de lava:** plataformas que afundam em fila e os gêiseres fora de fase.
4. **Subida vertical:** a lava sobe e o jogador sobe junto (a fuga). Os gêiseres nas paredes.
5. **A cratera:** dois caminhos. Por cima, plataformas que afundam e lava subindo (teletransporte ou velocidade). Por baixo, por uma fresta fria (sombra) ou pelas plataformas de obsidiana (inteligência). É o 2º checkpoint.
6. **Boca da cratera:** a arena da Fênix corrompida.

**Os 3 secretos:**
- numa plataforma de obsidiana escondida sobre o rio de lava, que só a inteligência mostra;
- numa gruta atrás de uma parede fina, que só o teletransporte da Angel atravessa;
- numa fresta fria no fim da subida vertical, que só a sombra do Dark alcança.

## 6. A arte (o que precisa de você)
O código eu faço. **A arte precisa vir de você**, como nas Partes 14, 15, 25 e 26. Os prompts estão prontos abaixo, com as mesmas regras:
- fundo magenta liso (#FF00FF), sem sombra no chão, sem texto e sem moldura;
- quadros separados, sem se encostar;
- pixel art 16-bit;
- anexar a folha da Angel (`docs/conceitos/angel_sprites_v1.png`) para manter o estilo.

### 6.1 Inimigos (salvar como `docs/conceitos/inimigos_vulcao_sprites_v1.png`)
> No mesmo estilo de pixel art 16-bit da folha de sprites anexada, crie uma folha de sprites dos inimigos de uma fase de vulcão de um jogo de plataforma 2D. Visão de lado, sempre virados para a ESQUERDA, mesmo tamanho e proporção em todos os quadros de cada inimigo. Fundo totalmente magenta liso (#FF00FF), sem sombra no chão, sem textos, sem moldura. Os quadros não podem se encostar. Contorno escuro de 1 pixel. Personagens 100% originais. Organize em linhas:
> 1) salamandra de fogo vermelha e laranja: parada, só a cabeça e as patas da frente para fora da lava, 2 quadros; com os olhos acesos prestes a saltar, 1 quadro; saltando no ar com o corpo esticado, 2 quadros;
> 2) golem de magma grande (pedra preta com rachaduras de lava laranja): andando, 4 quadros; erguendo o punho (aviso), 2 quadros; dando o soco no chão, 1 quadro;
> 3) o mesmo golem, mas pequeno (metade do tamanho): andando, 3 quadros;
> 4) morcego de brasa (corpo escuro com asas e olhos brilhando em laranja): voando, 3 quadros; parado no ar brilhando antes de mergulhar, 1 quadro; mergulhando com as asas fechadas, 1 quadro.
> Sem efeitos, sem fogo desenhado em volta e sem marcas de movimento (o jogo desenha os efeitos separados).

### 6.2 Sub-chefe (salvar como `docs/conceitos/fenix_sprites_v1.png`)
> No mesmo estilo de pixel art 16-bit da folha de sprites anexada, crie uma folha de sprites de um sub-chefe de jogo de plataforma 2D: a Fênix corrompida, um pássaro de fogo imenso e original, com penas vermelhas e laranja escuras e detalhes roxos de corrupção, olhos vermelhos brilhantes e bico forte. Visão de lado, virada para a ESQUERDA. Fundo totalmente magenta liso (#FF00FF), sem sombra no chão, sem textos, sem moldura. Os quadros não podem se encostar. Contorno escuro de 1 pixel. Mesmo tamanho em todos os quadros. Organize em linhas:
> 1) voando com as asas batendo: 3 quadros;
> 2) subindo e brilhando, prestes a mergulhar, asas para cima: 1 quadro; mergulhando com as asas dobradas para trás e o bico à frente: 2 quadros;
> 3) de asas totalmente abertas, soltando penas: 2 quadros;
> 4) PURIFICADA: a mesma ave em dourado e branco, sem roxo, olhos calmos, asas abertas: 1 quadro.
> Sem efeitos, sem chamas soltas e sem vento desenhado.

### 6.3 O cenário (a decidir)
O cenário da Floresta e o da Medieval são do pacote gratuito **Pixel Platformer**, da Kenney (CC0), que **não tem lava nem rocha vulcânica**.
- **Outro pacote gratuito (CC0) da Kenney** pode ter rocha e lava. Baixar um arquivo de fora precisa da sua autorização: eu procuro, te mostro o nome, o tamanho e a licença, e só baixo depois do seu "ok".
- **ChatGPT:** você gera um conjunto de blocos de rocha escura e lava, no estilo dos sprites novos. Blocos feitos por IA costumam sair desalinhados e dão mais trabalho para encaixar.
- **Recomendação:** começar pelo **fundo** (paisagem do vulcão com a lava ao longe, em camadas), que pode vir do ChatGPT. Para os blocos, tentar Kenney primeiro.

## 7. A música (compostas no `scripts/gerar_sons.py`)
No mesmo estilo Super Nintendo da Parte 17:
- **Vulcão (a fase):** **tensa e pulsante**, em tom menor, ~120 batidas por minuto, com baixo marcado, percussão de tambores e um sintetizador metálico. Mais urgente que a Medieval.
- **Fênix (a luta):** mais rápida (~150 bpm), com cordas agudas e tambores martelados.

## 8. O que preciso que você decida
1. **A mecânica** (lava, plataformas que afundam e gêiseres) como está, ou com mudanças?
2. **A lava tira 1 vida e te devolve ao chão seguro**, ou prefere morte instantânea (mais difícil)?
3. **Os 3 inimigos e a Fênix:** aprova os padrões?
4. **As 2 folhas de arte** (6.1 e 6.2): quando puder, gere e me mande.
5. **O cenário:** Kenney ou ChatGPT?
6. **A música:** sugestão aprovada?

## 9. Respostas do Leonardo (15/12/2026)
1. **Mecânica:** aprovada, com um pedido: o **cenário de fundo é um vulcão** (um vulcão grande ao longe, com lava e fumaça, nas camadas do fundo).
2. **Lava:** a opção 1: tira 1 coração e **devolve ao último chão seguro**.
3. **Inimigos e Fênix:** aprovados.
4. **Cenário:** ele vai adaptar depois, aqui no chat (o prompt do fundo com o vulcão sai quando chegar a parte do cenário).
5. **Música:** mais **enigmática** (misteriosa): tom menor, notas espaçadas, eco e um motivo que se repete, em vez de marcha pulsante. A da Fênix continua mais tensa.
