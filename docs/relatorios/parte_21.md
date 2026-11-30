# Relatório: Parte 21, o vento e a escolha de fase
Data: 30/11/2026 | Branch: `parte-21-vento` (feita em cima da `parte-20-save`)

## O que foi pedido
A Fase 2 (Medieval) foi aprovada (docs/09). Esta é a 1ª parte: **a mecânica nova, o vento**, e a **escolha de fase**, para a Medieval aparecer depois da Floresta. O mapa da Medieval vem na Parte 23. Por isso, as fotos abaixo usam uma faixa de vento de teste colocada na Floresta.

| Aviso: as bandeiras viram para o lado do vento | Soprando: riscos e folhas atravessam a faixa |
|---|---|
| ![aviso](imagens/parte_21_aviso.png) | ![soprando](imagens/parte_21_soprando.png) |

## 1. O vento
**No Tiled:** um retângulo `vento` é a faixa. As propriedades:
- `direcao`: `direita`, `esquerda` ou `cima`;
- `troca`: muda de lado a cada rajada;
- `atraso`: segundos até a 1ª rajada, para faixas vizinhas não soprarem juntas;
- `oculto`: só a inteligência da Angel mostra.

**O ritmo** (em `config/cenario.toml`, bloco `[vento]`): **2 s parado → 2 s soprando**. No último 1 s parado, as **bandeiras já viram** para o lado do vento e passam umas folhas: é o aviso.

| Parado | Aviso (1 s) | Soprando (2 s) |
|---|---|---|
| Bandeiras murchas | Bandeiras esticadas para o lado do vento, tremulando | Bandeiras batendo forte, riscos de vento e folhas atravessando |

**O empurrão:**
- **No chão,** empurra a 200 px/s. Andar é 260, então **contra o vento anda bem devagar** e a favor corre muito.
- **No ar,** empurra mais (320): **pular a favor leva longe** e pular contra fica curto.
- **Flechas, sementes e a luz da Angel** também são levadas (60% da força). Atirar a favor alcança mais longe.
- Duas faixas que se encostam somam o empurrão.

**Os dois personagens:**
- **Sombra do Dark:** rente ao chão, o vento **não leva**.
- **Supervelocidade do Dark:** o vento leva só 15%, então ele **anda contra o vento**. O número fica em `config/poderes.toml`.
- **Teletransporte da Angel:** é instantâneo, então atravessa a faixa sem ser empurrada.
- **Corrente de ar** (`direcao = "cima"`): uma faixa que **leva para cima**, sempre ligada. Com `oculto = true`, ela **só aparece com a inteligência da Angel**: é o caminho do secreto da "cachoeira de vento" do docs/09.

**O vento volta ao começo do ritmo** quando o personagem perde uma vida, como os cipós e os galhos.

## 2. A escolha de fase
- `config/jogo.toml` agora tem a **lista das fases na ordem**: `["01_floresta", "02_medieval"]`.
- **Uma fase libera quando a anterior é concluída**, com qualquer um dos dois. Quem diz é o save da Parte 20.
- **Uma fase sem mapa** em `assets/mapas/` ainda não aparece. Hoje a Medieval só aparece depois da Parte 23.
- **Na escolha,** a fase aparece embaixo do título: "< Fase: Medieval >". **Setas para cima e para baixo** trocam entre as liberadas, e a escolha abre na mais nova.
- **Ao concluir uma fase,** a escolha já abre **na próxima**. No Game Over, a fase recomeça (a mesma, não a Floresta).

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **339 de 339 passando** (eram 324). São 15 novos, em `tests/test_vento.py`.
- **O ritmo:**
  - parado → aviso → soprando, e recomeça;
  - o atraso segura a 1ª rajada;
  - a `troca` vira o lado a cada rajada;
  - uma direção errada no Tiled dá um aviso claro.
- **O empurrão:**
  - parado, é levado 200 px/s;
  - contra o vento anda menos de 1/3 do que a favor;
  - no ar empurra mais;
  - fora da faixa, ou sem soprar, nada acontece;
  - a sombra do Dark não sai do lugar, e a supervelocidade anda mais de 3 vezes mais longe contra o vento;
  - a corrente de ar leva para cima.
- **Os projéteis:** a semente e a luz da Angel são levadas.
- **Na cena:**
  - o vento empurra, desenha e recomeça ao perder a vida;
  - ao concluir a fase, a escolha abre na próxima.
- **A escolha:**
  - a Medieval só libera depois de concluir a Floresta;
  - a seta troca a fase, e o Enter começa a fase escolhida.

## Decisões que tomei sozinho (para você revisar)
- **Os números do vento** (2 s, 1 s de aviso, 200 e 320 px/s) estão no `config/cenario.toml`. Na fase de verdade (Parte 23), vou ajustar jogando sem janela.
- **As bandeiras e o vento são desenhados por código**, no vermelho das bandeiras da Kenney.
- **O inimigo não é levado pelo vento.** Cavaleiros de armadura são pesados, e isso deixa o padrão deles mais fácil de ler.
