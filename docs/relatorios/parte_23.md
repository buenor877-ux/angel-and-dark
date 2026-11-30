# Relatório: Parte 23, o mapa da Fase 2 (Medieval) e o fundo de castelos
Data: 30/11/2026 | Branch: `parte-23-mapa-medieval` (feita em cima da `parte-22-inimigos-medievais`)

## O que foi pedido
O mapa da Fase 2, seguindo o desenho aprovado no docs/09:
- **7 telas, com 6 trechos**;
- os ventos (Parte 21) e os inimigos (Parte 22);
- **100 orbes, 3 secretos e 2 checkpoints**.

O cenário usa o mesmo pacote da Kenney da Floresta: chão com neve, tábuas e blocos de madeira, bandeiras e pinheiros. O fundo é novo: **picos nevados e castelos ao longe**. O General do Vento vem na Parte 24; por enquanto, a arena no fim é só chão e a bandeira.

| Portão: o vento de ensinar e o 1º cavaleiro | Muralha: arqueiros nas tábuas e a sala secreta |
|---|---|
| ![portão](imagens/parte_23_portao.png) | ![muralha](imagens/parte_23_muralha.png) |

| A ponte sobre o abismo, com vento contra | A torre: subida com vento que troca de lado e a gárgula |
|---|---|
| ![ponte](imagens/parte_23_ponte.png) | ![torre](imagens/parte_23_torre.png) |

| Inteligência da Angel: a corrente escondida aparece | A escolha: a Medieval liberada depois da Floresta |
|---|---|
| ![corrente](imagens/parte_23_corrente.png) | ![escolha](imagens/parte_23_escolha.png) |

## O caminho (o docs/09, como ficou)
| Trecho | Colunas | O que tem |
|---|---|---|
| 1. Portão | 0–31 | **Vento de ensinar**, num chão sem buraco: só atrapalha. O 1º **cavaleiro**, sozinho. |
| 2. Muralha | 32–60 | 1º checkpoint. 2 **arqueiros** em tábuas, espinhos e a **sala secreta**. |
| 3. Ponte | 61–87 | **Abismo** com 3 tábuas e **vento contra** soprando em cima: pular quando as bandeiras murcham. |
| 4. Torre | 88–118 | **Subida** pelas tábuas, com **vento que troca de lado**, a parede da torre, a **gárgula** do outro lado e o **mastro**. |
| 5. Telhados | 119–160 | **Dois caminhos.** Por cima: telhados, 1 arqueiro e um vão com vento contra. Por baixo: cavaleiro, **muro com fresta** (a sombra) e a 2ª gárgula. A **corrente escondida** e o 2º checkpoint. |
| 6. Topo da torre | 161–189 | A arena (com 2 degraus, como a da Árvore) e a bandeira. O General vem na Parte 24. |

## Os 3 secretos
| Secreto | Como pegar | Quem |
|---|---|---|
| **Sala da muralha** | A parede tem **4 blocos**, grossa demais para o teletransporte. Embaixo dela há uma **fresta**. | Só o **Dark**, como sombra |
| **Mastro** | Longe demais para o pulo do alto da torre: vai com o **vento a favor** (esperar a rajada), com o teletransporte ou com a supervelocidade | Os dois (e até sem poder, com o vento) |
| **Nicho da corrente** | Uma **corrente de ar escondida** leva até lá em cima. Só a **inteligência da Angel** mostra onde ela está. | A Angel acha. O Dark só se souber onde fica. |

## Um ajuste no vento (da Parte 21)
**Jogando a ponte sem janela, achei um problema.** Na Parte 21, o vento empurrava até quem estava **parado** no chão (200 px/s). Numa tábua de 3 blocos, esperar a rajada passar era ser jogado no abismo.

**Agora:**
- **parado no chão, o personagem firma os pés**, e o vento não o leva;
- **andando**, o vento atrapalha (contra) ou ajuda (a favor);
- **no ar**, o empurrão continua inteiro.

Assim, a ponte vira o que o docs/09 pediu: **esperar o vento parar e pular**.

## As tábuas são "de mão única"
**A primeira versão tinha um defeito que a busca de alcance pegou.** As tábuas ficavam 2 blocos acima do chão, e o vão embaixo delas (36 px) é menor que o corpo (48 px). Ninguém passava por baixo.

Na Floresta, as plataformas baixas são **galhos de mão única**, e as tábuas viraram a mesma coisa: **passa por baixo e pula através**. Elas ficam na camada `tabuas` do Tiled (com `galho = true`).

## Como o mapa foi feito
- `assets/mapas/02_medieval.tmx` usa a mesma folha da Kenney da Floresta. **Dá para abrir e editar no Tiled** como a Floresta.
  - **As camadas:**
    - `decoracao`;
    - `chao` (sólido);
    - `tabuas` (mão única);
    - `muralha` (parede: os muros da sala e da fresta);
    - `perigos`;
    - `objetos`.
  - **Os objetos:** os ventos, os inimigos, as orbes, os secretos, os checkpoints, o início e a chegada.
- Montei o mapa com um script, colocando cada bloco por coluna e linha, e conferi tudo com os testes. O script não foi para o projeto: daqui para frente, o arquivo do Tiled é o que vale.
- **O fundo** (`config/fases.toml`, `[02_medieval]`), do fundo para a frente:
  - céu de montanha, mais frio;
  - nuvens mais rápidas (é a fase do vento);
  - **picos nevados**;
  - **castelos ao longe**, um tipo novo de camada, `castelo`, desenhado por código: muralhas com ameias e torres de telhado pontudo com janelinhas;
  - uma montanha mais perto;
  - **neve caindo**.
- **O arqueiro não cai mais.** Ele fica onde foi posto, até em cima de uma tábua de mão única (que os inimigos não pisam).

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **365 de 365 passando** (eram 349). São 16 novos, em `tests/test_fase_medieval.py`, e 2 foram ajustados: o vento no chão parado e a escolha que agora abre na Medieval.
- **O mapa:**
  - 190 × 30 blocos (7 telas), nome "Medieval";
  - 100 orbes, 3 secretos e 2 checkpoints;
  - os 7 inimigos e os 6 ventos: o da torre troca de lado, e a corrente é escondida.
- **O alcance**, com a mesma busca da Floresta:
  - **com a Angel e com o Dark, dá para chegar em todo lugar**, menos no nicho da corrente (que a busca não sabe simular e é testado à parte), e **na bandeira**;
  - toda orbe é alcançável, e nenhum item fica dentro de bloco.
- **Os secretos:**
  - a sala tem fresta para a sombra, e a Angel não chega nela pelo teletransporte (também testei com ela encostada na parede: não entra);
  - o mastro não se alcança sem poder pela busca, mas com os poderes sim;
  - **jogando de verdade, sem poder nenhum:** esperando a rajada a favor e pulando do alto da torre, a Angel **pousa no mastro**;
  - **jogando de verdade:** a Angel sobe pela corrente escondida e **pega o secreto do nicho**.
- **A ponte, jogando de verdade:**
  - um robô que **espera o vento parar** atravessa com a Angel e com o Dark, sem cair (cerca de 5 s);
  - um robô que **pula sem olhar as bandeiras cai no abismo**. O desafio é real.
- **A fase desenha do começo ao fim**, com o fundo de castelos.
- **Desempenho:** um quadro na muralha, com 2 arqueiros atirando, leva **1,4 ms**.

## Decisões que tomei sozinho (para você revisar)
- **O castelo é de madeira** (os blocos que o pacote tem), e a pedra está só nos castelos do fundo. Se você escolher outro pacote ou blocos do ChatGPT, troco os blocos no Tiled.
- **Na sala secreta, só o Dark entra.** Os outros 2 secretos a Angel acha (o nicho, pela corrente) ou os dois pegam (o mastro).
- **O vento no chão parado** agora firma os pés (veja acima).
- **A arena no fim** fica pronta para o General do Vento (Parte 24). Até lá, a fase termina na bandeira.
