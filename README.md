# Aquário ASCII

**Português** · [English](README.en.md)

Um aquário animado, feito só de caracteres, que mora no canto da área de trabalho do Windows. Os peixes comem, crescem, brincam, botam ovos e reagem a você e ao seu PC.

![Prévia do aquário](previa.gif)

*Prévia gerada por simulação. No Windows, o fundo escuro fica transparente.*

## Baixar

Na página da [última versão](../../releases/latest) há dois arquivos. Escolha um:

- **`AquarioASCII.exe`:** o mais fácil. Dois cliques e pronto: não precisa instalar nada, nem o Python, que já vem dentro dele. Link direto, sempre da versão mais nova: [AquarioASCII.exe](../../releases/latest/download/AquarioASCII.exe).
- **`aquario.pyw`:** mais leve e abre mais rápido. Dê dois cliques. Precisa do Python 3.8 ou mais novo, com a opção **tcl/tk and IDLE** marcada na instalação.

As versões novas viram release sozinhas (as grandes na hora, as correções todo domingo), então o link acima sempre baixa a mais recente. Para o aquário se atualizar sozinho toda vez que abrir, ligue **Ajustes → Atualização → Instalar sozinho, sempre que abrir**.

O Windows pode avisar que o `.exe` é de um editor desconhecido. Isso acontece porque ele não tem assinatura digital paga. O código é todo aberto aqui no repositório.

## Como usar

- Passe o mouse no aquário para ver o painel e os botões.
- Clique na água para jogar comida e num peixe para fazer carinho. Segure um peixe para levá-lo.
- Arraste pela areia para mover o aquário e pelas bordas para esticar.
- Clique com o botão direito, ou em `[menu]`, para ver todas as opções.
- O ícone perto do relógio do Windows mostra e esconde o aquário.

| Atalho | Faz |
| --- | --- |
| Ctrl+Alt+A | Alimentar |
| Ctrl+Alt+H | Esconder e mostrar |
| Ctrl+Alt+M | Abrir o menu |

## O menu

- **No topo:** alimentar, carinho e camarão. Limpar, podar e abrir a garrafa só aparecem quando há o que fazer.
- **Peixes:** escolher, renomear, mudar o tamanho, soltar, enviar a um amigo e receber de um amigo.
- **Loja:** peixes, casal, isca, brinquedos, enfeites e temas, com o saldo de moedas no título.
- **Aquário:** tema, enfeites, água, chão, algas, efeitos, relógio e clima.
- **Foco:** sessões de 15, 25 ou 50 minutos, que rendem moedas.
- **Coleção:** espécies, visitantes, conquistas, árvore da família, foto e GIF.
- **Ajustes:** janela, zoom, fluidez, lembretes, comida automática, reações ao PC, atalhos, idioma e atualização.

## O que ele faz

**Peixes**

- Até 8 peixes de 7 espécies: peixinho, palhaço, cascudo, baiacu, cavalo-marinho, água-viva e peixe-espada
- Crescem em 6 fases, dormem à noite, seguem o mouse e mastigam ao comer
- Cada um tem um jeito: curioso, tímido, guloso, brincalhão ou preguiçoso
- Dois adultos felizes botam um ovo. O filhote mistura as cores dos pais e herda a espécie e o jeito de um deles. Às vezes nasce um lendário
- Brincam de pega-pega, empurram a bolinha e atravessam o anel

**Visitantes**

- 18 visitantes, como tubarão, baleia, tartaruga, mergulhador e garrafa com mensagem
- Alguns são raros, e outros só aparecem à noite, em outubro ou em dezembro

**Cuidados e progresso**

- A fome, a sujeira e as algas avançam mesmo com o programa fechado, mas os peixes nunca morrem
- Lembretes: um peixe aparece com uma plaquinha, como "beber água"
- Comida automática nos horários que você escolher
- 26 conquistas, 4 delas secretas

**Ambiente**

- 4 temas, 4 enfeites, água salgada ou doce, chão de areia, cascalho ou pedras e 3 tipos de algas
- Luz que muda com o nascer e o pôr do sol da sua cidade, e chuva quando chove lá
- Decorações de carnaval, outono, festa junina, Halloween, Natal e ano-novo
- Relógio e clima em qualquer ponto do aquário

**No Windows**

- Fica por cima das janelas ou só na área de trabalho, e some durante jogos em tela cheia
- Reage a cliques por perto, ao seu ritmo de uso, à CPU, à queda da internet e ao som
- Tira foto e grava GIF do aquário, salvos em Imagens
- Inicia com o Windows, se você quiser

## Trocar peixes com amigos

Em **Peixes > Enviar a um amigo**, o peixe vira um código de texto, copiado automaticamente. Seu amigo cola em **Peixes > Receber peixe de um amigo** e ganha uma cópia, como alevino, com a mesma cor, espécie e jeito. O seu peixe continua com você.

## Moedas

| Ganha | | Gasta | |
| --- | --- | --- | --- |
| Para começar | 50 | Camarão | 5 |
| Cada minuto de foco | 1 | Isca para visitantes | 10 |
| Limpar ou podar, a partir de 40% | 3 | Formar casal | 20 |
| Conquista comum | 10 | Peixe novo | 30 a 70 |
| Conquista secreta | 25 | Enfeites e brinquedos | 15 a 50 |
| Garrafa com mensagem | 15 | Temas | 40 |

## Atualização

Em **Ajustes > Atualização**, o programa confere se há uma versão mais nova aqui no GitHub. Se houver, ele mostra a novidade, se atualiza e abre de novo, com os peixes intactos. Por padrão, ele também confere sozinho uma vez por dia. A versão anterior fica guardada, e o menu oferece voltar para ela.

## Internet e privacidade

O programa só acessa a internet em dois casos:

- **Clima:** se você escolher uma cidade, ele envia o nome e as coordenadas ao [Open-Meteo](https://open-meteo.com/).
- **Atualização:** quando você pede, ou uma vez por dia se a opção estiver ligada. Ele só baixa o programa deste repositório.

As reações ao PC usam apenas níveis: há quanto tempo houve atividade, se um botão do mouse foi apertado, o uso de CPU e memória, o estado da internet segundo o Windows e o volume de saída. O programa não lê teclas, não grava áudio e não guarda essas leituras.

## Linha de comando

| Para | Faça |
| --- | --- |
| Abrir no terminal | `py aquario.pyw --terminal` |
| Jogar comida no aquário aberto | `py aquario.pyw alimentar` |
| Ver como os peixes estão | `py aquario.pyw status` |
| Atualizar pelo terminal | `py aquario.pyw atualizar` |

## Onde fica o save

Em `.aquario-ascii`, dentro da sua pasta de usuário. O programa grava a cada 30 segundos e ao sair, e mantém uma cópia de segurança. Se algo falhar, o erro vai para `erro.log` na mesma pasta.

## Para desenvolvedores

- `py -m unittest` roda os testes da simulação, sem abrir janela.
- `py janela_windows.py` abre o aquário de verdade no Windows por alguns segundos e testa bandeja, atalhos, captura de tela e GIF.
- A cada envio, o GitHub roda os testes no Linux e no Windows. Ao publicar uma release no GitHub, ele monta o `.exe` e anexa o `.exe` e o `.pyw` a ela.

## Inspiração

[ASCII Aquarium](https://github.com/POWER-PILL/ASCII-Aquarium), para telas ESP32, e o clássico [Asciiquarium](https://robobunny.com/projects/asciiquarium). O código daqui foi escrito do zero.

## Licença

[MIT](LICENSE)
