# Relatório: Parte 20, o save (recordes e opções)
Data: 30/11/2026 | Branch: `parte-20-save` (feita em cima da `parte-19-pausa`)

## O que foi feito
O jogo esquecia tudo quando fechava. Agora ele guarda:
- **os recordes de cada fase, por personagem:** mais orbes, mais secretos, menor tempo e menos mortes. É o "registro de tempo e mortes por fase" do docs/04, um motivo para jogar de novo;
- **as opções:** os volumes da pausa (Parte 19) e se o som está ligado (a tecla M).

Fiz sozinho, enquanto você estava fora: revise as escolhas abaixo.

## Como ficou
| Fim da fase: tempo, mortes e recordes | O recorde no cartão da escolha |
|---|---|
| ![concluída](imagens/parte_20_concluida.png) | ![escolha](imagens/parte_20_escolha.png) |

- **No fim da fase**, o resumo ganhou uma linha com **tempo e mortes**. O que bater o recorde ganha **"(recorde!)"**.
- **Na escolha**, cada cartão mostra o recorde daquele personagem na Floresta: o tempo, as orbes e os secretos. Quem ainda não terminou aparece como "ainda não concluída".
- **Angel e Dark têm recordes separados.** Dá para tentar bater com cada um.
- **Cada número é o melhor de todas as vezes, separado dos outros.** Exemplo: numa vez você pegou mais orbes, noutra foi mais rápido; o recorde guarda as duas coisas.
- **A 1ª vez que conclui não aparece como "recorde"**, só começa a contar. A partir da 2ª, o que melhorar ganha a marca.
- **"Mortes"** são as vidas perdidas naquela tentativa.
- **O tempo** conta só o jogo andando, sem a pausa.

## Onde fica guardado
| Onde o jogo roda | Onde fica o save |
|---|---|
| PC | Um arquivo na pasta do seu usuário: `~/.angel_and_dark/save.json` (dá para abrir e ler) |
| Navegador (itch.io) | O `localStorage`, o "cantinho" que o navegador guarda para cada site. O pygbag dá acesso a ele. |

- **Um save estragado ou de uma versão que o jogo não conhece não quebra nada:** começa do zero.
- **As opções só são gravadas quando mudam**, para não escrever à toa.

## Como está organizado
- `jogo/nucleo/save.py`: o save. A pasta `nucleo/` foi a combinada para ele (docs/08).
  - `registrar` junta um resultado ao recorde e devolve o que melhorou;
  - `recorde` lê o recorde;
  - `guardar_opcoes` guarda as opções.
- `jogo/nucleo/jogo.py`: cria o save ao abrir, volta os volumes e o "som ligado" da última vez e grava quando o M é apertado.
- `jogo/cenas/cena_fase.py`:
  - conta as mortes;
  - ao concluir, registra o resultado;
  - mostra a linha de tempo e mortes;
  - ao fechar a pausa, grava os volumes.
- `jogo/cenas/cena_escolha.py`: a linha de recorde em cada cartão.

## Testes
- Ruff: sem problemas (`check` e `format`).
- pytest: **324 de 324 passando** (eram 315). São 9 novos, em `tests/test_save.py`.
- **O save** (num arquivo temporário, para não mexer no save de verdade):
  - começa vazio, guarda no arquivo e lê de novo ao "abrir o jogo outra vez";
  - cada recorde é o melhor separado, e ele devolve só o que melhorou;
  - Angel e Dark são separados;
  - um save estragado ou de versão desconhecida começa do zero;
  - as opções só gravam quando mudam;
  - o tempo aparece como "2:05".
- **No jogo:**
  - concluir a fase guarda o recorde (com 1 morte e 1 orbe) e ele aparece na escolha;
  - bater o tempo aparece como "(recorde!)" no resumo;
  - mudar o volume na pausa fica guardado.
- **Testado no navegador do app (versão web):**
  - mudei o volume da música na pausa e o save apareceu no `localStorage`;
  - **recarreguei a página** e a pausa voltou com o volume que eu deixei;
  - depois apaguei esse save de teste.

## Decisões que tomei sozinho (para você revisar)
- **Os recordes guardados** são orbes, secretos, tempo e mortes, os do docs/04. Dá para guardar mais coisas depois, como as fases liberadas quando houver a fase 2.
- **O recorde é por personagem.** Assim, jogar com o outro vale a pena (docs/04: "caminho diferente para Angel e Dark").
- **Não tem tela de "apagar save"** ainda. No PC, é só apagar o arquivo.
