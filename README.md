# Aquário ASCII

**Português** · [English](README.en.md)

Um aquário animado, feito só de caracteres, que mora no canto da área de trabalho do Windows. Os peixes comem, crescem, brincam, botam ovos e reagem a você e ao seu PC.

![Prévia do aquário](previa.gif)

*Prévia gerada por simulação. No Windows, o fundo escuro fica transparente.*

## Baixar

Na página da [última versão](../../releases/latest) há três opções. Todas são o mesmo aquário:

| Arquivo | Para quem | Precisa de |
| --- | --- | --- |
| [`AquarioASCII.exe`](../../releases/latest/download/AquarioASCII.exe) | o mais fácil: dois cliques e pronto | nada (o Python já vem dentro) |
| [`AquarioASCII-portatil.zip`](../../releases/latest/download/AquarioASCII-portatil.zip) | quem tem antivírus que reclama do `.exe` | nada: descompacte e abra **Abrir o Aquario.cmd** |
| [`aquario.pyw`](../../releases/latest/download/aquario.pyw) | o mais leve, para quem já tem Python | Python 3.8 ou mais novo, com **tcl/tk and IDLE** marcado na instalação |

Os links acima sempre baixam a versão mais nova: as versões grandes saem na hora e as correções todo domingo. Para o aquário se atualizar sozinho toda vez que abrir, ligue **Ajustes → Atualização → Instalar sozinho, sempre que abrir**.

### Sobre antivírus

Alguns antivírus, como o Kaspersky, podem apagar o `.exe` logo depois do download, chamando-o de `HEUR:Trojan.Python.Agent.gen`. É um **falso positivo**, uma suspeita por semelhança, não um vírus conhecido. O que pesa é a soma de coisas que o aquário faz por motivos inocentes: ele se atualiza trocando o próprio `.exe`, pode abrir com o Windows, captura a tela (para a foto e o GIF), percebe cliques do mouse fora da janela (para os peixes reagirem) e é um programa Python empacotado, sem assinatura digital paga. A explicação completa está em [Antivírus](docs/FUNCOES.md#antivírus).

O código é todo aberto aqui, e o `.exe` é montado pelo próprio GitHub a partir dele. Se o seu antivírus reclamar, use a **versão portátil** ou o **`aquario.pyw`**: eles não são executáveis empacotados. A portátil traz o Python oficial do python.org, assinado pela Python Software Foundation.

O Windows também pode avisar que o `.exe` é de um editor desconhecido, pelo mesmo motivo da falta de assinatura paga.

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

O guia completo, com cada função explicada, está em **[docs/FUNCOES.md](docs/FUNCOES.md)**. O que vem pela frente está no **[roadmap](docs/ROADMAP.md)**.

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

- Truques (círculo com o mouse e clique duplo) e cartão do peixe com os momentos marcantes
- Aniversário dos peixes e do aquário, ovinhos de Páscoa, álbum de fotos e GIFs e tema claro
- Túnel, ostra com pérola, fonte termal, sino, ruínas de Atlântida, comedouro, caracol, camarãozinho e plantas que você planta
- Pedra de bolhas com roda d'água, farol submarino, plâncton que brilha e pista de corrida com aposta
- Até 12 peixes de 16 espécies: peixinho, palhaço, cascudo, baiacu, cavalo-marinho, água-viva, peixe-espada, betta, axolote, peixe-anjo, moreia, náutilo, peixe-voador, celacanto, tiktaalik e plesiossauro. Na compra, Surpresa ou Escolher... (24 cores em 4 tons, cores especiais, degradê, corpo e nome)
- Crescem em 6 fases, dormem à noite, seguem o mouse e mastigam ao comer
- Cada um tem um jeito: curioso, tímido, guloso, brincalhão ou preguiçoso
- Dois adultos felizes botam um ovo. O filhote mistura as cores dos pais e herda a espécie e o jeito de um deles. Às vezes nasce um lendário
- Brincam de pega-pega, empurram a bolinha e atravessam o anel
- Dormem de verdade (passar o mouse não acorda), fazem amizades, defendem território, sentem ciúme, confiam mais ou menos em você e aprendem o horário em que você costuma alimentar
- Se expressam com carinhas em ASCII, como `\o/`, `^-^` e `>:(`

**Visitantes**

- 19 visitantes, como cardume migrando, tubarão, baleia, tartaruga, mergulhador e garrafa com mensagem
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
| Visita diária (sobe com dias seguidos) | 5 a 15 | Isca para visitantes | 10 |
| Missões do dia (3 por dia, + bônus) | 5 a 10, + 10 | Formar casal | 20 |
| Gorjeta: cada peixe feliz, por hora aberto | 1 (até 20/dia) | Peixe novo | 30 a 70 |
| Moeda afundando (clique nela) | 3 | Enfeites e brinquedos | 15 a 50 |
| Peixe muda de fase / filhote nasce | 5 / 10 | Temas | 40 |
| Cada minuto de foco | 1 | | |
| Limpar ou podar, a partir de 40% | 3 | | |
| Conquista comum / secreta | 10 / 25 | | |
| Garrafa com mensagem | 15 | | |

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
- `py bench_windows.py` mede no Windows quanto custa cada camada do desenho num aquário largo.
- A cada envio, o GitHub roda os testes no Linux e no Windows, abre o aquário de verdade e mede o desempenho.
- Releases: quando a `VERSAO` vira uma versão cheia (x.y.0), o GitHub monta na hora o `.exe` e a versão portátil e publica com o `.pyw`. Correções (x.y.1…) são publicadas todo domingo. O botão **Run workflow** em Actions → Lançamento publica a versão atual na hora.

## Inspiração

[ASCII Aquarium](https://github.com/POWER-PILL/ASCII-Aquarium), para telas ESP32, e o clássico [Asciiquarium](https://robobunny.com/projects/asciiquarium). O código daqui foi escrito do zero.

## Licença

© 2026 Gustavo B. Bueno. [PolyForm Noncommercial 1.0.0](LICENSE):

- **Livre** para uso pessoal, educacional e sem fins lucrativos, incluindo copiar e modificar.
- **Uso comercial** (vender, embutir num produto ou serviço pago) só com autorização do autor: abra uma issue aqui no repositório.
- Ao copiar ou modificar, mantenha o aviso de copyright e a linha `Required Notice` do topo do `aquario.pyw` e do `LICENSE`.

Versões publicadas até a 1.16.0 continuam sob a licença MIT com que foram distribuídas.

### Versão oficial e cópias

- A versão oficial é a deste repositório. Cada release traz o SHA-256 dos arquivos nas notas, para conferir se o que você baixou é o original.
- O programa mostra autor e licença em Ajustes → Atualização → Sobre o Aquário ASCII.
- Achou uma cópia sem crédito ou vendida sem autorização? Avise numa issue. Cópias no GitHub podem ser denunciadas pela [política de DMCA do GitHub](https://docs.github.com/pt/site-policy/content-removal-policies/dmca-takedown-policy).
