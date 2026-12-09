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

Passe o mouse no aquário para ver o painel e os botões. Arraste pela areia para mover e pelas bordas para esticar.

## O que ele faz

**Vida no aquário**

- Até 8 peixes, que comem, crescem em 6 fases, dormem à noite e seguem o mouse
- Nadam em cardume de tempos em tempos
- Visitantes: polvo, tubarão, baleia, golfinho, patos e navio. O tubarão só assusta
- Dois adultos felizes podem botar um ovo. O filhote herda a cor e o corpo dos pais e, com sorte, nasce lendário

**Cuidados e progresso**

- A fome, a sujeira e as algas avançam mesmo com o programa fechado, mas os peixes nunca morrem
- Comida automática nos horários que você escolher
- Sessões de foco de 15, 25 ou 50 minutos, que rendem moedas
- 16 conquistas, 3 delas secretas

**Aparência**

- Temas Recife, Abismo, Fósforo verde e Natal
- Coral, âncora, baú e castelo, posicionados com o mouse
- Relógio em qualquer ponto do aquário, com o clima da sua cidade
- Tamanho livre, zoom do desenho e trava de posição

**Janela**

- Fica por cima das janelas ou só na área de trabalho
- Esconde-se quando há um jogo ou vídeo em tela cheia
- Pode iniciar junto com o Windows

## Moedas

| Ganha | | Gasta | |
| --- | --- | --- | --- |
| Para começar | 50 | Isca para visitantes | 10 |
| Cada minuto de foco | 1 | Formar casal | 20 |
| Limpar ou podar, a partir de 40% | 3 | Novo peixe | 30 |
| Conquista comum | 10 | Enfeites | 20 a 50 |
| Conquista secreta | 25 | Temas | 40 |

## Internet e privacidade

O programa só acessa a internet se você escolher uma cidade para o clima. Nesse caso, ele envia o nome e as coordenadas da cidade ao [Open-Meteo](https://open-meteo.com/), que fornece os dados. Sem cidade, nada sai do computador.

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
