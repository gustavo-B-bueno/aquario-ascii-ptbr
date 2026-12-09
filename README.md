# Aquário ASCII

Um aquário animado, feito só de caracteres, que fica no canto da área de trabalho do Windows. Sem janela, sem ícone na barra e sem nada para instalar além do Python.

![Prévia do aquário](previa.gif)

*Prévia gerada por simulação. No Windows, o fundo escuro fica transparente.*

## Como usar

Precisa do Python 3.8 ou mais novo, com a opção **tcl/tk and IDLE** marcada na instalação.

| Para | Faça |
| --- | --- |
| Abrir na área de trabalho | Dois cliques em `aquario.pyw` |
| Abrir no terminal | `py aquario.pyw --terminal` |
| Jogar comida no aquário aberto | `py aquario.pyw alimentar` |
| Ver como os peixes estão | `py aquario.pyw status` |
| Atualizar pelo terminal | `py aquario.pyw atualizar` |

Passe o mouse no aquário para ver o painel e os botões. Arraste pela areia para mover e pelas bordas para esticar.

## Menu

Clique com o botão direito no aquário, ou em `[menu]`:

- **No topo:** alimentar, carinho e camarão. Limpar, podar e abrir a garrafa só aparecem quando há o que fazer.
- **Peixes:** escolher, renomear, mudar o tamanho, soltar e o cardume.
- **Loja:** tudo o que custa moedas, com o saldo no título.
- **Aquário:** tema, enfeites e brinquedos, água, chão, algas, efeitos, relógio e clima.
- **Foco** e **Conquistas**.
- **Ajustes:** janela, zoom, fluidez, comida automática, reações ao PC e atualização.

## O que ele faz

**Vida no aquário**

- Até 8 peixes, que comem, crescem em 6 fases, dormem à noite e seguem o mouse
- O corpo acompanha a curva da cabeça, e a boca mastiga ao comer
- Cada peixe tem um jeito: curioso, tímido, guloso, brincalhão ou preguiçoso
- Nadam em cardume de tempos em tempos
- 7 espécies com jeito próprio: peixinho, palhaço, cascudo, baiacu, cavalo-marinho, água-viva e peixe-espada
- 18 visitantes. Alguns são raros, outros só aparecem à noite, em outubro ou em dezembro. O tubarão só assusta
- Dois adultos felizes podem botar um ovo. O filhote mistura as cores dos pais, puxa a espécie de um deles e, com sorte, nasce lendário

**Cuidados e progresso**

- A fome, a sujeira e as algas avançam mesmo com o programa fechado, mas os peixes nunca morrem
- Comida automática nos horários que você escolher
- Sessões de foco de 15, 25 ou 50 minutos, que rendem moedas
- Camarão como petisco, que faz crescer mais rápido
- 23 conquistas, 4 delas secretas

**Interações**

- Arraste um peixe com o mouse; clique nele para fazer carinho
- Ao ouvir um clique por perto, todos se viram para olhar. O curioso chega perto, o tímido foge
- De vez em quando, dois peixes brincam de pega-pega
- Brinquedos: uma bolinha que eles empurram na superfície e um anel que eles atravessam

**Aparência**

- Temas Recife, Abismo, Fósforo verde e Natal
- Coral, âncora, baú e castelo, posicionados com o mouse
- Relógio em qualquer ponto do aquário, com o clima da sua cidade
- Tamanho livre, zoom do desenho e trava de posição

**Ambiente**

- Água salgada ou doce, chão de areia, cascalho ou pedras
- Algas em fitas, arbustos e folhas, com quatro densidades. No mar, os arbustos viram corais
- Superfície em duas camadas com reflexos, raios de luz, partículas, bolhas e brilho nos peixes, cada um com liga e desliga
- Movimento suave a 60 fps, ou econômico a 30. Se o PC estiver ocupado, ele passa para 30 sozinho

**Reações ao PC** (só no Windows, cada uma com liga e desliga)

- Cliques perto do aquário fazem ondas e espantam os peixes
- Eles ficam mais ativos enquanto você usa o PC e cochilam se você sair
- CPU alta gera mais bolhas e deixa a superfície vermelha
- Um peixe avisa quando a internet cai
- Peixes e algas dançam com o som que está tocando (vem desligado)

**Janela**

- Fica por cima das janelas ou só na área de trabalho
- Esconde-se quando há um jogo ou vídeo em tela cheia
- Pode iniciar junto com o Windows

## Atualização

Em `[menu]` > **Ajustes** > **Atualização** > **Procurar agora**, o programa confere se há uma versão mais nova aqui no GitHub. Se houver, ele mostra a novidade, troca o próprio arquivo e abre de novo, com os peixes intactos.

- Por padrão, ele também procura sozinho uma vez por dia e avisa no aquário. Dá para desligar no mesmo menu.
- Antes de trocar, ele confere se o arquivo baixado é mesmo o do aquário e se não tem erros.
- A versão anterior fica guardada como `aquario.pyw.anterior`, e o menu oferece **Voltar para a versão anterior**.

## Moedas

| Ganha | | Gasta | |
| --- | --- | --- | --- |
| Para começar | 50 | Camarão | 5 |
| | | Isca para visitantes | 10 |
| Cada minuto de foco | 1 | Formar casal | 20 |
| Limpar ou podar, a partir de 40% | 3 | Novo peixe | 30 a 70 |
| Conquista comum | 10 | Enfeites | 20 a 50 |
| Conquista secreta | 25 | Temas | 40 |
| Garrafa com mensagem | 15 | Brinquedos | 15 e 25 |

## Internet e privacidade

O programa acessa a internet em dois casos:

- **Clima:** só se você escolher uma cidade. Ele envia o nome e as coordenadas dela ao [Open-Meteo](https://open-meteo.com/).
- **Atualização:** quando você pede, ou uma vez por dia se a opção estiver ligada. Ele só baixa o `aquario.pyw` deste repositório no GitHub e não envia nada seu.

As reações ao PC usam apenas níveis: há quanto tempo houve atividade, se um botão do mouse foi apertado, o uso de CPU e memória, o estado da internet segundo o Windows e o volume de saída. O programa não lê teclas, não grava áudio e não guarda nenhuma dessas leituras.

## Onde fica o save

Em `.aquario-ascii`, dentro da sua pasta de usuário. O programa grava a cada 30 segundos e ao sair, e mantém uma cópia de segurança. Se algo falhar, o erro vai para `erro.log` na mesma pasta.

## Inspiração

[ASCII Aquarium](https://github.com/POWER-PILL/ASCII-Aquarium), para telas ESP32, e o clássico [Asciiquarium](https://robobunny.com/projects/asciiquarium). O código daqui foi escrito do zero.

## Testes

```
py -m unittest
```

Eles cobrem a simulação e o save, sem abrir a janela.

## Licença

[MIT](LICENSE)
