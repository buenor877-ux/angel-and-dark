# Relatório: Parte 30, Fênix corrompida
Data: 15/12/2026 | Branch: `parte-30-fenix-corrompida` | Proposta: `docs/10_fase_3_vulcao.md` (seção 4)

## O que foi feito
O sub-chefe da Fase 3, desenhado por código até a arte do Leonardo chegar (prompt 6.2).

![mergulho avisando, cansada no chão, chuva de penas, enchente avisando, explosões e purificada](imagens/parte_30_fenix.png)

*Da esquerda para a direita, em cima: o aviso do mergulho (ela brilha e a linha mostra o alvo), ela cansada no chão depois de cair, e a chuva de penas. Embaixo: a enchente avisando (o chão racha e brilha), a lava cheia com as marcas das explosões, e a Fênix purificada, dourada.*

## A luta (vida 28, as duas etapas)
**Etapa 1:** mergulho, chuva de penas, mergulho, chuva de penas...
- **Mergulho:** ela sobe e brilha; uma **linha e um círculo no chão** marcam onde você estava. A linha é uma promessa: o alvo não muda durante o aviso (1,2 s). Depois cai em linha reta (620 px/s), fica **cansada no chão 0,8 s** (a hora de acertar) e volta ao poleiro.
- **Chuva de penas:** abre as asas (0,9 s de aviso) e solta penas de fogo em leque, em arco.

**Etapa 2 (vida 14 ou menos):** antes de qualquer outro ataque vem a **enchente**: a arena treme e borbulha por 2 s (corra para as plataformas), a lava sobe em 1,6 s e **o chão some, só sobram as plataformas**. Depois: mergulhos mais rápidos (820 px/s), avisos mais curtos e as **explosões**: três marcas brilham no chão (0,7 s) e sobem colunas de fogo onde você pisa. Ciclo: mergulho, explosões, penas, explosões.

**Lava da arena:** tira 1 coração e leva você ao topo da **plataforma mais próxima** (não ao início da fase, porque o chão não existe mais).

**Purificada:** fica dourada e branca, a lava abaixa, o chão volta e a bandeira fica ao alcance.

## Como funciona no código
- `jogo/inimigos/chefes/fenix_corrompida.py`: a luta inteira. O **chão da arena é dela** (`piso`, os últimos 40 px da arena): não se desenha no Tiled. Ela diz à cena quais sólidos somar (`solidos_extra`) e onde está a lava.
- `jogo/cenas/cena_fase.py`: soma o chão da Fênix aos sólidos e trata a lava dela.
- `config/chefes.toml`: todos os números e cores. `carregador_fases.py`: o Tiled aceita o objeto `fenix_corrompida`.
- `scripts/sala_de_teste.py fenix`: abre a luta numa arena de teste.

## Testes
- Ruff: sem problemas.
- pytest: **436 de 436 passando** (eram 420). 16 novos em `tests/test_fenix.py`: dorme até acordar; a linha do mergulho não muda durante o aviso e ela cai exatamente onde marcou; cansada e volta ao poleiro; penas só depois do aviso e em leque; a enchente vem uma vez só, antes de tudo na etapa 2, e o chão some; a lava só machuca quem está dentro; ponto seguro na plataforma; explosões só depois do aviso; purificação devolve o chão; na cena, a lava tira 1 coração e leva à plataforma; perder a vida reinicia a luta.

## Decisões minhas e atenção
- **A arena precisa caber na tela** (altura de uns 470 px): senão não dá para ver a Fênix no alto e o chão ao mesmo tempo. Ficou assim no teste.
- **Os números** (tempos, velocidades, tamanho do leque) são um primeiro palpite. Só jogando para acertar.
- Sem sons próprios: usam sons que já existem. Sem música ainda.
- Não joguei a luta de verdade; foram testes e imagens.

## O que vem a seguir
O mapa `03_vulcao` (6 telas, com a arena da Fênix no fim), os blocos do chão, as músicas, e a arte da Fênix e dos inimigos quando você mandar as folhas.
