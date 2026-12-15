# Relatório: Parte 27, lava, gêiseres e plataformas que afundam
Data: 15/12/2026 | Branch: `parte-27-lava-e-geiseres` | Proposta aprovada: `docs/10_fase_3_vulcao.md` (respostas na seção 9)

## O que foi pedido
A Fase 3 (Vulcão) foi aprovada. Esta é a 1ª parte: **as 3 mecânicas de cenário**. O mapa e o fundo vêm depois, por isso as imagens abaixo são de teste.

![lava baixa, avisando, subindo e cheia; gêiser quieto, avisando e jorrando](imagens/parte_27_lava_geiser.png)

*Da esquerda para a direita: lava baixa, lava avisando (fagulhas e borda piscando), lava subindo, lava cheia; gêiser quieto, gêiser avisando (bico brilha) e gêiser jorrando.*

## 1. A lava (`jogo/cenario/lava.py`)
**No Tiled:** um retângulo `lava` é até onde ela chega no ponto mais alto. Propriedades: `atraso`, `rapida` (o ritmo veloz da fuga) e `fixa` (poça sempre cheia, para a salamandra).

**O ritmo** (`config/cenario.toml`, bloco `[lava]`): baixa 2 s → **aviso 1 s** (borbulha, fagulhas e a borda pisca) → sobe 3 s → alta 1,5 s → desce 3 s.

**O dano (decisão do Leonardo):** encostar tira **1 coração e devolve o personagem ao último chão seguro**. Chão seguro = onde ele estava firme no chão, **fora da área da lava e do gêiser** e **fora de plataformas que caem ou afundam** (se não, ele voltaria para um lugar que pode ter sumido). Raspar a superfície por cima não machuca.

## 2. O gêiser
**No Tiled:** retângulo `geiser` (a coluna, do bico ao topo). Propriedades: `atraso` e `quieto` (para ficar fora de fase com o vizinho).
Quieto 2 s → **o bico brilha 0,8 s** (aviso) → jorra 1 s. A coluna machuca como um espinho (empurra, sem devolver ao chão seguro).

## 3. A plataforma que afunda
Camada de blocos com a propriedade `afunda` no Tiled. É a mesma peça do **galho podre**, com tempos próprios: treme 0,6 s (o aviso), afunda devagar e volta em 3 s. Fica no bloco `[plataforma_afunda]`.

## Testes
- Ruff: sem problemas.
- pytest: **400 de 400 passando** (eram 380). São 20 novos, em `tests/test_lava.py`:
  - o ritmo completo da lava, a rápida, o atraso, a poça fixa e o recomeço;
  - a lava só machuca quem está dentro dela (baixa, não pega quem está numa plataforma alta);
  - o gêiser só machuca jorrando e dentro da coluna; fora de fase e com `quieto` próprio;
  - a plataforma treme, afunda, volta e afunda mais devagar que o galho;
  - na cena: as peças são criadas, a lava tira 1 coração e devolve ao chão seguro, chão dentro da lava ou numa plataforma que afunda não vira chão seguro, o gêiser machuca, perder a vida recomeça o ritmo, e tudo desenha em todos os estados.

## Decisões que tomei sozinho (para você revisar)
- **Os tempos** (2 / 1 / 3 / 1,5 / 3 s) são os da proposta; vou ajustar jogando no mapa de verdade.
- **Sem sons novos** nesta parte: a lava e o gêiser ainda não têm som próprio (vêm com a música).
- **A lava é desenhada por código** (ondas, brilho e fagulhas). Quando o cenário do vulcão chegar, posso trocar por arte.
- **O inimigo** e o chefe não são afetados pela lava.

## O que vem a seguir
Parte 28: os 3 inimigos (salamandra, golem de magma, morcego de brasa), ainda desenhados por código. Depois: o mapa 03_vulcao com o **fundo do vulcão**, a Fênix, e a música (mais enigmática, como você pediu).
