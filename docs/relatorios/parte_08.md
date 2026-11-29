# Relatório: Parte 8, o fundo da Floresta em camadas
Data: 28/11/2026 | Branch: `parte-08-fundo`

## O que foi pedido
- Deixar o fundo da Floresta **"mais rico em detalhes, mais volumoso"**.
- Trocar a faixa única por **várias camadas de parallax** (de 3 a 5), cada uma no seu fator. As do fundo ficam mais claras e azuladas, como névoa (**perspectiva atmosférica**).
- Pôr **árvores e folhagem mais perto**, para dar a sensação de mata densa. Se fizer sentido, também raios de luz, nuvens lentas e partículas.
- Usar a arte da Kenney que já está no repo, ou desenhar por código.
- Deixar as camadas **configuráveis** no `config/fases.toml`, numa lista, para as próximas fases usarem.
- **Legibilidade:** o fundo não pode competir com as plataformas, os inimigos e os perigos.
- **Desempenho:** pré-renderizar, nada de transparência por pixel, e medir no PC e na web, antes e depois.

## Antes e depois

| Antes | Depois |
|---|---|
| ![antes](imagens/parte_08_antes.png) | ![depois](imagens/parte_08_depois.png) |

E na planta (o inimigo verde, o caso mais difícil de destacar na frente de uma mata verde):

![planta na frente da mata](imagens/parte_08_depois_planta.png)

## O que foi feito

### 1. As camadas (do fundo para a frente)
São **5 camadas de paisagem** e **3 detalhes**. A ordem da lista no TOML é a ordem do desenho.

| # | Camada | Tipo | De onde vem | `fator_x` | Névoa |
|---|---|---|---|---|---|
| — | céu | degradê | código | 0 | — |
| 1 | nuvens | detalhe | código | 0,03 (+ vento) | — |
| 2 | **montanhas** | paisagem | Kenney (bloco 12, tema deserto, virado silhueta) | 0,06 | 0,62 |
| 3 | raios de luz | detalhe | código | 0,16 | — |
| 4 | **árvores distantes** | paisagem | Kenney (blocos 14 e 15, tema verde) | 0,22 | 0,50 |
| 5 | **mata do meio** | paisagem | código (troncos finos) | 0,30 | 0,40 |
| 6 | **mata perto** | paisagem | código (troncos grossos) | 0,40 | 0,28 |
| 7 | **copa** | paisagem | código (folhas penduradas no alto) | 0,55 | 0,18 |
| 8 | pólen | detalhe | código | 0,65 | — |

Duas regras valem para tudo, e os testes conferem as duas:
- **Quanto mais longe, mais devagar** (`fator_x` cresce na lista).
- **Quanto mais longe, mais névoa** (`nevoa` diminui na lista).

### 2. A névoa (perspectiva atmosférica)
Na vida real, o ar entre você e uma montanha "lava" a cor dela: o que está longe fica mais claro, mais azulado e com menos contraste. No código isso é uma conta só:

```
cor final = cor pura misturada com a cor da névoa, na proporção `nevoa`
```

Com `nevoa = 0.62`, a montanha fica 62% "ar" e 38% "montanha". Assim dá para ajustar a profundidade **mudando um número no TOML**, sem mexer em cor nenhuma.

### 3. A arte da Kenney virou silhueta
Cada bloco do meio da folha de fundos da Kenney tem **3 cores**: o céu, a parte clara (moitas) e a parte escura (árvores e chão). O código usa uma **máscara** (`pygame.mask`) para separar as partes:
- `parte = "frente"`: só a parte escura (as árvores);
- `parte = "tudo"`: tudo o que não é céu.

A silhueta sai numa cor só, a da camada. Por isso o morro em zigue-zague do **tema deserto** (laranja) vira uma serra azulada ao longe, e ninguém percebe que ele veio do deserto. Um número **negativo** na lista de blocos usa o bloco espelhado, o que dá mais variedade com a mesma arte.

### 4. O que foi desenhado por código
A Kenney só tem 2 blocos de mata verde, e isso não bastava para dar volume. O resto foi desenhado por código, sempre do mesmo jeito: desenho numa imagem pequena e depois **aumento 3 vezes**. Assim os "pixels grandes" ficam do mesmo tamanho dos da Kenney e combinam com ela.
- **Troncos:** cada um tem grossura e altura sorteadas, um galho e uma copa feita de 7 círculos. No pé, uma fileira de moitas.
- **Copa:** uma faixa fechada no alto, com cachos de folhas descendo em alturas diferentes. É ela que dá a sensação de estar **dentro** da mata.
- **Nuvens:** 4 bolas de tamanhos diferentes, com a base reta. Andam sozinhas, a 6 px/s.
- **Raios de luz:** veja o item 5.
- **Pólen:** 18 pontinhos de 3 px que sobem devagar, balançam e piscam.

**"Sorteado", mas sempre igual:** cada camada tem uma `semente` no TOML. Com a mesma semente, o sorteio dá sempre o mesmo desenho, em qualquer computador (há um teste para isso). Para ter outra mata, é só trocar o número.

**Sem costura:** as faixas se repetem na horizontal. Para a emenda não aparecer, cada forma é desenhada 3 vezes (no lugar, uma faixa antes e uma depois). O que sai pela direita entra pela esquerda.

### 5. Raios de luz sem transparência (pontilhado)
Um raio de sol é "meio transparente", mas transparência custa caro na web. A solução é a mesma dos jogos antigos: o **pontilhado** (*dithering*). Em vez de pintar todos os pixels com 50% de transparência, pinta-se **metade dos pixels** com a cor cheia e deixa-se a outra metade vazia. De longe, o olho mistura e vê "meio transparente".

Para o raio sumir aos poucos para baixo, usei a **matriz de Bayer**: uma tabelinha 4x4 que decide qual pixel acende primeiro, para o pontilhado ficar uniforme em qualquer intensidade. No alto, o raio pinta 22% dos pixels; embaixo, nenhum.

### 6. O sistema ficou reaproveitável
Uma fase nova só precisa de um bloco `[<fase>.fundo]` com o céu e uma lista `[[<fase>.fundo.camadas]]`. Os 6 tipos (`blocos`, `nuvens`, `raios`, `troncos`, `copa` e `particulas`) servem para outras fases mudando só as cores e os números. Cada campo está explicado em comentários no próprio TOML. Um tipo novo (lava, prédios, estrelas) é uma classe nova em `fundo.py` e uma linha no dicionário `TIPOS`.

## Legibilidade (o fundo não pode competir)
Conferi nas capturas de tela, em 5 pontos da fase (início, meio, a planta, a vespa e o alto da fase):
- **O fundo é todo "lavado":** azul-esverdeado, pouco saturado e claro. As plataformas da Kenney têm **contorno escuro** e cores fortes (marrom e verde vivo), e por isso se destacam sozinhas.
- **Os troncos do fundo são cinza-esverdeados, e não marrons.** As árvores da fase têm tronco marrom: se o fundo também tivesse, daria para confundir o que é cenário e o que é fase.
- **A planta (verde) continua clara** na frente da mata: o verde dela é saturado, e o do fundo é acinzentado (veja a 3ª imagem).
- **O javali (marrom), a vespa (amarela) e os espinhos (cinza com contorno)** aparecem bem em todos os pontos.
- **O pólen não pode parecer item nem semente:** ele tem 3 px (a semente tem 12), é branco-amarelado e pisca. Um teste garante que ele seja pelo menos 2 vezes menor que a semente.
- **O HUD** continua legível. A copa passa atrás dos corações, mas eles têm contorno, e o texto tem a caixa escura.

## Desempenho

### Como ficou leve
1. **Pré-renderização:** cada camada é desenhada **uma vez só**, quando a fase carrega (21 ms no navegador). Durante o jogo, cada quadro só "carimba" imagens prontas.
2. **Nada de transparência por pixel:** cada camada é opaca, com a cor-chave rosa como "vazio" e compressão RLE, a mesma técnica da Parte web. Um teste confere isso em todas as camadas.
3. **Faixas da largura da tela ou mais:** no máximo 2 carimbos por camada a cada quadro.
4. **O céu é um degradê de 10 faixas de cor sólida.** Pintar um retângulo de cor sólida é a operação mais barata que existe. Na primeira versão, eu pintava a tela inteira e depois as faixas por cima, ou seja, o céu duas vezes. Cortei isso.
5. **O pólen não tem imagem:** cada pontinho é um retângulo de 3x3 pintado direto.

### Os números
Mesmo método antes e depois: 120 quadros com a câmera passeando pela fase, e a média.

| Onde | O que | Antes (main) | Depois |
|---|---|---|---|
| PC | só o fundo | 0,20 ms | 0,65 ms |
| PC | quadro inteiro | 0,3 a 0,6 ms | 0,8 a 1,4 ms |
| **Navegador** | só o fundo | 0,59 ms | 1,5 a 1,9 ms |
| **Navegador** | quadro inteiro | 1,3 ms | **2,2 a 2,6 ms** |

**Para 60 FPS, cada quadro precisa caber em 16,7 ms.** No navegador, o quadro inteiro usa uns **15% disso**. O fundo ficou cerca de 3 vezes mais caro, mas continua pequeno, e sobra muito espaço para as próximas partes.

Medida por camada (PC), para saber onde mexer se um dia precisar: o céu custa 0,15 ms, as duas camadas de troncos uns 0,1 ms cada, e o resto fica abaixo disso.

Obs.: o relatório da web dizia "quadro 3,0 ms" no navegador. Os números daqui são menores porque o método é outro (aqui eu meço só o desenho, não o quadro com a lógica) e o computador estava em outro estado. Para comparar antes e depois, vale a tabela acima, que usou o mesmo método nos dois casos.

### Como medi no navegador
Montei duas versões, uma da `main` e uma desta branch, com o servidor do pygbag. Abri cada uma no navegador interno do app e rodei o medidor **dentro da página**, pelo Python do próprio pygbag (`python.PyRun_SimpleString`). O medidor ficou só na pasta temporária de build e **não entrou no repositório**.

Uma armadilha: na segunda montagem, o navegador abriu a versão **antiga**, que estava guardada em cache. Percebi porque o resultado veio com `camadas=0`. Servi a versão nova em outra porta (8001), e aí o cache não atrapalhou.

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **128 de 128 passando** (eram 112). Os 16 novos estão em `tests/test_fundo.py`:
  - **Config (4):**
    - a lista de camadas carrega, cada uma tem tipo conhecido e nome único;
    - os fatores estão em ordem do fundo para a frente, sem dois iguais;
    - a névoa diminui para a frente;
    - a mistura de cores faz a conta certa.
  - **Desempenho (3):**
    - nenhuma camada usa transparência por pixel, e todas têm cor-chave e RLE;
    - toda faixa é pelo menos da largura da tela;
    - a mesma semente gera sempre o mesmo desenho.
  - **Desenho (9):**
    - **sem buracos:** em 4 pontos da fase (incluindo o canto mais alto), nenhum pixel da tela fica sem pintar;
    - **o parallax anda no fator certo:** com a câmera andando 1000 px, cada camada anda exatamente `1000 × fator_x`;
    - quando a câmera sobe, a camada desce;
    - as nuvens andam sozinhas com o tempo;
    - o pólen pisca e é pequeno;
    - a cena da Floresta usa o fundo novo, passa o tempo para ele e desenha sem erro.
- **Jogo rodado sem janela**, com capturas em 5 pontos da fase.
- **Versão web:** `scripts/montar_web.py` montou normalmente (136 KB), e a Floresta abriu no navegador com as 8 camadas.

## Problemas encontrados e corrigidos
1. **O teste achou um erro meu na névoa.** Eu tinha posto mais névoa na "mata do meio" (0,45) do que nas "árvores distantes" (0,40), que ficam atrás. Ou seja, algo mais perto parecia mais longe. O teste `test_nevoa_diminui_para_a_frente` falhou e eu inverti os valores. É para isso que serve testar uma **regra de design**, e não só o código.
2. **A primeira versão tinha a mata rala.** Com 7 troncos e copas pequenas, parecia um parque, não uma mata. Aumentei para 9 troncos grossos e 10 finos (em duas camadas) e copas de 7 círculos.
3. **Os raios estavam fortes demais.** Pareciam chuva pontilhada. Baixei a intensidade de 42% para 22% e engrossei os raios.
4. **Os "morros" quase não apareciam.** Ficavam escondidos entre as montanhas e as árvores distantes. Troquei por uma segunda fileira de troncos ("mata do meio"), que dá mais volume.
5. **No alto da fase, aparecia uma faixa cinza** embaixo da mata do meio. O pé dessa camada são moitas, mas o "chão" abaixo era pintado com a cor dos troncos. Agora ele é pintado com a cor das moitas.
6. **O céu era pintado duas vezes** (veja "Como ficou leve").
7. **Cache do navegador** (veja "Como medi no navegador").

## Decisões que tomei sozinho (para você revisar)
- **O céu ficou azul.** O céu da Kenney era verde-claro. Com tudo em camadas, o azul dá mais profundidade e mais contraste com o verde das plataformas.
- **5 camadas de paisagem + 3 detalhes**, 8 no total. O pedido era de 3 a 5 camadas de parallax: contei os detalhes (nuvens, raios e pólen) à parte.
- **Pólen em vez de vagalumes.** Vagalume combina com noite, e a Floresta é de dia.
- **Sem cipós no fundo.** A Parte 10 vai trazer cipós de verdade, para se pendurar. Se o fundo já tivesse cipós, o jogador poderia tentar pegar um cipó de enfeite.
- **As montanhas usam pixel 4x**, e o resto 3x. Os pixels um pouco maiores nas montanhas ficaram imperceptíveis atrás da névoa, e assim a serra fica mais alta.
- **A cena passa o tempo para o fundo mesmo na mensagem final** ("Fase concluída!"), para as nuvens não congelarem.

## Arquivos
- **Novos:**
  - `tests/test_fundo.py`;
  - `docs/relatorios/imagens/` (capturas de antes e depois);
  - este relatório.
- **Alterados:**
  - `jogo/fases/fundo.py` (reescrito: camadas, névoa, silhuetas, pontilhado);
  - `config/fases.toml` (o fundo virou uma lista de camadas);
  - `jogo/cenas/cena_fase.py` (1 linha: passa o tempo para o fundo).
- **Arte:** nenhum arquivo novo. Usei só a folha da Kenney que já estava no repo, e o crédito do README continua valendo.

## Pendências
- **FPS com a janela visível no navegador:** como na Parte web, o painel estava escondido durante a medição. Por isso medi o tempo de desenho, e não o FPS na tela.
- **Outras fases:** o sistema está pronto, mas cada fase vai precisar das cores e das camadas dela.

## Para debater
1. O fundo ficou "volumoso" o bastante? Quer a mata **mais fechada** (mais troncos) ou **mais aberta**?
2. Os raios de luz estão bons, discretos demais ou chamativos demais?
3. A copa no alto da tela: ela dá a sensação de "dentro da mata", mas tira um pedaço do céu. Fica, ou prefere mais fina?
4. O céu azul no lugar do verde-claro da Kenney: aprova?
5. O pólen: na Parte 9 vêm os **orbes**. Quando eles entrarem, confiro se o pólen não confunde. Se confundir, ele pode virar outra coisa (folhas caindo, por exemplo).
