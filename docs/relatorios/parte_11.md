# Relatório: Parte 11, ataques de Angel e Dark e a barra de energia
Data: 29/11/2026 | Branch: `parte-11-ataques`

## O que foi pedido
- Primeira das 5 partes combinadas (11 ataques e energia; 12 poderes de cenário; 13 sub-chefe Árvore Anciã; 14 arte dos personagens; 15 som e música).
- Os **2 ataques de cada personagem** (docs/03 e docs/05) e a **barra de energia** aprovada em 26/11.
- Ficou comigo: como cada ataque funciona, as teclas e os números.

## Como ficou

| Angel: poder de luz (com as asas) | Angel: super força |
|---|---|
| ![luz](imagens/parte_11_angel_luz.png) | ![força](imagens/parte_11_angel_forca.png) |

| Dark: raio negro | Dark: buraco negro |
|---|---|
| ![raio](imagens/parte_11_dark_raio.png) | ![escuridão](imagens/parte_11_dark_escuridao.png) |

## O que foi feito

### Teclas
- **Ataque 1: J ou Z. Ataque 2: K ou X.** J/K para quem joga com A/D; Z/X para quem joga com as setas.
- **Um aperto = um ataque** (segurar não repete). Cada ataque tem uma recarga própria.
- A linha de ajuda do HUD mostra o nome dos ataques de quem está jogando (ex.: "J/Z: Luz   K/X: Força").

### Os 4 ataques

| | Ataque | Como funciona | Custo | Dano* |
|---|---|---|---|---|
| **Angel** | **Luz** | Disparo rápido em linha reta. Derruba o **primeiro** inimigo e some. Para em parede e depois de 520 px. | 10 | 1 |
| | **Força** | Soco curto à frente (46 px). Acerta **todos** ali e **rebate as sementes** da planta. A tela treme se acertar algo. | 25 | 2 |
| **Dark** | **Raio** | Um risco fino de **aviso** (0,12 s) e depois um raio de até 300 px que atravessa **todos** os inimigos da linha. Para na parede. A tela treme. | 15 | 2 |
| | **Escuridão** | Uma esfera voa 0,4 s (ou até bater) e vira um **buraco negro** por 1,2 s. Puxa os inimigos num raio de 140 px; quem chega ao centro, ou fica 0,5 s dentro, é **sugado**. Também suga as sementes. | 35 | 3 |

\* Os inimigos de hoje caem com 1 golpe de qualquer ataque, como no pisão. O **dano** vai valer para quem tem vida: o sub-chefe da Parte 13.

### Por que assim (a personalidade de cada um, docs/05)
- **Angel = ágil e de longe.** A luz é a mais rápida e a mais barata: dá para atirar várias vezes seguidas. A força é a defesa de perto, e rebater semente é a resposta dela à planta.
- **Dark = pesado e de perto.** Os dois ataques **demoram um pouco para sair** (o aviso do raio, o voo da esfera), mas acertam **vários de uma vez** e fazem a tela tremer. Com a Angel o jogador pensa em distância; com o Dark, em **tempo certo**.
- **Os ataques também avisam.** A regra do jogo é "todo ataque tem aviso" (docs/04). O risco do raio vale para o próprio Dark: o jogador vê onde o raio vai passar.

### Barra de energia
- Fica embaixo dos corações, na cor do personagem (dourada na Angel, violeta no Dark).
- **Começa cheia (100).** Cada ataque gasta o seu custo.
- **Volta sozinha (14 por segundo)** depois de 0,6 s sem atacar. Assim não dá para atirar sem parar, mas também não falta energia por muito tempo.
- **Cada orbe dá 4 de energia.** É mais um motivo para pegar as orbes.
- **Sem energia o bastante:** o ataque não sai e a moldura da barra **pisca vermelha**.
- Ao perder uma vida, a energia volta cheia, como os corações.

### O aviso visual do poder (docs/05)
- **Angel:** **asas de luz** (branco e dourado, com contorno azul-claro) abrem atrás dela por 0,35 s.
- **Dark:** uma **sombra violeta** em volta dele e fiapos de fumaça saindo.
- São provisórios, feitos com formas simples. Na Parte 14 (arte), eles viram parte do sprite.

### Outros detalhes
- **Dá para atacar pendurado no cipó.**
- **Sendo empurrado** (logo depois de levar dano), não dá para atacar.
- **Cada golpe acerta cada inimigo uma vez só.** O raio que passa por um inimigo não tira dano dele a cada quadro.
- **Tremor da tela:** só o mundo treme; o HUD fica parado.

## Como o código está organizado
- `jogo/personagens/habilidades/energia.py`: a barra de energia (gastar, recarregar, avisar).
- `jogo/personagens/habilidades/golpes.py`: os 4 golpes. Todo golpe nasce com `(config, corpo de quem atacou, direção)`.
- **O personagem não sabe de inimigos.** Ele só cria o golpe e o coloca em `golpes_novos`. A **cena** recolhe e cuida da lista, como já fazia com as sementes da planta. É o mesmo desenho dos projéteis, ao contrário.
- **Qual golpe cada ataque cria** é escolhido pelo `tipo` no `config/poderes.toml`. Trocar um ataque de personagem é mudar uma linha.
- O inimigo ganhou `levar_golpe(dano)`. Nos inimigos comuns, ele chama `derrotar()`. O sub-chefe vai descontar o dano da vida.

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **197 de 197 passando** (eram 175). São 22 novos, em `tests/test_ataques.py`:
  - **energia:** gasta; não deixa gastar o que não tem e avisa; só volta depois da pausa; não passa do máximo; orbe dá energia;
  - **personagem:** cada um tem os 2 ataques dele; um aperto é um ataque e a recarga segura o próximo; sem energia não ataca; o ataque sai para o lado em que ele olha; sendo empurrado não ataca; pendurado no cipó ataca;
  - **luz:** derruba o primeiro e some; para na parede; tem alcance;
  - **força:** acerta perto, rebate a semente, não alcança longe;
  - **raio:** avisa antes (sem acertar nem tremer) e depois atravessa 2 inimigos; para na parede;
  - **escuridão:** vira buraco negro, puxa o inimigo para o centro, suga a semente e o inimigo, não pega quem está longe;
  - **cada golpe acerta cada alvo uma vez só** (testado com um alvo que tem vida, como o sub-chefe vai ter);
  - **na cena (Angel e Dark):** o ataque derrota o javali, a tela treme com o Dark e não com a luz da Angel, e o golpe sai da lista quando acaba;
  - orbe na cena dá energia; perder vida enche a energia;
  - a ajuda mostra os ataques de cada um;
  - todos os golpes desenham numa tela comum (sem transparência por pixel).
- **Jogo rodado sem janela, na Floresta de verdade:** a luz derrota o javali da tela 2; o soco rebate a semente da planta; o raio derrota o javali; o buraco negro suga a planta (as imagens acima).
- **Desempenho (PC):** cada golpe custa de 0,01 a 0,05 ms por quadro.
- **Versão web:** `scripts/montar_web.py` montou sem erro. O pacote tem **70 KB** (era 62), e os arquivos novos estão nele.

## Problemas encontrados
1. **Foto falsa na primeira tentativa.** Pus o personagem dentro de uma plataforma alta, e a luz parecia não acertar o javali. O problema era o script das fotos, não o ataque.

## Decisões que tomei sozinho (para você revisar)
- **Teclas J/K e Z/X.** São as mais comuns em jogos de plataforma no teclado.
- **Os inimigos de hoje caem com 1 golpe.** Ficou igual ao pisão. Se quiser inimigos mais resistentes (ex.: o javali aguenta 2 luzes), basta dar vida a eles.
- **A super força rebate sementes** e o buraco negro as suga. Cada personagem tem uma defesa contra a planta.
- **A vespa voa alta demais** para o buraco negro no chão. Para pegar a vespa, o Dark solta a esfera no ar (pulando) ou usa o raio.
- **Energia cheia ao voltar ao checkpoint**, igual aos corações.

## Arquivos
- **Novos:**
  - `jogo/personagens/habilidades/energia.py` e `golpes.py`;
  - `config/poderes.toml`;
  - `tests/test_ataques.py`;
  - capturas em `docs/relatorios/imagens/parte_11_*.png`;
  - este relatório.
- **Alterados:**
  - `jogo/personagens/personagem.py` (energia, ataques, aviso visual do poder);
  - `jogo/personagens/angel.py` (asas de luz) e `dark.py` (sombra violeta);
  - `jogo/nucleo/controles.py` (teclas de ataque);
  - `jogo/inimigos/inimigo.py` (`levar_golpe`);
  - `jogo/cenas/cena_fase.py` (lista de golpes, tremor da tela, energia nas orbes, ajuda);
  - `jogo/interface/hud.py` (barra de energia).
- **Arte e som:** nada novo. Os ataques são desenhados por código. O som entra na Parte 15.

## Para debater
1. **Os números estão bons?** Custos, recargas e a energia (14/s depois de 0,6 s) estão em `config/poderes.toml`. Jogando, dá para sentir se a Angel atira demais ou se o Dark fica sem energia rápido.
2. **O pisão continua derrotando tudo.** Quer que algum inimigo só caia com ataque (ex.: um com espinhos em cima)? Isso daria motivo para usar os poderes.
3. **Inimigos com vida:** hoje 1 golpe derruba qualquer um. Na Parte 13, o sub-chefe vai ter vida de verdade.
4. **As asas e a sombra** estão provisórias. Na Parte 14 elas entram no sprite.
5. **Próxima: Parte 12, os poderes de cenário** (teletransporte e super inteligência da Angel; supervelocidade e sombras do Dark). A regra da fase continua: **tudo vencível com qualquer um dos dois**.
