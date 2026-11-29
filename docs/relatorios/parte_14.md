# Relatório: Parte 14, a arte de Angel e Dark (e os ajustes da Parte 13)
Data: 29/11/2026 | Branch: `parte-14-sprites`

## O que foi pedido
- **Os sprites de Angel e Dark** no lugar dos retângulos. Você gerou as folhas no ChatGPT a partir das fichas, e eu recortei e encaixei no jogo.
- **Junto**, os 2 ajustes que você pediu depois da Parte 13:
  1. a **moita do começo mais afastada da árvore**, porque os dois verdes colados ficavam estranhos;
  2. o **raio do Dark tostando o inimigo**, para dar mais realismo.

## Como ficou

| Angel soltando a luz (com as asas) | Dark na supervelocidade (rastro com o desenho dele) |
|---|---|
| ![angel](imagens/parte_14_angel.png) | ![dark](imagens/parte_14_dark.png) |

| A moita, agora longe das árvores | O Dark como sombra passando pela toca |
|---|---|
| ![moita](imagens/parte_14_moita.png) | ![sombra](imagens/parte_14_sombra.png) |

**Os quadros já no tamanho do jogo** (ampliados 2 vezes aqui):

![folha da angel](imagens/parte_14_folha_angel.png)
![folha do dark](imagens/parte_14_folha_dark.png)

**Tostado pelo raio, do choque até a cinza** (em cima o javali, embaixo a vespa):

![tostado](imagens/parte_14_tostado.png)

## 1. Os sprites

### De onde vêm
- As 2 folhas que você gerou estão em `docs/conceitos/angel_sprites_v1.png` e `dark_sprites_v1.png`. São as originais, grandes, e não vão para o jogo.
- O **`scripts/recortar_sprites.py`** lê as folhas e monta as do jogo em `assets/imagens/personagens/` (um PNG pequeno e um TOML dizendo onde está cada quadro).
- Se um dia você gerar uma **v2**, é só trocar a imagem e rodar o script de novo:
  ```
  uv run python scripts/recortar_sprites.py
  ```

### Como o recorte funciona
1. **Tudo que é quase magenta vira fundo.** A imagem da IA não tem um magenta exato (varia um pouco de pixel para pixel), então o script aceita uma faixa de tons.
2. **Cada quadro é um retângulo da folha.** Achei os retângulos com uma busca automática pelos pedaços que não são magenta e conferi um por um.
3. **Os efeitos que a IA desenhou junto foram cortados:** o feixe de luz, o raio e as estrelinhas do dano. O jogo já desenha os efeitos dele (da Parte 11), e com eles na arte o ataque apareceria duas vezes.
4. **Reduzir para o tamanho do jogo:** o "parado" fica com 54 px de altura (o corpo tem 48; o cabelo passa um pouco). A borda que sobra da redução vira um **contorno escuro**, que ajuda o personagem a se destacar do fundo.
5. O fundo volta a ser o **magenta puro**, que o jogo usa como "vazio". Sem transparência por pixel, o desenho continua rápido na web (a regra da Parte 9).

### As animações
| Animação | Quadros | Quando aparece |
|---|---|---|
| Parado | 4 | Respirando, 4 quadros por segundo |
| Correndo | 6 | 12 quadros por segundo. Mais devagar ou na supervelocidade, as pernas acompanham a velocidade. |
| Pulo | 2 | Um subindo e um caindo |
| Ataque 1 e ataque 2 | 3 cada | Prepara, solta e segura, em 0,24 s. Depois volta ao que estava fazendo. |
| Pendurado | 1 | No cipó, com as mãos no ponto em que ele segura |
| Dano | 1 | Durante o empurrão de quem levou dano |
| Sombra (só o Dark) | 2 | Rastejando. Só mexe enquanto ele anda. |

- **Virado para a esquerda:** o quadro é espelhado. Cada quadro é espelhado só uma vez, e o jogo guarda o resultado.
- **Os pés do desenho ficam nos pés do corpo.** O corpo que bate nas coisas continua o mesmo (32×48), então nada muda no controle, nos pulos ou nas colisões.
- Os números ficam em `config/personagens.toml`, no bloco `[animacao]`.

### Os efeitos de poder, agora com o desenho
- **Angel:**
  - as asas de luz continuam;
  - na **inteligência**, ela ganha a **auréola** da ficha. Antes eram os olhos acesos, que no sprite ficariam perdidos.
- **Dark:**
  - a aura violeta agora é um **contorno com a forma dele**, e não mais um retângulo;
  - o **rastro** da supervelocidade também é feito com o desenho dele.

## 2. A moita mais afastada
- A moita **subiu para o 1º platô** (colunas 19-20 do Tiled), com **2 blocos de folga** até a árvore.
- Antes ela ficava colada na copa, logo depois da 2ª árvore.
- No chão do começo não havia espaço. Entre a árvore e o platô só cabem 3 colunas. Nesse espaço, o teletransporte da Angel bateria no degrau do platô, e ela não teria onde aparecer do outro lado.
- Ela tem o mesmo formato de antes: 2×4 blocos e a toca de 1 bloco embaixo. Os testes da Parte 13 (alta demais para pular, toca para a sombra, cabe no teletransporte) passaram sem mudança, só com a posição nova.
- A plantinha que estava no lugar novo foi para o chão onde a moita ficava. Os 3 orbes que estavam embaixo dela foram para depois dela.
- **No Dark:** ele precisa pular para o platô **antes** de virar sombra, porque a sombra não pula. Do platô em diante, é só segurar a sombra e andar.

## 3. O raio do Dark tosta
O raio agora **tosta** o inimigo, e cada ataque tem a sua queda:
- o **pisão amassa**;
- o **soco joga longe**;
- o **buraco negro suga**;
- o **raio tosta**, em 1 segundo:

| Momento | O que aparece |
|---|---|
| Começo | **Choque:** o corpo treme e faíscas roxas (a cor do raio) passam por ele |
| Logo depois | O corpo **escurece até ficar tostado**, soltando **fumaça** |
| Fim | **Desmancha em cinza** de cima para baixo e fica um montinho no chão |

- **A vespa tostada cai** até o chão antes de virar cinza. Ela não fica parada no ar.
- Cores e tempo em `config/inimigos.toml` (`tempo_tostado`, `cor_tostado`, `cor_fumaca`).
- **Na Árvore Anciã, o raio não muda nada:** ela só perde vida, como antes. Uma árvore tostando inteira não combinaria com a purificação.

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **258 de 258 passando** (eram 240). São 18 novos, em `tests/test_sprites.py`.
- **As folhas:**
  - cada folha tem todas as animações, com o número certo de quadros;
  - o sprite tem quase o tamanho do corpo e não usa transparência por pixel;
  - cada PNG tem menos de 120 KB;
  - o quadro para a esquerda é o espelho do da direita.
- **Qual quadro aparece:**
  - parado respira (os 4 quadros em 1 s) e correndo troca para a corrida;
  - pulo subindo e caindo;
  - o ataque mostra os 3 quadros e volta;
  - dano no empurrão, e pendurado com as mãos no cipó;
  - a sombra do Dark só mexe enquanto ele anda;
  - os pés do desenho ficam nos pés do corpo;
  - desenha tudo (rastro, aura, auréola, sombra) com os dois personagens.
- **O tostado:**
  - o raio tosta e o soco não;
  - o inimigo fica tostado por um tempo e depois some;
  - a vespa tostada cai e para no chão;
  - javali, vespa e planta desenham do choque até a cinza.
- **Mapa:** os testes da moita e de "tudo alcançável com a Angel e com o Dark" passam com a moita no lugar novo.
- **Jogo rodado sem janela, na Floresta de verdade:** as imagens acima. O Dark sobe no platô, passa pela toca como sombra e levanta do outro lado.
- **Desempenho (PC):** um quadro com o Dark na supervelocidade (o rastro) leva 1,9 ms. Na Parte 13, a luta levava 2,0 ms.
- **Versão web:** `scripts/montar_web.py` montou sem erro. O pacote foi de **84 KB para 236 KB**, por causa das 2 folhas (cerca de 73 KB cada). Ainda é pequeno para o navegador. Não testei no navegador.

## Problemas encontrados
1. **A IA desenhou efeitos dentro dos quadros**, apesar de o pedido dizer para não desenhar: o feixe de luz, o raio e as estrelinhas. Cortei no recorte. Nos ataques, a largura de cada quadro vai só até a mão.
2. **Borda rosada ao reduzir.** Na redução, o magenta se mistura com a borda do desenho. Agora o fundo vira transparente e escuro antes da redução, então a mistura vira um contorno escuro.
3. **A vespa tostada atravessava o chão**, porque ela já tinha a própria queda (a do pisão). Quando está tostada, ela usa a queda nova, que para no chão.
4. **A moita não cabia longe da árvore no chão do começo** (ver a seção 2). Por isso ela foi para o platô.

## Decisões que tomei sozinho (para você revisar)
- **A moita foi para o platô**, e não para outro lugar do chão (ver a seção 2).
- **O sprite fica um pouco maior que o corpo** (54 px contra 48), por causa do cabelo. O corpo que bate nas coisas não mudou.
- **Os inimigos e a árvore continuam desenhados por código.** Esta parte cuidou só de Angel e Dark. Os inimigos podem ser a próxima leva de sprites.
- **O Apollo** (o golden) ainda não entrou, como combinado.
- **As folhas originais ficam em `docs/conceitos/`** (cerca de 900 KB cada). Assim não vão para a web, porque o script da versão web só leva `assets/`.

## Arquivos
- **Novos:**
  - `jogo/personagens/sprites.py` (lê a folha e guarda os quadros, os espelhados e as silhuetas);
  - `scripts/recortar_sprites.py`;
  - `assets/imagens/personagens/angel.png`, `angel.toml`, `dark.png` e `dark.toml`;
  - `docs/conceitos/angel_sprites_v1.png` e `dark_sprites_v1.png` (as que você gerou);
  - `tests/test_sprites.py`;
  - capturas em `docs/relatorios/imagens/parte_14_*.png`;
  - este relatório.
- **Alterados:**
  - `jogo/personagens/personagem.py` (escolhe o quadro e desenha o sprite);
  - `angel.py` (auréola) e `dark.py` (sombra, aura e rastro com o desenho);
  - `jogo/inimigos/inimigo.py` e `vespa.py` (o tostado);
  - `jogo/personagens/habilidades/golpes.py` (o raio pede `tostar=True`);
  - `config/personagens.toml` (`[animacao]`) e `config/inimigos.toml` (o tostado);
  - `assets/mapas/01_floresta.tmx` (a moita no platô, a plantinha e os orbes);
  - `docs/05_personagens.md` (as regras do pedido das folhas, para a v2);
  - `tests/test_fase.py` e `tests/test_ataques.py`.

## Para debater
1. **Os sprites agradam no jogo?** Se algum quadro ficou estranho em movimento, dá para pedir só aquele ao ChatGPT e rodar o script de novo.
2. **A moita no platô:** se preferir outro lugar, é só mover os blocos na camada `moita` do Tiled. Os testes avisam se ficar impossível de passar.
3. **Próxima: Parte 15, som e música** (o plano combinado). Os sprites dos inimigos e da árvore podem entrar numa parte própria, depois.
