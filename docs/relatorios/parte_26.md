# Parte 26: arte do General do Vento

O sub-chefe da Fase 2 sai do desenho por código e passa a usar a folha do ChatGPT (`docs/conceitos/general_do_vento_sprites_v1.png`, prompt da seção 6.2 do docs/09).

![o General em cada momento](imagens/parte_26_general.png)

*Da esquerda para a direita: parado, recuando (aviso da investida, vermelho), investindo, girando a lança (rajada), pulando, cravando a lança (a onda de choque aparece em volta), purificado e purificando (o cavaleiro de prata vai aparecendo por cima).*

## O que mudou
- `scripts/recortar_sprites.py` recorta a folha em `assets/imagens/inimigos/general_do_vento.png/.toml`. **Esta folha olha para a direita** (as outras olham para a esquerda): o TOML guarda isso e o jogo vira o quadro sozinho.
- O General escolhe o quadro pelo que faz (`animacao()`): parado (2 quadros), recuando, investindo (2), girando (2), pulo, cravando e purificado.
- Continuam desenhados por código, por cima do sprite: a rajada de vento, a onda de choque, o chão rachando e os brilhos da purificação.
- Avisos como antes: o sprite pisca vermelho (vermelho = "vou atacar") e pisca branco ao levar o golpe. Purificando, o cavaleiro de prata aparece aos poucos por cima do roxo.

## Decisões minhas
- Tamanho: o quadro parado tem 124 px de altura (o corpo de colisão continua 72 x 108; a lança passa por cima da cabeça).
- A lança do sprite na investida é mais comprida que a área que machuca (50 px). Quem é tocado só pela ponta visual não leva dano: o jogo perdoa. Se quiser, aumento `alcance_lanca` no `config/chefes.toml`.
- Na rajada, a folha tem 2 quadros girando; alternam 7 vezes por segundo no aviso e 14 no vento.
- Sem a folha, o desenho por código continua funcionando.

## Testes
pytest: **380 passando** (eram 379). Ruff sem problemas. Novo teste desenha todos os momentos do General, olhando para os dois lados.
