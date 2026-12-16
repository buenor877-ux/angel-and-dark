# Relatório: Parte 28, fundo do Vulcão
Data: 15/12/2026 | Branch: `parte-28-fundo-vulcao`

## O que foi feito
Os dois fundos de vulcão que o Leonardo gerou no ChatGPT (pixel art) foram guardados e o primeiro já está ligado à Fase 3.

![sala de teste com o fundo do vulcão](imagens/parte_28_fundo_vulcao.png)

*A sala de teste com o fundo novo. Os retângulos cinza e marrom são blocos provisórios, a arte dos blocos ainda não existe.*

- `docs/conceitos/fundo_vulcao_1_v1.png` e `_2_v1.png`: as imagens originais (1672×941).
- `assets/cenarios/03_vulcao/fundo_vulcao_1.png` e `_2.png`: versões 960×540, do tamanho da tela do jogo.
- `jogo/fases/fundo.py`: tipo de camada novo, **`imagem`**. A pintura é espelhada e emendada com ela mesma, e por isso repete sem emenda visível e anda devagar (parallax, `fator_x = 0.05`).
- `config/fases.toml`: bloco `[03_vulcao]` com a pintura e uma camada de **brasas** subindo (desenhada por código).
- `scripts/sala_de_teste.py` agora usa esse fundo.
- Teste novo: o fundo monta e desenha com a câmera em 3 posições, sem sobrar a cor-chave.

## O que ficou de fora
- **O segundo fundo** (`fundo_vulcao_2`, com a cratera em erupção e mais lava) ficou guardado. Pretendo usá-lo na **arena da Fênix**.
- **Blocos do chão:** ainda provisórios.
- **Música:** ainda nenhuma no Vulcão.

## Atenção
A lava do jogo e a lava da pintura têm quase a mesma cor. Pode ficar difícil ver o que é perigo e o que é fundo. Vou escurecer um pouco a pintura atrás do jogo, ou dar um contorno claro à lava de verdade, quando o mapa existir e eu puder ver jogando.
