# Relatório: Parte 9, orbes e 3 itens secretos na Floresta 1
Data: 29/11/2026 | Branch: `parte-09-orbes`

## O que foi pedido
- **Orbes** espalhadas pela fase, com um **contador no HUD**.
- **100 orbes = 1 vida extra.** O contador volta a 0 e a vida soma em "Vidas: N".
- Um **feedback visual** simples ao pegar.
- **3 itens secretos por fase**, em lugares que pedem exploração (caminho alternativo, alto da fase, atrás do cenário). Mostrar quantos foram achados (ex.: 1/3).
- Ficou comigo: **quantas** orbes, **onde** ficam orbes e secretos, e o que acontece com eles **ao morrer, no checkpoint e no Game Over**.
- Números no `config/` (TOML), posições no Tiled (camada `objetos`), secretos com teste de alcance.

## Como ficou

| Começo da fase | O secreto do alto |
|---|---|
| ![início](imagens/parte_09_inicio.png) | ![alto](imagens/parte_09_secreto_alto.png) |

| Secreto atrás da folhagem | 100 orbes = +1 vida |
|---|---|
| ![folhagem](imagens/parte_09_secreto_folhagem.png) | ![vida extra](imagens/parte_09_vida_extra.png) |

![fase concluída](imagens/parte_09_concluida.png)

## O que foi feito

### 1. A orbe
- Bolinha **dourada com contorno escuro** e um reflexo claro, desenhada por código uma vez só. O contorno segue o estilo da Kenney.
- Ela **balança** 3 px para cima e para baixo. As vizinhas balançam um pouco defasadas, e a fileira parece uma onda.
- **Não confunde com o pólen** da Parte 8: o pólen tem 3 px, é branco e não tem contorno. A orbe tem 17 px. Um teste confere que ela tem pelo menos 4 vezes o tamanho do pólen.
- A área de coleta (24 px) é um pouco **maior que o desenho**: encostar de raspão já pega.

### 2. Feedback ao pegar
- **Orbe:** um anel que cresce e 4 faíscas que se afastam, em 0,3 s.
- **Secreto:** o mesmo estalo, maior e azul, e o texto **"Secreto 1/3!"** subindo da cabeça.
- **Centésima orbe:** o texto **"+1 VIDA!"** sobe da cabeça, e o HUD já mostra a vida nova.

Tudo é desenhado com linhas e círculos de cor cheia, sem transparência, para continuar leve na web.

### 3. O HUD e a tela final
- No canto direito: **orbe + "37/100"**, e **3 diamantes**. Achado fica azul; o que falta fica cinza (o mesmo truque da bandeira apagada).
- Na tela **"Fase concluída!"** aparece o resumo da fase: **"Orbes 64/100  Secretos 2/3"**.

### 4. No Tiled: uma linha vira uma fileira de orbes
Pôr 100 objetos um por um no Tiled seria trabalhoso e difícil de mexer depois. Por isso existem 2 jeitos:
- **`orbe`** (um ponto): uma orbe só;
- **`orbes`** (uma linha/polilinha) com a propriedade **`quantidade`**: espalha essa quantidade de orbes por igual ao longo da linha, de uma ponta à outra.

Uma fileira é uma linha reta. Um arco sobre um buraco é uma linha de 3 pontos (subida e descida). Para mover uma fileira, move-se **um objeto**. A fase inteira tem 32 linhas e 3 pontos soltos.

O secreto é um objeto-bloco **`secreto`** com o diamante da Kenney (bloco 67). No Tiled, você vê o diamante no lugar certo.

## Por quê (as decisões que eram minhas)

### Quantas orbes: exatamente 100 na Floresta 1
- **Quem pega tudo numa fase ganha exatamente 1 vida.** É uma regra fácil de entender e uma recompensa clara para quem explora.
- **Quem só passa pelo caminho principal pega umas 70 a 80 (estimativa minha)** e não ganha a vida nessa fase. Como o contador não zera ao morrer, a vida vem um pouco depois.
- **86 orbes ficam no caminho principal** (incluindo plataformas opcionais) e **14 nos caminhos dos secretos**. Ou seja, as 100 só saem explorando.
- Um teste garante que a Floresta tem **100 orbes e 3 secretos**. Se você mudar isso no Tiled de propósito, é só ajustar o teste.

### Onde ficam as orbes: elas ensinam o caminho
- **Fileira no começo** (5 orbes no chão): ensina que orbe se pega encostando.
- **Arcos sobre os espinhos e a água:** mostram **onde e quanto pular**. Arco é a forma do pulo.
- **Em cima das plataformas e blocos:** puxam o jogador para os lugares altos.
- **Embaixo da vespa e perto da planta:** risco e recompensa. Dá para passar sem pegar.
- **Trilhas que saem do caminho:** toda orbe que "vai para onde não parece ter nada" é uma dica de secreto (veja abaixo).

### Onde ficam os 3 secretos
Do mais fácil para o mais difícil de notar:

| # | Tipo | Onde | A dica |
|---|---|---|---|
| 1 | **Alto da fase** | Tela 2: uma escada de 2 plataformas novas sobe da plataforma alta (bloco 41) até quase o topo do mundo. O diamante flutua em cima da última. | 6 orbes sobem pela escada. Do chão, já dá para ver a primeira plataforma. |
| 2 | **Caminho alternativo** | Tela 3: 2 plataformas novas passam **por cima** dos espinhos e da planta. O diamante fica no ar, no fim desse caminho, em cima da planta. | 5 orbes no caminho de cima. Quem vai por baixo vê o caminho, mas precisa escolher subir. |
| 3 | **Atrás do cenário** | Tela 4: dentro da copa da árvore grande, em cima do bloco dos espinhos. A copa agora é desenhada **na frente** do personagem e esconde o diamante. | 3 orbes na plataforma alta + 3 no ar, **entrando nas folhas**. De vez em quando, uma faísca branca pisca por cima da copa. |

### Ao morrer, no checkpoint e no Game Over

| Situação | Orbes e secretos já pegos | Contador | Por quê |
|---|---|---|---|
| **Perdeu uma vida** (dano ou buraco) | **Continuam pegos** (não reaparecem) | **Igual** | A punição já é a vida. Tirar as orbes também seria punir duas vezes. |
| **Voltou ao checkpoint** | **Continuam pegos** | **Igual** | Mesmo motivo. E não precisa repetir o trecho só para recolher. |
| **Game Over** | **Tudo volta** para a fase | **Volta a 0** (o da fase) | O Game Over já recomeça a fase do zero, com 3 vidas. As orbes e os secretos seguem a mesma regra: tentativa nova, fase nova. |

**Por que é o mais justo:**
1. **Não dá para "farmar" vida.** Se as orbes voltassem a cada morte e o contador ficasse, daria para morrer de propósito e pegar as mesmas orbes de novo.
2. **Não frustra.** Se o contador zerasse a cada morte, quem morre mais (o jogador com mais dificuldade) nunca ganharia vida, justo quem mais precisa.
3. **É coerente com o resto.** Os inimigos voltam ao morrer porque são obstáculo. As orbes não voltam porque são progresso.

## Mudanças no mapa (confira, por favor)
O mapa estava igual ao da `main` (conferi antes de mexer). Mexi pouco, e só o necessário para os secretos:
- **4 plataformas novas** na camada `chao`, com os mesmos blocos das outras:
  - linha 19, colunas 46 a 48, e linha 17, colunas 51 a 53 (secreto 1);
  - linha 23, colunas 67 e 68, e linha 21, colunas 72 a 74 (secreto 2).
- **Camada nova `folhagem`** (com `frente = true`, como a água): recebeu a copa da árvore das colunas 116 a 118. Os blocos **saíram** da `decoracao` e foram para ela. O desenho é o mesmo, só que agora fica na frente do personagem.
- **35 objetos `orbes`/`orbe` e 3 `secreto`** na camada `objetos`.

O teste de alcance (BFS) continua passando com as plataformas novas: dá para chegar em todas.

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **151 de 151 passando** (eram 128). São 23 novos:
  - **Alcance (extensão do BFS, em `tests/test_fase.py`):**
    - **toda orbe e todo secreto dá para pegar.** O teste parte dos chãos que o BFS alcança e simula o pulo quadro a quadro, com a física dos dois personagens e a margem de 85%. Ele confere se o **corpo** encosta no item;
    - o próprio teste reprova item alto demais ou longe demais;
    - nenhum item fica dentro de bloco ou em cima de espinho;
    - **secreto não se pega só andando:** parado em qualquer chão, o corpo não alcança;
    - um secreto fica **escondido atrás da folhagem** (o teste olha o pixel da camada da frente);
    - a Floresta tem 100 orbes e 3 secretos.
  - **Coleta e regras (`tests/test_coletaveis.py`):**
    - cada orbe soma 1, e a mesma orbe não conta duas vezes;
    - **100 orbes = 1 vida** e o contador volta a 0; 250 orbes = 2 vidas e sobram 50;
    - na cena: a centésima orbe soma 1 vida e mostra "+1 VIDA!";
    - achar o secreto conta 1/N e mostra o aviso;
    - **morrer não devolve** orbes nem secretos, e eles não reaparecem;
    - **o checkpoint** mantém o que foi pego;
    - **Game Over** pede a fase de novo, e a cena nova começa zerada e com tudo de volta;
    - a tela de fase concluída mostra o resumo;
    - as linhas do Tiled espalham as orbes certo (reta, arco, uma só);
    - a orbe não usa transparência por pixel e é bem maior que o pólen;
    - a cena da Floresta cria os itens e desenha em 3 pontos da fase.
- **Jogo rodado sem janela:** capturas em 9 pontos (as das imagens acima). Também simulei **pulos de verdade** (com os comandos de tecla) até os 3 secretos, com Angel e com Dark: os 3 são pegos.
- **Desempenho (PC):** desenhar a fase com e sem as 100 orbes dá a mesma coisa, dentro do ruído (~0,1 ms). Só são desenhadas as orbes perto da tela.
- **Versão web:** `scripts/montar_web.py` montou sem erro (pacote de 54 KB).

## Problemas encontrados
1. **Não consegui abrir a versão web no navegador.** O servidor do pygbag só funciona na **porta 8000**, porque a página busca o pygame lá. Essa porta estava ocupada por um servidor pygbag **antigo, de outra sessão** (servindo uma pasta temporária que nem existe mais). Não derrubei o processo dos outros. O **build** montou normalmente. Para testar, feche esse processo (ou reinicie o PC) e rode `uv run python scripts/montar_web.py --servir`.
2. **Dois falsos alarmes na simulação de pulos.** Num, a planta acertou uma semente no meio do pulo. No outro, o personagem herdou a tecla "direita" do teste anterior. Nos dois casos o problema era o meu script, não o mapa.
3. **Fins de linha do Windows.** Meus scripts de edição gravaram alguns arquivos com CRLF. Converti de volta para LF antes do commit.

## Decisões que tomei sozinho (para você revisar)
- **Orbe dourada**, e não azul: azul é a cor do diamante secreto, e as duas não podem se confundir.
- **Sem limite de vidas.** Com 100 orbes por fase, dá no máximo ~1 vida por fase, então não precisa de teto agora.
- **O contador é da cena.** Hoje só existe uma fase. Quando houver a fase 2, o contador precisa **passar de uma fase para a outra** (e, no Game Over, voltar ao valor do começo da fase). Fica para quando a fase 2 existir.
- **A faísca do secreto** aparece por cima da folhagem, a cada 1,4 s, como pista para quem presta atenção.
- **O secreto 2 fica em cima da planta:** quem cai depois de pegar pode pisar nela. É risco, mas também recompensa.

## Arquivos
- **Novos:**
  - `jogo/coletaveis/` (`placar.py`, `itens.py`, `efeitos.py`);
  - `config/coletaveis.toml`;
  - `tests/test_coletaveis.py`;
  - capturas em `docs/relatorios/imagens/parte_09_*.png`;
  - este relatório.
- **Alterados:**
  - `assets/mapas/01_floresta.tmx` (plataformas, folhagem, orbes, secretos);
  - `jogo/cenas/cena_fase.py` (coleta, efeitos, regras ao morrer, resumo);
  - `jogo/fases/fase.py` e `jogo/fases/carregador_fases.py` (lugares das orbes e dos secretos, linha → fileira);
  - `jogo/interface/hud.py` (orbes e diamantes);
  - `jogo/personagens/vida.py` (`ganhar_vida`);
  - `config/jogo.toml` (ícone do diamante no HUD);
  - `tests/test_fase.py` (alcance dos itens).
- **Arte:** nada novo. O diamante é da folha da Kenney que já estava no repo; a orbe é desenhada por código.

## Para debater
1. **100 orbes por fase** (quem pega tudo ganha 1 vida): está bom, ou prefere mais (para quase todo mundo ganhar 1 vida por fase)?
2. **Os 3 secretos estão difíceis o bastante?** O 3º (na copa) talvez fique fácil, porque as orbes entram nas folhas. Dá para tirar as orbes do ar e deixar só a faísca.
3. **Game Over zera tudo.** Quer guardar o **recorde de secretos** de cada fase (ex.: "melhor: 2/3")? Isso pede um arquivo de save, que ainda não existe.
4. **As plataformas novas** (4) e a **copa na frente**: aprova as mudanças no mapa?
5. **Som:** a coleta ainda é muda. Um "plim" curto ajudaria muito no feedback. Fica para a parte de áudio?
