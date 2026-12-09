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

- Até 6 peixes, que comem, crescem em 6 fases, dormem à noite e seguem o mouse
- A fome continua com o programa fechado, mas os peixes nunca morrem
- Fica por cima das janelas ou só na área de trabalho
- Tamanho livre, zoom do desenho e trava de posição
- Relógio colorido em qualquer ponto do aquário
- Esconde-se quando há um jogo ou vídeo em tela cheia
- Pode iniciar junto com o Windows

## Onde fica o save

Em `.aquario-ascii`, dentro da sua pasta de usuário. O programa grava a cada 30 segundos e ao sair, e mantém uma cópia de segurança. Se algo falhar, o erro vai para `erro.log` na mesma pasta.

## Inspiração

[ASCII Aquarium](https://github.com/POWER-PILL/ASCII-Aquarium), para telas ESP32, e o clássico [Asciiquarium](https://robobunny.com/projects/asciiquarium). O código daqui foi escrito do zero.
