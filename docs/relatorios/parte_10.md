# Relatório: Parte 10, galhos, galho podre e cipós na Floresta 1
Data: 29/11/2026 | Branch: `parte-10-cipos`

## O que foi pedido
- **Novos obstáculos** e a mecânica de cenário da Floresta: **cipós para balançar** (docs/04: "pulos, galhos, cipós para balançar").
- Ficou comigo: como o cipó funciona, quais obstáculos, e onde eles ficam no mapa.
- Mesmas regras das outras partes: números no `config/` (TOML), posições no Tiled, teste de alcance estendido, testes, Ruff, web leve.

## Como ficou

| O galho (ensinar) | O cipó de ensinar |
|---|---|
| ![galho](imagens/parte_10_galho.png) | ![cipó de ensinar](imagens/parte_10_cipo_ensinar.png) |

| O buraco que só se passa de cipó | O galho podre, tremendo |
|---|---|
| ![cipó no buraco largo](imagens/parte_10_cipo_buraco.png) | ![galho podre](imagens/parte_10_galho_podre.png) |

## O que foi feito

### 1. Galho (plataforma de mão única)
- O personagem **pisa em cima** do galho, mas **atravessa por baixo**: pula "através" dele e fica em cima.
- Em cima do galho, anda e pula normalmente. Saindo da ponta, cai.
- Só o personagem usa o galho. Inimigos e sementes passam por ele (o javali continua no chão).
- Arte da Kenney que já estava no repo: **tronco com galho** (bloco 139), **meio** (120) e **ponta** (140).

### 2. Galho podre (o obstáculo novo)
- Igual ao galho, mas **aguenta só um instante**: pisou, ele **treme** por 0,45 s (o aviso), **cai** e volta ao lugar 3 s depois.
- Quem passa correndo atravessa. Quem **para em cima** cai junto.
- Ele é mais **escuro** que o galho comum, para o jogador aprender a diferença de longe.
- Ao perder uma vida, ele volta ao lugar (como os inimigos: o trecho recomeça igual).

### 3. Cipó
- É um **pêndulo** preso numa âncora (uma folhagem lá no alto).
- **Agarrar:** encostar no cipó **no ar**. O personagem agarra onde encostou, e a **velocidade da corrida vira embalo**: quem chega correndo já sai balançando.
- **Embalar:** segurar a direção **em que o cipó já está indo** empurra o balanço, como num balanço de parquinho. Assim, segurar uma direção só vai ganhando embalo para aquele lado.
- **Soltar:** apertar **pulo**. O personagem sai com a velocidade do balanço e um impulso para cima, e **mantém o embalo no ar** até pousar (puxar para o lado contrário freia).
- Logo depois de soltar, ele não agarra de novo por 0,3 s (senão grudaria no mesmo cipó).
- **Levar dano pendurado** derruba do cipó.
- Se o balanço bate numa parede, o cipó para ali (o personagem nunca entra no chão).
- Parado, o cipó **balança de leve** com uma "brisa": mostra que dá para pegar.
- Desenhado por código: linha verde com contorno escuro e folhinhas alternando de lado. Sem transparência, leve na web.
- A ajuda do HUD agora diz: "Espaço/W: pular **(e soltar o cipó)**".

### 4. No Tiled
- **Camada de blocos com `galho = true`** (`galhos`): galho comum. Pinta-se o galho com os blocos da Kenney, como qualquer chão.
- **Camada de blocos com `podre = true`** (`galhos_podres`): **cada trecho seguido de blocos vira um galho podre**, e os blocos pintados são o desenho dele. Para pôr outro galho podre, basta pintar.
- **Linha `cipo`** (2 pontas) na camada `objetos`: a primeira ponta é onde ele está preso, a segunda é a ponta dele parado. O tamanho do cipó é essa distância.

## Por quê (as decisões que eram minhas)

### Ensinar → testar → surpreender (regra do docs/04)

| Etapa | Onde | O que acontece |
|---|---|---|
| **Ensinar o galho** | Tela 1, primeira árvore | Um galho sai do tronco, **em cima** do caminho. 3 orbes em cima dele convidam a pular através. Quem anda embaixo passa sem encostar. |
| **Ensinar o cipó** | Tela 2, água das colunas 57–59 | Um cipó em cima de uma água **que ainda dá para pular sem ele**. Quem pula normalmente agarra o cipó no meio do caminho e descobre o balanço **sem risco**. |
| **Testar o cipó** | Tela 4, logo depois do checkpoint | A água das colunas 96–98 virou um **buraco de 92 a 98** (252 px). O pulo (179 px no máximo) não passa: **só com o cipó**. 5 orbes desenham o caminho do balanço. |
| **Surpreender** | Tela 5, no fim | O vão entre as plataformas altas ficou maior (125–129). Encostado na plataforma da direita, um **galho podre**. Quem pula correndo pousa nele e segue. Quem hesita (o javali está logo à frente) cai com ele. |

### Por que o cipó tem esses números
- **O cipó fica perto da borda de onde se pula** (126 px). No meio do buraco, o pulo já estaria descendo antes de chegar nele.
- **Embalo da corrida vira balanço** e **velocidade de saída limitada a 420 px/s.** Na simulação, quem solta entre 5° e 65° pousa de 2 a 6 blocos depois do buraco. Com 560 px/s, era longe demais.
- **Só empurra a favor do movimento:** o controle é intuitivo (segurar para onde quer ir) e não dá para ficar parado no ar inclinado, o que aconteceria com um empurrão constante.

### Por que o galho podre fica encostado na plataforma da direita
Na primeira versão, ele ficava no meio do vão. A simulação mostrou que quem pula **correndo da borda** passa por cima dele e cai entre o galho e a plataforma (faltava 1 px). Era uma armadilha injusta. Encostado na plataforma, o pulo natural pousa nele.

## Mudanças no mapa (confira, por favor)
- **Camadas novas:** `galhos` (com `galho = true`) e `galhos_podres` (com `podre = true`).
- **Galho:** colunas 25–26, linha 23 (camada `galhos`). O tronco da árvore em (24, 23) virou o bloco "tronco com galho" (139) na `decoracao`.
- **Cipó de ensinar:** âncora na coluna 58,5, linha 20, com 5 blocos de comprimento. Folhagem (78, 79, 80) na `decoracao`, linha 19, colunas 57–59.
- **Buraco largo:** colunas 92–95, linhas 27–29, viraram água (`chao` e `agua`). A borda direita do chão foi para a coluna 91. Cipó na coluna 95, com âncora na linha 19 e 5,5 blocos. Folhagem (78, 80) na linha 18, colunas 94–95.
- **Vão do fim:** colunas 128–129, linhas 25–29, viraram vão e água. A borda da plataforma foi para a coluna 130. **Galho podre** nas colunas 127–129, linha 25 (camada `galhos_podres`).
- **Javali do fim:** foi da coluna 127 (9 blocos) para a coluna 130 (6 blocos), para ficar na plataforma. Ele continua na tela 5, como foi combinado na Parte 6.
- **Orbes (continuam 100):** a fileira de 6 do primeiro platô virou 3 no platô + 3 **em cima do galho**. As 5 que estavam no chão que virou buraco foram para **o caminho do balanço**.

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **175 de 175 passando** (eram 151). São 24 novos.
- **Alcance (extensão do BFS, em `tests/test_fase.py`):**
  - **o cipó virou um "lugar" no BFS.** Chega-se nele pulando de um chão (o corpo encosta no cipó). Dele, chega-se aos chãos onde **a simulação do balanço pousa**. A simulação usa a física de verdade: agarra o cipó **parado** (o pior caso, sem o embalo da corrida), embala para cada lado e experimenta soltar a cada 4 quadros, com a margem de 85% na distância. Vale só o que funciona **com Angel e com Dark**;
  - toda superfície, toda orbe e todo secreto continuam alcançáveis;
  - **sem os cipós, a segunda metade da fase fica inalcançável** (11 das 26 superfícies). O cipó é obrigatório;
  - **sem o galho podre, o fim da fase fica inalcançável** (5 superfícies);
  - cada cipó se alcança pulando e leva para a frente;
  - pendurado parado, o personagem não encosta no chão nem na água;
  - o galho de ensinar fica a um pulo do chão, e a cabeça de quem anda embaixo passa abaixo do desenho dele.
- **Física e regras (`tests/test_cenario.py`):**
  - galho: pula atravessando e pousa em cima; anda e pula em cima; sai da ponta e cai;
  - galho podre: treme, cai no tempo certo e volta; na cena, cai debaixo de quem fica parado, e ele perde 1 vida; ao perder a vida, o galho volta;
  - o desenho escuro do galho podre **não mostra o "vazio"** (cor-chave) e não usa transparência por pixel;
  - cipó: parado fica quase reto; agarrar transforma a corrida em balanço; segurar a direção embala; sem empurrar ele vai parando; não passa do ângulo máximo; agarra onde encostou;
  - **um buraco largo demais para o pulo se atravessa de cipó**, com Angel e com Dark (correndo, pulando, agarrando, embalando e soltando, com os comandos de tecla). O mesmo buraco **sem o cipó** derruba;
  - soltar leva o embalo e não agarra de novo na hora; levar dano derruba do cipó; o balanço que bate numa parede para; perder a vida solta e endireita o cipó.
- **Jogo rodado sem janela, na Floresta de verdade** (com os comandos de tecla):
  - os dois cipós atravessam, com Angel e com Dark;
  - pular no buraco largo **antes** do cipó derruba;
  - o galho segura quem pula por baixo;
  - o galho podre: correndo, passa; parado, cai.
- **Desempenho (PC):** os cipós e o galho podre custam **0,04 ms** por quadro. O quadro inteiro fica entre 2,5 e 3,4 ms.
- **Versão web:** `scripts/montar_web.py` montou sem erro. O pacote tem **62 KB** (era 54), e os arquivos novos estão nele.

## Problemas encontrados
1. **Galho podre no meio do vão era injusto** (explicado acima). A simulação mostrou o problema, e o galho foi encostado na plataforma.
2. **Galho podre de 2 blocos ficava invisível:** as duas pontas da Kenney juntas viram um toco de meio bloco, e o resto da área de pisar não aparecia. Agora são 3 blocos (ponta, meio, ponta).
3. **O primeiro vão que tentei (122–127)** encostaria os espinhos e a planta na borda. Voltei para 125–129.
4. **Escurecer o galho estragava o "vazio".** Multiplicar a cor muda também o rosa da cor-chave. Resolvido com uma máscara: só o desenho escurece.

## Decisões que tomei sozinho (para você revisar)
- **Agarrar é automático** ao encostar no ar, sem botão. É o jeito mais simples para quem está aprendendo, e no "ensinar" isso ajuda a descobrir o cipó.
- **Não dá para descer do galho** (não existe tecla "para baixo" no jogo). Hoje não faz falta: o galho fica em cima do caminho.
- **O galho podre conta como apoio no teste de alcance.** Com 0,45 s de tremor, dá tempo de pular de novo.
- **O vão do fim (180 px) dá para pular sem o galho podre** se o jogador for muito preciso (o pulo máximo é ~211 px, contando o tempo de coiote). Pela regra dos 85%, o teste considera que não dá. Quem é bom pode arriscar.
- **O javali do fim ficou com 6 blocos de território** (eram 9), para continuar na tela 5.
- **A âncora do cipó é uma folhagem "solta" no alto.** Faz parecer que o galho vem de uma árvore fora da tela.

## Arquivos
- **Novos:**
  - `jogo/cenario/` (`cipo.py`, `galho_podre.py`);
  - `config/cenario.toml`;
  - `tests/test_cenario.py`;
  - capturas em `docs/relatorios/imagens/parte_10_*.png`;
  - este relatório.
- **Alterados:**
  - `assets/mapas/01_floresta.tmx` (galho, galho podre, cipós, buraco largo, vão do fim, javali, orbes);
  - `jogo/personagens/personagem.py` (galho de mão única, agarrar, balançar, soltar, embalo);
  - `jogo/fases/fase.py` e `jogo/fases/carregador_fases.py` (galhos, galhos podres e cipós vindos do Tiled);
  - `jogo/cenas/cena_fase.py` (cria, atualiza, reinicia e desenha as peças; ajuda do HUD);
  - `tests/test_fase.py` (BFS com cipós).
- **Arte:** nada novo. Galhos e folhagem são da folha da Kenney que já estava no repo; o cipó é desenhado por código.

## Para debater
1. **Agarrar automático ou com botão?** Automático é mais fácil; com botão dá mais controle a quem só quer pular por cima.
2. **O cipó joga longe?** Soltando cedo, pousa ~2 blocos depois do buraco; soltando tarde, ~6. Dá para encurtar no `config/cenario.toml` (`velocidade_soltar_max`).
3. **O galho podre está justo?** 0,45 s de tremor e volta em 3 s. Quer que ele **não volte** (só no recomeço do trecho)?
4. **Mais galhos?** Hoje há um só, para ensinar. Na próxima fase de mapa (ou na Árvore Anciã), dá para usar galhos para subir.
5. **Arte:** o cipó e a folhagem da âncora são provisórios (código e blocos da Kenney). Se quiser uma arte própria para eles, entra na lista de pedidos de arte.
