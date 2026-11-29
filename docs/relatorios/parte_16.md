# Relatório: Parte 16, som e música
Data: 29/11/2026 | Branch: `parte-16-som`

## O que foi pedido
- **Os efeitos sonoros** do jogo: pulo, orbe, dano, ataques e poderes, inimigos e a Árvore Anciã.
- **A música** da Floresta e a da luta com a Árvore. Você escolheu que eu compusesse por código.

## Como ficou
- **37 efeitos**, no estilo do sfxr (a escolha do docs/06).
- **2 músicas originais:**
  - **Floresta:** alegre, em Dó maior, 112 batidas por minuto, 34 s em loop.
  - **A luta com a Árvore:** tensa, em Lá menor, 150 batidas por minuto, 26 s em loop.
- **A música troca sozinha:**
  - a da Floresta toca já no menu e continua na fase;
  - a arena fechou, entra a da luta;
  - a árvore foi purificada, volta a da Floresta;
  - no fim da fase ou no Game Over, a música para e toca um jingle.
- **M liga e desliga o som**, em qualquer tela. A tecla aparece na ajuda do HUD.

## 1. De onde vêm os sons
Tudo sai do **`scripts/gerar_sons.py`**, do mesmo jeito que os sprites saem do `recortar_sprites.py`. Para mudar um som, é só ajustar os números e rodar de novo:
```
uv run python scripts/gerar_sons.py
```
O script precisa do ffmpeg (já instalado no seu PC) só para gerar. O jogo usa os `.ogg` prontos.

### Os efeitos
Cada efeito é uma onda simples, como no sfxr:
- os tipos de onda são quadrada, serra, triângulo, seno e ruído;
- o tom pode **deslizar** (subir ou descer);
- dá para pôr um envelope de volume, vibrato e o "pulo de tom" da moedinha;
- um filtro abafa os ruídos.

| Grupo | Sons |
|---|---|
| Personagens | pulo, dano, perdeu a vida, pegar e soltar o cipó |
| Angel (agudos e brilhantes) | luz, soco, estrondo do impacto, teletransporte, inteligência |
| Dark (graves e elétricos) | raio, esfera, buraco negro abrindo, supervelocidade, virar sombra |
| Inimigos | pisão, arremessado pelo soco, sugado, tostado, javali bufando e investindo, planta cuspindo |
| Árvore Anciã | acordou, aviso das raízes (o chão ronca), raiz saindo, frutos, levou golpe, purificação (um acorde subindo) |
| Cenário | orbe, vida extra, secreto, checkpoint, galho podre rachando |
| Interface | mover no menu, confirmar, fase concluída, fim de jogo |

### As músicas
- **Compostas nota por nota no próprio script.** A "partitura" fica escrita lá (`FLORESTA` e `ARVORE`), compasso por compasso. São originais: não tem licença para conferir.
- **4 instrumentos:**
  - a melodia (onda quadrada);
  - o baixo (triângulo);
  - um arpejo dos acordes bem baixinho, por baixo;
  - a bateria: bumbo, caixa e chimbal feitos de seno e ruído.
- **Floresta (16 compassos):** uma parte A que se repete, uma parte B e o fim voltando para o começo. A sequência de acordes é Dó, Lá menor, Fá, Sol.
- **Luta (8 compassos, tocados 2 vezes):**
  - a melodia insiste no Lá e sobe até o Mi;
  - na 2ª volta, a melodia desce uma oitava e a bateria fecha com uma virada;
  - o baixo é "martelado", com 8 notas por compasso.
- **O loop fecha certinho no compasso,** então não dá um "pulo" quando a música recomeça.
- **Formato:** 22050 Hz, mono, OGG (o navegador pede OGG, docs/06). A Floresta tem 157 KB e a luta 118 KB.

## 2. Como o jogo toca
- **`jogo/nucleo/som.py`:** o tocador do jogo inteiro (`som`).
  - **Efeitos:** carrega na primeira vez que o efeito toca e guarda.
  - **Música:** em "streaming" (sem carregar o arquivo todo), em loop, entrando e saindo com fade.
  - **Sem placa de som** (ou nos testes), o jogo continua mudo, sem quebrar.
- **Quem faz o som não toca direto.** Cada peça anota o nome do som numa lista `sons`:
  - as peças: personagem, inimigo, golpe e árvore;
  - no fim do quadro, a cena junta tudo e manda tocar, cada som uma vez só;
  - é o mesmo jeito dos golpes e das sementes. Assim as peças não dependem do áudio, e os testes leem a lista.
- **Qual som cada ataque e poder toca** está em `config/poderes.toml` (a chave `som` de cada um).
- **Volumes** em `config/som.toml`: o da música (0,45), o dos efeitos (0,7) e um ajuste fino para os efeitos que se repetem muito (pulo e orbe mais baixos).

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **302 de 302 passando** (eram 277). São 25 novos, em `tests/test_som.py`.
- **Os arquivos:**
  - **todo nome de som escrito no código ou na config tem o seu arquivo.** Se alguém escrever um som que não existe, o teste avisa;
  - as músicas são OGG e leves;
  - os nomes dos arquivos são minúsculos e sem acento (o navegador diferencia maiúsculas, docs/08).
- **O tocador:** desligado não toca, e um som que não existe não quebra o jogo.
- **Os personagens:**
  - pulo e dano;
  - os 8 ataques e poderes, cada um com o seu som;
  - um poder de segurar toca só quando liga (não fica repetindo).
- **Os golpes e os inimigos:**
  - cada golpe derruba com o seu som (soco, raio, buraco negro);
  - o estrondo do soco e o buraco negro abrindo;
  - o javali bufa e depois investe;
  - a planta cospe.
- **A árvore:** acorda, avisa as raízes, a raiz sai, joga frutos e purifica, cada um com o seu som.
- **Na cena:**
  - a orbe, o checkpoint e o pulo chegam ao tocador, e a lista esvazia;
  - na arena, a música troca para a da luta e volta depois da purificação;
  - a fase concluída e o Game Over param a música e tocam o jingle.
- **Jogo rodado sem janela, na Floresta de verdade, da moita até a bandeira.** O que tocou:
  - 13 orbes e 2 checkpoints;
  - na luta: a árvore acordou, as raízes (aviso e saída), os frutos, o golpe e a purificação;
  - no fim, o jingle da fase concluída, com a música parada.
- **As músicas medidas, sem ouvir:** volume parecido do começo ao fim (sem trecho mudo) e pico abaixo de 0,9 (sem estourar).
- **Versão web:**
  - montou sem erro. O pacote foi de 354 para **825 KB**, por causa das 2 músicas e dos 37 efeitos;
  - **testei no navegador do app:** o jogo abriu, a fase rodou sem erro no console e a música da Floresta **estava tocando**. Conferi que ela não estava pausada e que o tempo avançava;
  - antes do primeiro clique, o navegador segura o som (é a regra dos navegadores) e solta depois. Isso é normal.
- **Não deu para eu ouvir.** Os testes conferem que cada som existe e toca na hora certa. Se ele soa bem, só você pode dizer jogando.

## Problemas encontrados
1. **O zumbido da vespa** ficava tocando sem parar e cansava. Tirei: a vespa já é fácil de ver.
2. **O som "normalizado" deixava tudo alto igual** (o pulo tão alto quanto o estrondo). Agora cada efeito mantém o volume próprio, e o script só abaixa quem passa do limite.

## Decisões que tomei sozinho (para você revisar)
- **A música da Floresta já toca no menu** e continua sem recomeçar quando a fase abre.
- **Os efeitos ficaram curtos e "retrô"** (de 0,05 a 1 s), como no sfxr. Combinam com a pixel art.
- **A luz da Angel derrubando um inimigo** usa o mesmo som do pisão. O soco, o raio e o buraco negro têm sons próprios.

## Arquivos
- **Novos:**
  - `scripts/gerar_sons.py`;
  - `jogo/nucleo/som.py`;
  - `config/som.toml`;
  - `assets/sons/<grupo>/*.ogg` (37 efeitos);
  - `assets/musicas/01_floresta/floresta.ogg` e `arvore_ancia.ogg`;
  - `tests/test_som.py`;
  - este relatório.
- **Alterados:**
  - `jogo/nucleo/jogo.py` (inicia o som e a tecla M);
  - `jogo/cenas/cena_fase.py` e `cena_escolha.py` (tocam os sons e trocam a música);
  - `jogo/personagens/personagem.py`, `angel.py` e `dark.py`;
  - `jogo/personagens/habilidades/golpes.py`;
  - `jogo/inimigos/inimigo.py`, `javali.py` e `planta.py`;
  - `jogo/inimigos/chefes/arvore_ancia.py` (anotam os sons);
  - `config/poderes.toml` (o som de cada ataque e poder).

## Para debater
1. **Os sons e as músicas agradam?** Volume, um efeito estranho, uma música repetitiva demais: tudo é número no `gerar_sons.py` ou no `config/som.toml`. Me diga o que mudar.
2. **A tela de escolha ainda mostra quadrados coloridos** no lugar de Angel e Dark. Dá para pôr os sprites novos ali, até animados.
3. **Próximos passos do plano:** a Floresta já tem tudo (fase, inimigos, sub-chefe, arte e som). Dá para pensar na 2ª fase, nos diálogos com retratos ou na arte do cenário.
