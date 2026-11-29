# Relatório: Parte 12, poderes de cenário e as melhorias dos ataques
Data: 29/11/2026 | Branch: `parte-12-poderes-cenario`

## O que foi pedido
- Os **2 poderes de cenário de cada personagem** (docs/03): teletransporte e super inteligência (Angel); supervelocidade e sombras (Dark).
- **Junto**, as melhorias que você pediu depois da Parte 11:
  1. o soco da Angel **joga o inimigo longe**, com um **estrondo**;
  2. o raio do Dark vira uma **descarga elétrica roxo-escura**;
  3. o buraco negro **suga o inimigo distorcendo** ele.
- A regra do jogo continua: **toda fase se vence com qualquer um dos dois** (docs/03).

## Como ficou

| Angel: teletransporte pelo tronco | Dark: sombra pela fresta das raízes |
|---|---|
| ![teletransporte](imagens/parte_12_angel_teletransporte.png) | ![sombra](imagens/parte_12_dark_sombra.png) |

| Angel: inteligência mostra o galho oculto | Dark: supervelocidade (rastro violeta) |
|---|---|
| ![inteligência](imagens/parte_12_angel_inteligencia.png) | ![velocidade](imagens/parte_12_dark_velocidade.png) |

| Soco: o javali voa girando + estrondo | Raio: descarga elétrica | Buraco negro: a planta esticando |
|---|---|---|
| ![soco](imagens/parte_12_soco_estrondo.png) | ![raio](imagens/parte_12_raio_eletrico.png) | ![buraco negro](imagens/parte_12_buraco_negro.png) |

## O que foi feito

### Teclas
- **Poder 1: L ou Shift. Poder 2: S ou seta para baixo.** L fica ao lado do J e do K (ataques); Shift e seta para baixo ficam perto das setas.
- A ajuda do HUD agora tem 2 linhas. A segunda mostra as 4 teclas de poder de quem está jogando.

### Os 4 poderes de cenário

| | Poder | Como funciona | Custo |
|---|---|---|---|
| **Angel** | **Teletransporte** (aperta) | Some e aparece **até 4 blocos à frente**, no lugar livre mais distante. **Atravessa paredes finas.** Se não houver lugar livre do outro lado, não acontece nada e não gasta. Dá para usar no ar e no cipó (solta o cipó). | 30 |
| | **Inteligência** (aperta) | Por **5 s**, ela enxerga o escondido: as **plataformas ocultas** aparecem com um contorno azul, e os **secretos** aparecem por cima da folhagem. Os olhos dela acendem. | 25 |
| **Dark** | **Velocidade** (segura) | Corre **70% mais rápido** e, por isso, **pula mais longe**. Deixa um rastro violeta. | 25 por segundo |
| | **Sombra** (segura) | Vira uma **sombra baixinha** (18 px) e passa por **frestas**. Como sombra não pula, não ataca e não agarra cipó. **Só levanta quando há espaço**: se a energia acabar embaixo de um tronco, ele continua sombra até sair. | 12 por segundo |

### Por que assim
- **Angel resolve com a cabeça e de longe; o Dark, com o corpo.** Isso segue as fichas (docs/05). Os dois poderes da Angel são de **um toque** (pensar e decidir). Os do Dark são de **segurar** (tempo certo de entrar e sair).
- **Inteligência sem "trava":** a plataforma oculta é **sólida para os dois**. O Dark também pisa nela, só não a vê. Assim a regra "vencível com qualquer um" vale até para o que está escondido.
- **O teletransporte procura o lugar livre mais distante** (até 4 blocos). Por isso ele funciona colado no tronco e também em campo aberto, sem prender a Angel dentro de uma parede.

### As 3 melhorias dos ataques
1. **Soco da Angel:** o inimigo acertado **voa longe em arco, girando**, e some. O **estrondo** é visual por enquanto: dois anéis de onda de choque, poeira saindo do ponto do impacto e a tela tremendo forte (8 px), acalmando aos poucos. O som de verdade entra na Parte 15.
2. **Raio do Dark:** virou uma **descarga elétrica em zigue-zague**, com corpo roxo-escuro, miolo violeta e galhinhos. A forma muda 30 vezes por segundo. O risco fino de aviso antes do raio continua.
3. **Buraco negro:** quem está sendo puxado **estica e inclina** em direção ao centro, cada vez mais à medida que chega perto. Ao ser sugado, ele **encolhe girando** até sumir no centro.

### Na Floresta: ensinar os poderes
- **Tronco gigante (tela 1, coluna 15).** Ele vai do chão até o céu, e entre as raízes fica uma **fresta** de 1 bloco. Sem poder não se passa: a **Angel se teletransporta** através do tronco e o **Dark passa por baixo como sombra**. Fica logo no começo e sem inimigos por perto: é o lugar seguro para aprender os poderes.
- **Galho oculto (sobre a água das colunas 30–32).** É um galho invisível embaixo do arco de orbes. Com a inteligência, a Angel o vê. Ele é **de mão única**: quem pula o buraco por baixo não bate a cabeça em algo invisível.
- **Atalhos:** com os poderes, os dois agora têm **um caminho a mais** no buraco largo e no vão do fim. A Angel pula e se teletransporta no ar; o Dark pula com supervelocidade. O cipó e o galho podre continuam sendo o caminho de quem não usa os poderes.

## O teste de alcance agora é por personagem
O BFS antigo não enxergava paredes: para ele, o chão embaixo do tronco era um caminho livre. Agora:
- **Trechos:** cada chão é **cortado** onde uma parede atravessa a altura do corpo. Se o corte deixa um vão embaixo onde a sombra cabe, ele vira uma **fresta**.
- **Paredes no caminho:** um pulo não passa por um bloco alto demais entre os dois chãos.
- **Por personagem:** a **Angel** soma o teletransporte (pulo + 4 blocos no ar, atravessando paredes que cabem nele); o **Dark** soma a supervelocidade (pulo mais longo) e as frestas.
- **A regra virou teste:** **toda a Floresta é alcançável com a Angel** e **toda é alcançável com o Dark**, separadamente. Orbes, secretos, checkpoint e bandeira também.
- E o contrário: **sem nenhum poder, o tronco fecha o caminho**.

## Mudanças no mapa (confira, por favor)
- **Camada nova `troncos`** (com `parede = true`): o tronco gigante na coluna 15, das linhas 0 a 24 (bloco 118) e 25 (as raízes, bloco 138). A linha 26 fica livre: é a fresta. Camadas com `parede = true` são sólidas, mas o topo **não conta como chão** (ninguém precisa pisar no alto do tronco).
- **Camada nova `ocultos`** (com `oculto = true` e `galho = true`): o galho invisível na linha 23, colunas 30 a 32 (blocos 119, 120 e 140). Sem `galho = true`, uma camada oculta vira chão sólido invisível.
- Nada mais mudou. As orbes continuam 100.

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **220 de 220 passando** (eram 197). São 23 novos.
- **Poderes (`tests/test_poderes.py`):**
  - **teletransporte:** atravessa parede fina e gasta energia; em campo aberto vai até a distância máxima; não entra em parede grossa e não gasta; respeita a recarga;
  - **inteligência:** liga por 5 s e gasta; na cena, mostra a plataforma oculta;
  - **velocidade:** corre 1,7× e gasta por segundo; acaba junto com a energia; pula mais longe (mais de 1,5× a distância);
  - **sombra:** passa pela fresta (de pé, bate); não levanta embaixo do tronco mesmo sem energia, só depois de sair; não pula nem ataca; só liga no chão; o checkpoint desfaz a sombra;
  - a ajuda mostra os 4 poderes de cada um.
- **Melhorias:**
  - o soco **joga o javali mais de 150 px** para a frente, a tela treme forte e o tremor vai acalmando;
  - o miolo do raio **sobe e desce** mais que o zigue configurado;
  - o buraco negro **estica** o inimigo enquanto puxa e depois o **suga**, até ele sumir.
- **Alcance (`tests/test_fase.py`):**
  - toda superfície e a bandeira são alcançáveis **com a Angel** e **com o Dark**;
  - sem poderes, o tronco fecha o caminho;
  - o tronco tem uma fresta onde a sombra cabe e o corpo de pé não, e ele cabe no teletransporte;
  - o galho oculto é invisível no desenho normal e é de mão única;
  - o buraco largo e o vão do fim: sem poderes, só com o cipó ou o galho podre; com o poder de cada um, também.
- **Jogo rodado sem janela, na Floresta de verdade** (com os comandos de tecla):
  - a Angel anda até o tronco, se teletransporta e aparece do outro lado;
  - o Dark vira sombra, passa pela fresta e levanta;
  - a supervelocidade chega a 442 px/s;
  - o soco arremessa o javali;
  - as 8 imagens acima.
- **Desempenho (PC):** o quadro com a inteligência ligada leva 2,0 ms, e sem ela 1,9 ms.
- **Versão web:** `scripts/montar_web.py` montou sem erro. O pacote tem **76 KB** (era 70).

## Problemas encontrados
1. **O BFS antigo não via paredes.** O tronco não fazia diferença no teste. Ele foi reescrito com trechos, paredes e poderes (acima).
2. **O BFS novo ficou lento no começo (45 s).** Ele relia o arquivo TOML a cada comparação de dois chãos. Agora lê uma vez só, e a bateria de testes da fase roda em 2,5 s.
3. **Falso alarme na foto da supervelocidade.** O Dark parecia parar, mas tinha batido numa plataforma alta. A foto foi tirada no começo da fase.

## Decisões que tomei sozinho (para você revisar)
- **Teclas L/Shift e S/seta para baixo.** "Para baixo" combina com a sombra (agachar).
- **A plataforma oculta é sólida para os dois** (o Dark pisa, só não vê).
- **Sombra não é invulnerável.** Inimigos ainda machucam. É só um jeito de passar por frestas.
- **O teletransporte não atravessa o chão para baixo nem para cima:** só para a frente, no sentido em que ela olha.
- **Os atalhos com poder** (buraco largo e vão do fim) ficaram de propósito. É o "motivo para jogar de novo com o outro personagem" do docs/04.

## Arquivos
- **Novos:**
  - `tests/test_poderes.py`;
  - capturas em `docs/relatorios/imagens/parte_12_*.png`;
  - este relatório.
- **Alterados:**
  - `jogo/personagens/angel.py` (teletransporte, inteligência) e `dark.py` (velocidade, sombra, rastro);
  - `jogo/personagens/personagem.py` (ganchos para os poderes: velocidade, pular, atacar, agarrar);
  - `jogo/personagens/habilidades/golpes.py` (estrondo, descarga, buraco que suga, lampejo do teletransporte);
  - `jogo/inimigos/inimigo.py` (voar longe, ser sugado, esticar);
  - `jogo/nucleo/controles.py` (teclas dos poderes);
  - `jogo/fases/carregador_fases.py` e `fase.py` (camadas `oculto` e `parede`);
  - `jogo/cenas/cena_fase.py` (visão da Angel, ajuda em 2 linhas);
  - `jogo/interface/hud.py`;
  - `config/poderes.toml`;
  - `assets/mapas/01_floresta.tmx` (tronco e galho oculto);
  - `tests/test_fase.py` (alcance por personagem) e `tests/test_ataques.py`.
- **Arte e som:** nada novo. Tudo é desenhado por código ou com blocos da Kenney.

## Para debater
1. **O tronco logo no começo:** você gostou de os poderes serem obrigatórios já na tela 1? A alternativa é deixar o tronco num caminho opcional.
2. **Custos:** o teletransporte custa 30 (3 seguidos esvaziam a barra) e a velocidade custa 25 por segundo. Jogando, dá para sentir se está caro ou barato.
3. **A inteligência mostra só o escondido.** Uma ideia para depois: mostrar também o **ponto fraco** dos inimigos e do sub-chefe (combina com a Parte 13).
4. **Próxima: Parte 13, o sub-chefe Árvore Anciã**, que vai ter vida e usar o dano dos ataques.
