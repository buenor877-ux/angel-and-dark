# Relatório: Parte 18, a tela de título e a escolha com os sprites
Data: 30/11/2026 | Branch: `parte-18-titulo-e-escolha`

## O que foi feito
Uma pendência da Parte 14: a tela de escolha ainda mostrava **quadrados coloridos** no lugar de Angel e Dark. Aproveitei para criar a **tela de título**, que o jogo não tinha. Fiz sozinho, enquanto você estava fora: revise as escolhas abaixo.

## Como ficou
**A tela de título (a primeira do jogo):**

![título](imagens/parte_18_titulo.png)

**A escolha de personagem** (o escolhido corre com a luz dele atrás; o outro respira):

| Angel escolhida | Dark escolhido |
|---|---|
| ![angel](imagens/parte_18_escolha_angel.png) | ![dark](imagens/parte_18_escolha_dark.png) |

## O que tem em cada tela
### Título
- **"Angel and Dark"** em letras grandes: Angel em **dourado**, Dark em **violeta** (as cores de cada um desde o docs/05). Elas balançam de leve.
- **Angel e Dark ampliados**, um de cada lado, olhando um para o outro e respirando. Atrás de cada um, a luz da cor dele.
- **"Aperte Enter para começar"** piscando. Embaixo, as teclas M (som) e Esc (sair). No navegador, o Esc não aparece, porque lá não existe "fechar o jogo".
- **O fundo** é o mesmo da Floresta, andando devagar sozinho e escurecido para o texto aparecer bem.
- A música da Floresta já toca aqui.

### Escolha
- **Um cartão para cada personagem**, com:
  - o sprite 3 vezes maior;
  - o nome na cor dele;
  - uma frase: "Luz, agilidade e inteligência" ou "Escuridão, velocidade e impacto";
  - os **4 poderes com as teclas**. Os nomes vêm de `config/poderes.toml`, então se você renomear um poder, o cartão muda junto.
- **O escolhido** ganha a moldura dourada e corre no lugar, com a luz dele atrás. As teclas dele ficam coloridas. **O outro** fica parado, respirando.
- **Esc agora volta para o título.** Antes, Esc fechava o jogo, mas a escolha deixou de ser a primeira tela.

## Como está organizado
- `jogo/cenas/cena_titulo.py`: a tela de título nova.
- `jogo/cenas/vitrine.py`: as peças das duas telas.
  - `FundoAndando` é o fundo da Floresta com uma câmera que anda sozinha. Ele escurece multiplicando as cores, sem transparência, para ficar leve na web.
  - `Vitrine` é o personagem ampliado e animado. Cada quadro é ampliado uma vez só e guardado.
- `jogo/cenas/cena_escolha.py`: refeita com os cartões.
- `jogo/nucleo/jogo.py`: o jogo abre no título, e entrou o `ir_para_titulo`.
- `config/personagens.toml`: a frase de cada um (`descricao`).

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **306 de 306 passando** (eram 302). São 4 novos, e 1 foi atualizado: o Esc da escolha agora volta ao título.
  - o título: Enter vai para a escolha e Esc sai;
  - as duas telas desenham com os sprites e o fundo anda sozinho;
  - o sprite da escolha é 3 vezes o do jogo, e o quadro ampliado é guardado;
  - o jogo abre no título.
- **Desempenho:** um quadro da escolha leva 1,3 ms.

## Decisões que tomei sozinho (para você revisar)
- **O nome do jogo é texto**, não um logo desenhado. Um logo de verdade (o "ANGEL" com asas da ficha deu a ideia, docs/05) pode vir do ChatGPT depois.
- **As frases de cada personagem** foram escritas por mim. Troque em `config/personagens.toml` se quiser outras.
- **Esc na escolha volta ao título** (antes, fechava o jogo).
