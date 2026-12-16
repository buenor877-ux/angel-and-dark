# Relatório: Parte 29, inimigos do Vulcão
Data: 15/12/2026 | Branch: `parte-29-inimigos-do-vulcao` | Proposta: `docs/10_fase_3_vulcao.md`

## O que foi feito
Os 3 inimigos da Fase 3, **desenhados por código** (retângulos com detalhes) até a arte do Leonardo chegar. Todos seguem a regra do jogo: **todo ataque tem aviso visível**.

![golem esquentando, socando e dividido; morcego avisando e mergulhando; salamandra](imagens/parte_29_inimigos_vulcao.png)

*Em cima: o golem esquenta e ergue o punho, soca o chão e, derrotado, vira dois pequenos. Embaixo: o morcego brilha laranja parado no ar e mergulha; a salamandra mostra só a cabeça antes de saltar da lava.*

## Os inimigos
**Salamandra** (`jogo/inimigos/salamandra.py`): vive na lava. O território dela é a faixa de salto, e **o fundo dele é a superfície da lava**.
- Escondida (2 s): só bolhas; não machuca e o golpe não pega.
- Aviso (0,6 s): bolhas aumentam, aparece a cabeça com os olhos acesos.
- Salto: pula em arco até onde você estava (sem sair do território) e machuca no ar.
- Exposta (0,5 s): pousa cansada na borda; não machuca e dá para pisar nela. Depois se esconde.

**Golem de magma** (`jogo/inimigos/golem_magma.py`): anda devagar; se você chega perto, **esquenta (fica vermelho) e ergue o punho** (0,7 s), soca o chão à frente (0,3 s, só ali machuca) e descansa (0,9 s). **Derrotado (pisão ou golpe), se divide em 2 golens pequenos**: metade do tamanho, mais rápidos, sem soco, que não se dividem de novo. Perder uma vida remove os pedaços e devolve o golem grande inteiro.

**Morcego de brasa** (`jogo/inimigos/morcego_brasa.py`): zigue-zague no teto. Quando você passa embaixo, **para no ar e brilha laranja** (0,5 s) e **mergulha em linha reta** até onde você estava. Depois sobe devagar (a hora de acertar) e espera 1,5 s antes de mergulhar de novo.

## Mudanças no jogo
- `jogo/inimigos/inimigo.py`: inimigos agora podem "ter filhos" (`nascidos`), e os filhos são marcados como `nascido`.
- `jogo/cenas/cena_fase.py`: a cena recolhe os pedaços do golem e, ao perder a vida, tira os pedaços.
- `jogo/fases/carregador_fases.py`: o Tiled aceita os objetos `salamandra`, `golem_magma` e `morcego_brasa` (o `golem_pequeno` só nasce da divisão, não vai no Tiled).
- `config/inimigos.toml`: todos os números (tempos, velocidades, cores) ficam ali.
- `scripts/sala_de_teste.py`: ganhou 2 trechos novos com os 3 inimigos.

## Testes
- Ruff: sem problemas.
- pytest: **420 de 420 passando** (eram 401). 19 novos em `tests/test_inimigos_vulcao.py`: aviso antes de cada ataque, salto em arco dentro do território, golem esquenta/soca/se divide (por pisão e por golpe), pedaços somem ao perder a vida, e todos desenham em todos os estados.

## Atenção
- Sem som próprio ainda: usam sons que já existem.
- **Legibilidade:** o morcego é escuro e o fundo do vulcão também é escuro e cheio de detalhes. Isso pode dificultar ver o morcego. Vou conferir jogando e, se precisar, clareio os inimigos ou dou contorno.
- O jogo real ainda não foi jogado com os inimigos; foram só testes e imagens.

## O que vem a seguir
O mapa `03_vulcao`, a Fênix corrompida, as músicas, os blocos do chão, e a arte dos inimigos quando você mandar as folhas (prompts 6.1 e 6.2).
