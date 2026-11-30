# Relatório: Parte 22, os inimigos da Fase 2 (cavaleiro, arqueiro e gárgula)
Data: 30/11/2026 | Branch: `parte-22-inimigos-medievais` (feita em cima da `parte-21-vento`)

## O que foi pedido
Os 3 inimigos da Fase 2 aprovados no docs/09. **Desenhados por código por enquanto**, como os da Floresta no começo: quando você gerar a folha no ChatGPT (o prompt da seção 6.1 do docs/09), eu troco pelos sprites com o mesmo script.

![inimigos](imagens/parte_22_inimigos.png)

## 1. Cavaleiro com escudo
| Momento | O que acontece |
|---|---|
| Patrulha | Anda devagar (50 px/s) com o escudo na frente e vira na borda |
| **Aviso** | Vê o jogador na frente (até 110 px): para, **levanta a espada** e fica vermelho (0,6 s) |
| Golpe | A espada desce na frente (0,25 s). **Machuca quem está a até 46 px na frente** |
| **Aberto** | **Abaixa o escudo** por 0,9 s: a chance de acertar de frente |

- **De frente, com o escudo erguido, o ataque não pega:** o escudo brilha, saem faíscas e toca um "clang".
- **Dá para vencer:**
  - **pelas costas**: o teletransporte da Angel para trás dele, ou pular por cima e atacar;
  - **de frente, logo depois do golpe**, com o escudo abaixado;
  - **com um pisão**, porque de cima o escudo não protege;
  - **com o buraco negro**, que suga de qualquer lado.
- **Para saber de que lado veio o ataque,** cada golpe agora diz para onde ia. O escudo e a gárgula usam isso.

## 2. Arqueiro
- Fica **parado no alto** e só atira com o jogador por perto (como a planta).
- **Aviso:** **puxa o arco brilhando** em dourado por 0,6 s, virado para o jogador.
- **A flecha sai em arco e cai nos pés do jogador.** A conta é a mesma dos frutos da Árvore.
- É o mesmo projétil das sementes. Então **o soco da Angel rebate, o buraco negro suga e o vento da fase leva a flecha junto** (Parte 21).

## 3. Gárgula
| Momento | O que acontece |
|---|---|
| Dormindo | Grudada na parede (o canto de cima do território). **De pedra: o ataque não pega** (o "clang" de novo) |
| **Aviso** | O jogador passa **embaixo dela**: os **olhos acendem** e as **asas abrem** (0,5 s) |
| Mergulho | **Em linha reta até onde o jogador estava** (520 px/s). Desviar é a saída |
| Volta | Volta **devagar** (150 px/s) para a parede: **a hora mais fácil de acertar** |

- Ela só machuca voando (mergulho e volta).

## Os sons novos
Seis efeitos, no mesmo `scripts/gerar_sons.py` da Parte 16:
- a espada levantando;
- o "clang" do escudo e da pedra;
- o arco puxando;
- a flecha;
- a gárgula acordando;
- o mergulho.

## Como está organizado
- `jogo/inimigos/cavaleiro.py`, `arqueiro.py` e `gargula.py` herdam de `Inimigo`, como o javali.
- Já funcionam neles, sem mexer em nada:
  - as quedas (o voo do soco, o sugado, o tostado do raio);
  - o piscar vermelho do aviso;
  - o pisão.
- **No Tiled,** são retângulos com o nome `cavaleiro`, `arqueiro` ou `gargula`, como os da Floresta.
- **Números** em `config/inimigos.toml`, nos blocos `[cavaleiro]`, `[arqueiro]` (e a `[arqueiro.flecha]`) e `[gargula]`.

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **349 de 349 passando** (eram 339). São 10 novos, em `tests/test_inimigos_medievais.py`.
- **Cavaleiro:**
  - avisa sem machucar, golpeia (e a espada alcança quem está na frente), abre o escudo e volta a patrulhar;
  - a luz de frente bate no escudo, e pelas costas derruba;
  - com o escudo abaixado, a luz de frente pega;
  - o pisão e o buraco negro vencem o escudo.
- **Arqueiro:**
  - longe, não atira;
  - perto, puxa o arco (sem flecha ainda), vira para o jogador e só então atira;
  - a flecha sobe, cai em arco e chega a menos de 40 px do jogador.
- **Gárgula:**
  - dorme, acorda com o jogador embaixo, mergulha **para onde ele estava** e volta para a mesma parede;
  - dormindo é de pedra, e voltando pode ser acertada;
  - não acorda com o jogador fora do território.
- **Todos desenham** em todos os estados, até o tostado.

## Decisões que tomei sozinho (para você revisar)
- **O pisão vence o escudo.** De cima, o escudo não protege, e combina com o jogo de plataforma. Se preferir só pelas costas, é uma linha.
- **A gárgula de pedra também faz "clang".** Assim o jogador entende que precisa esperar ela acordar.
- **Os números** (distâncias e tempos) estão no `config/inimigos.toml`. Vou ajustar jogando na fase de verdade (Parte 23).
