# Relatório: Parte 13, o sub-chefe Árvore Anciã (e a moita no lugar do tronco)
Data: 29/11/2026 | Branch: `parte-13-arvore-ancia`

## O que foi pedido
- **Trocar o tronco gigante do começo** (Parte 12) por um obstáculo que combine com o cenário e tenha um tamanho proporcional.
- **O sub-chefe da Floresta: a Árvore Anciã corrompida** (docs/04): raízes saem do chão onde o jogador está (o chão treme antes) e frutos caem em arco. Sub-chefe em **2 etapas** (com metade da vida, muda o padrão). Ao vencer, a guardiã é **purificada**.

## Como ficou

| A moita no lugar do tronco | A luta: a raiz saindo do chão |
|---|---|
| ![moita](imagens/parte_13_moita.png) | ![raiz](imagens/parte_13_raiz.png) |

| Etapa 2: 3 frutos em leque | Purificando |
|---|---|
| ![etapa 2](imagens/parte_13_etapa2.png) | ![purificando](imagens/parte_13_purificando.png) |

![purificada](imagens/parte_13_purificada.png)

## 1. A moita no lugar do tronco
- O tronco ia do chão até o céu (26 blocos) e não combinava com as árvores da fase. A moita tem **2 blocos de largura e 4 de altura**, o mesmo tamanho das copas.
- É feita com **os mesmos blocos de folhagem das copas** da Kenney, então combina com as árvores ao lado.
- Embaixo dela fica uma **toca** de 1 bloco: o caminho do Dark como sombra.
- Continua sendo um obstáculo de poder:
  - é **alta demais para pular** (o topo fica acima do pulo mais alto, com 1 bloco de folga);
  - **a Angel se teletransporta** através dela (2 blocos cabem no teletransporte);
  - **o Dark passa pela toca** como sombra.
- No Tiled, a camada `troncos` virou `moita` (continua com `parede = true`).

## 2. A Árvore Anciã

### A arena
- A fase ganhou **uma tela a mais no fim** (27 colunas): é a arena. A **bandeira foi para depois da árvore** e só vale depois que ela é purificada.
- **2º checkpoint** onde a bandeira estava, logo antes da arena: perdeu para o chefe, recomeça perto dele (o "recomeço rápido" do docs/04).
- Ao entrar, a arena **fecha**: uma parede de espinhos roxos (a corrupção) aparece na entrada. Ela abre quando a árvore é purificada, ou se o jogador perder a vida.
- **A câmera mostra a arena inteira** durante a luta. Assim o jogador sempre vê a árvore, as raízes e os frutos.
- **2 degraus** no meio da arena: servem para subir, fugir e atirar por cima (o ataque sai na altura do peito, e o degrau bloqueia quem fica atrás dele).

### Como ela luta
Ela não anda: fica no fim da arena e **alterna** dois ataques, sempre com aviso antes (a regra do jogo):

| Ataque | Aviso | O ataque | Etapa 2 (metade da vida) |
|---|---|---|---|
| **Raízes** | O **chão treme** onde o jogador está: rachadura e pedrinhas pulando, e a tela treme de leve. Os olhos dela piscam amarelo. | Uma raiz pontuda sai **dali** (do chão embaixo do jogador, até em cima de um degrau). | Aviso mais curto e **2 raízes**: a 2ª sai do lado oposto à árvore, para onde o jogador tenderia a fugir. |
| **Frutos** | A **copa sacode**. | Um fruto em **arco** que cai em cima do jogador. | **3 frutos em leque**: um antes, um nele e um depois. |

- **Encostar no tronco machuca.**
- Entre um ataque e o próximo, ela descansa (1,3 s na etapa 1; 0,8 s na etapa 2).

### Vida e dano
- **20 de vida**, numa barra no alto da tela, com uma marca no meio (onde começa a etapa 2).
- Ela usa o **dano** que cada ataque já tinha desde a Parte 11:

| Ataque | Dano |
|---|---|
| Luz (Angel) | 1 |
| Força (Angel) | 2 |
| Raio (Dark) | 2 |
| Escuridão (Dark) | 3 |

- Depois de cada golpe ela **pisca** por 0,25 s e não leva outro nesse tempo. Isso evita que um ataque conte várias vezes.

### Purificação
- Com a vida em 0, ela **para de atacar**. Em 2,5 s, o tronco e a copa passam de roxo para marrom e verde, flores brancas e rosas aparecem e brilhos sobem.
- Aparece a mensagem **"A Árvore Anciã foi purificada!"**.
- No fim, ela fica **sorrindo, de olhos fechados**, e a arena abre. A bandeira passa a valer.
- **Perdeu a vida na luta:** a árvore volta com a vida cheia e o jogador recomeça no 2º checkpoint.

## Como o código está organizado
- `jogo/inimigos/chefes/arvore_ancia.py`: a árvore e as raízes. Fica na pasta que você definiu para os chefes (docs/08).
- Ela recebe os golpes de Angel e Dark **pela mesma porta dos inimigos** (`levar_golpe`). Os golpes não precisaram mudar: o raio, a luz, o soco e o buraco negro já funcionam nela.
- Os frutos são **projéteis**, como as sementes da planta (a classe `Projetil` da Parte 7, com gravidade).
- No Tiled, a árvore é um retângulo **`arvore_ancia`** (o corpo) e a luta é um retângulo **`arena`**.
- Números em **`config/chefes.toml`** (vida, avisos, pausas, raízes e frutos de cada etapa, cores).

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **240 de 240 passando** (eram 220). São 20 novos.
- **Árvore (`tests/test_chefe.py`):**
  - dormindo, não ataca e não leva golpe;
  - o golpe desconta o dano e ela pisca (o 2º golpe no mesmo instante não conta);
  - metade da vida = etapa 2; vida 0 = purificando, e depois purificada (sem machucar mais);
  - a raiz **avisa antes, sem machucar**, e depois sai **embaixo do jogador**;
  - a raiz sai do chão que está embaixo, mesmo num degrau;
  - na etapa 2 saem 2 raízes, a 2ª do lado de fora;
  - o fruto **cai a menos de 30 px do jogador**; na etapa 2 são 3, em leque;
  - ela alterna raiz e fruto;
  - **na cena:**
    - entrar na arena acorda a árvore e fecha a saída;
    - a bandeira só vale depois de purificar;
    - perder a vida reinicia a árvore e abre a arena;
    - encostar no tronco machuca;
    - a purificação mostra a mensagem e abre a arena;
    - na luta, a câmera mostra a arena inteira;
  - **dá para vencer com os dois, só com os ataques:** parada a 250 px e atacando sempre que pode, **a Angel purifica a árvore em ~23 s** e **o Dark em ~14 s**;
  - desenha em todos os estados.
- **Mapa (`tests/test_fase.py`):**
  - a moita é alta demais para pular e do tamanho das copas;
  - sem poderes ela fecha o caminho;
  - ela tem a toca para a sombra e cabe no teletransporte;
  - 2 checkpoints (o do meio e o de antes da arena);
  - tudo, inclusive a arena, alcançável com a Angel e com o Dark.
- **Jogo rodado sem janela, na Floresta de verdade:**
  - a Angel se teletransporta pela moita e o Dark passa pela toca;
  - do 2º checkpoint até a arena, ela fecha e a árvore acorda;
  - raízes, frutos e etapa 2 (as imagens);
  - o golpe final, a purificação e a bandeira concluindo a fase.
- **Desempenho (PC):** um quadro na luta (etapa 2, com raízes e frutos) leva 2,0 ms.
- **Versão web:** `scripts/montar_web.py` montou sem erro. O pacote tem **84 KB** (era 76).

## Problemas encontrados
1. **A árvore ficava fora da tela.** A câmera seguia o jogador e olhava para a frente dele. Agora, com a arena fechada, ela só enquadra a arena.
2. **A mensagem "purificada" ficava em cima da ajuda do HUD.** Desceu um pouco.
3. **As plataformas da arena estavam altas demais.** Na linha 24, ficavam a 108 px do chão, e o pulo com a margem alcança 90. Viraram degraus maciços na linha 25.
4. **Pasta errada no começo.** Eu tinha criado `jogo/chefes/`, mas a estrutura combinada (docs/08) diz `jogo/inimigos/chefes/`, que já existia vazia desde a Parte 1. A árvore foi para lá.
5. **Falso alarme no golpe final da simulação.** A luz batia no degrau entre a Angel e a árvore. Era o lugar onde o script a colocou, não um defeito.

## Decisões que tomei sozinho (para você revisar)
- **A árvore não herda de `Inimigo`.** O docs/08 diz "Chefe herda de Inimigo", mas o `Inimigo` de hoje é feito para quem anda, cai e tem território (gravidade, patrulha, pisão). A árvore não faz nada disso. Ela tem a **mesma interface** (`vivo`, `rect`, `levar_golpe`, `machuca`), e é isso que a cena e os golpes usam. Se quiser seguir à risca, dá para criar uma classe base de chefe que herde de `Inimigo` quando vier o 2º chefe.
- **Pisão não machuca a árvore** (ela é alta demais). Só os ataques.
- **Vida 20.** Com 24, a Angel levava ~29 s só atacando, sem contar os desvios.
- **Os frutos não caem quando a árvore é purificada no meio do arco.** Eles terminam o voo (eram projéteis já soltos).
- **Sem cena de "purificação" separada:** é dentro da própria luta (2,5 s), sem tirar o controle do jogador.

## Arquivos
- **Novos:**
  - `jogo/inimigos/chefes/arvore_ancia.py`;
  - `config/chefes.toml`;
  - `tests/test_chefe.py`;
  - capturas em `docs/relatorios/imagens/parte_13_*.png`;
  - este relatório.
- **Alterados:**
  - `assets/mapas/01_floresta.tmx` (moita, arena com +27 colunas, degraus, bandeira, 2º checkpoint, árvore);
  - `jogo/inimigos/chefes/__init__.py` (os tipos de chefe);
  - `jogo/cenas/cena_fase.py` (arena, parede de espinhos, luta, câmera, bandeira, mensagem);
  - `jogo/fases/fase.py` e `carregador_fases.py` (`arvore_ancia` e `arena` vindos do Tiled);
  - `jogo/fases/camera.py` (`limitar` virou público, para a cena usar);
  - `jogo/interface/hud.py` (barra de vida do chefe);
  - `tests/test_fase.py` e `tests/test_cenas.py`.
- **Arte e som:** nada novo. A árvore é desenhada por código. Vira sprite na Parte 14, e o som vem na Parte 15.

## Para debater
1. **A dificuldade da luta:** 20 de vida, avisos de 0,9 s (raiz) e 0,6 s (frutos) na etapa 1. Jogando, dá para sentir se está fácil ou difícil.
2. **A moita agrada?** Se preferir outro visual (uma pedra grande, um tronco caído), é só trocar os blocos na camada `moita`.
3. **A "cena curta" da purificação** (docs/04) hoje é a árvore mudando de cor com a mensagem. Quando houver diálogos com retratos, dá para a guardiã agradecer.
4. **Próxima: Parte 14, a arte dos personagens.** Vamos precisar combinar de onde vêm os sprites (por exemplo, você gera no ChatGPT a partir das fichas e eu recorto, ou eu desenho em pixel art por código).
