# Roadmap

Ideias combinadas para as próximas versões, na ordem em que serão feitas. Cada etapa vira uma versão cheia (x.y.0) quando terminar.

## Ordem

1. **Painel e capacidade:** o painel é usado o tempo todo, e mais peixes dependem dele.
2. **Moedas:** pedido de quem já usa, e paga o que vem depois. A aposta espera a pista de corrida.
3. **Etapa A:** rápida, e já traz o tesouro que vale moedas.
4. **Novas espécies, com as estruturas parceiras:** moreia + navio naufragado (ou túnel), betta + espelho. Junto entra o "criar o peixe na compra".
5. **Resto das estruturas e etapa B:** plâncton + farol, pedra de bolhas + roda d'água, pista + aposta.
6. **Datas, memórias e personalização.**
7. **Etapa C:** cartão do peixe e truques, aproveitando tudo o que veio antes.

## Painel e capacidade

- [x] **Painel do aquário.** Ao passar o mouse, o painel mostra só o resumo do aquário (água, comida média, moedas, próximo horário de comida, quantos dormem ou estão com fome). A lista de peixes abre só quando você pede, e cada peixe tem uma vista própria, fixa, com ◄ ► para trocar. Passar o mouse não troca mais o peixe. Corrigir o texto cortado no canto direito. Textos do painel por extenso e com iniciais maiúsculas (Próxima Comida, Melhor Amigo, Confiança, Crescimento, Território, Idade). Tamanho do painel ajustável à parte do zoom do aquário, em Ajustes → Painel: Pequeno, Médio, Grande e Muito Grande (Médio é o atual), e também com Ctrl + roda do mouse sobre o painel. Se o tamanho escolhido não couber na altura do aquário, ele reduz sozinho até caber.
- [x] **Mais peixes.** Limite de 8 para 12 peixes (1.11.0); dá para subir mais depois (o painel acima já pensado para muitos).

## Moedas

Mais formas de ganhar, para não depender só do foco. Meta: quem cuida do aquário todo dia ganha de 30 a 50 moedas por dia sem usar o foco; o foco continua sendo o jeito mais rápido.

- [x] **Gorjeta dos peixes felizes.** A cada hora com o aquário aberto, cada peixe com humor acima de 70 rende 1 moeda. Teto de ~20 por dia.
- [x] **Visita diária.** Abrir o aquário uma vez por dia rende 5, com bônus crescente por dias seguidos, até 15 no 7º dia.
- [x] **Peixe crescendo.** Cada mudança de fase rende 5; um filhote nascendo rende 10.
- [x] **Moeda afundando.** De vez em quando uma moeda cai devagar pela água; clicar nela antes de chegar ao fundo rende 3.
- [x] **Visitantes generosos.** Alguns visitantes, como o mergulhador e o barco fantasma, deixam cair uma moeda ao passar.
- [x] **Missões do dia.** Três tarefas simples sorteadas por dia (por exemplo: carinho em todos os peixes, dar um camarão, alimentar no horário de sempre). Cada uma rende de 5 a 10, e completar as três dá um bônus. Ajudam a descobrir funções.
- [x] **Aposta na corrida.** Na pista de corrida, escolher um peixe antes da largada; se ele ganhar, a aposta dobra.

## Etapa A: rápidas (★)

- [x] **2.2 Comida preferida.** Cada peixe prefere flocos ou camarão. Comer a preferida rende mais humor. Aparece no menu Peixes.
- [x] **2.3 Velhice.** Depois de uns 60 dias de vida, o peixe fica um pouco mais lento e calmo, e as cores, um pouco mais suaves. Nunca morre.
- [x] **3.2 Cardume migrando.** De vez em quando, um cardume de peixinhos minúsculos (`>` `>` `>`) atravessa o aquário, e os seus peixes param para olhar.
- [x] **3.3 Tesouro ao limpar.** Ao limpar o aquário, há uma chance pequena de aparecer uma moeda antiga ou uma concha rara, que vai para a Coleção e também rende moedas.

## Novas espécies

Desenhos virados para a direita; o comprimento cresce com a idade.

- [x] **Tiktaalik** ($80). O "peixe com patas" pré-histórico: `>~=:=:=:=_°_>`, com perninhas `/  /` embaixo que alternam com `|  |` ao andar. Anda no fundo e de vez em quando sobe e põe a cabeça para fora da água para respirar.
- [x] **Náutilo** ($65). Concha em espiral `( @  )°~~~`, com tentáculos que ondulam. Nada de ré e em impulsos, com a concha na frente. De dia fica no fundo e à noite sobe para perto da superfície.
- [x] **Betta.** `}}}=(°>`, com a cauda longa ondulando. Sempre adota um território e nunca divide; abre as nadadeiras antes do `>:(` quando alguém chega perto.
- [x] **Moreia.** `~^~^~^~°>`. Mora dentro do castelo ou da âncora, quase sempre só com a cabeça para fora, e dá um bote rápido na comida que passa perto.
- [x] **Axolote.** `>~=(°w°)`. Anda devagar no fundo, sempre sorrindo. Já nasce manso (confiança alta) e chega perto do mouse desde o primeiro dia.
- [x] **Celacanto.** `>={:::}°>`, com as nadadeiras lobadas aparecendo embaixo. Às vezes fica parado de cabeça para baixo, como o real. Com o tiktaalik e o náutilo, forma o trio pré-histórico da conquista **"Museu vivo"**.
- [x] **Peixe-voador.** `>-=°>`, com asas `\ /` que abrem no salto. De vez em quando salta para fora da água, plana alguns caracteres e cai com um respingo. Antes do salto, o nível da água baixa um pouco, como nos eventos, para o salto caber na janela, e depois volta.
- [x] **Peixe-anjo.** Alto e triangular (`<(  °>`, com `/|` em cima e `\|` embaixo). Desliza devagar e gosta de ficar perto das algas.

## Estruturas

Enfeites novos, cada um com um jeito próprio de os peixes usarem.

- [x] **Pedra porosa de bolhas.** Solta uma coluna de bolhas; os brincalhões entram na corrente, são levados para cima e repetem.
- [x] **Túnel de pedra.** Os peixes entram por um lado e saem pelo outro; os tímidos se escondem dentro quando o mouse é sacudido; às vezes dois brincam de esconde-esconde (o esconde-esconde fica para depois).
- [x] **Navio naufragado.** Grande e meio torto, com janelinhas por onde os peixes espiam. Casa ideal da moreia.
- [x] **Ostra com pérola.** Abre e fecha devagar; às vezes aparece uma pérola, que vai para a Coleção e rende moedas. Os curiosos rondam quando ela está aberta.
- [x] **Espelho.** Os peixes param para ver o reflexo, desenhado invertido; o betta briga com ele.
- [x] **Fonte termal.** Solta bolhas quentes; nas noites frias da cidade escolhida, os peixes se juntam em volta.
- [x] **Farol submarino.** À noite acende e projeta um cone de luz que atrai os peixes acordados (e o plâncton, quando existir).
- [x] **Sino submerso.** Balança e solta um anel de bolhas no fim de cada sessão de foco; às vezes um peixe esbarra nele.
- [x] **Comedouro.** De onde cai a comida automática; os peixes aprendem a esperar ali nos horários.
- [x] **Roda d'água.** Fica sobre a pedra de bolhas e gira com a corrente; os brincalhões empurram para girar mais rápido.
- [x] **Ruínas de Atlântida.** Cabeça de pedra com colunas; os peixes descansam em cima e à noite os olhos brilham fraquinho. Rara e cara.
- [x] **Pista de corrida.** Duas boias nas pontas; os mais rápidos apostam corrida e o vencedor ganha uma coroinha ♛ por alguns segundos.

## Etapa B: médias (★★)

- [x] **3.1 Plâncton que brilha.** Em algumas noites, pontinhos azuis brilhantes aparecem e os peixes caçam. Dura alguns minutos e vale uma conquista.
- [x] **5.1 Pequenos moradores.** Caracóis e camarõezinhos, comprados na Loja, limpam o vidro e o fundo sozinhos, bem devagar. Os peixes às vezes vão espiar.
- [x] **5.2 Plantas que você planta.** A semente é comprada na Loja e plantada com o mouse. A planta cresce ao longo dos dias, e os peixes usam como esconderijo e lugar para dormir.

## Datas, memórias e personalização

- [x] **Aniversário dos peixes.** No dia em que o peixe completa mais um ano (ou mês, nos primeiros meses), aparece um bolinho em ASCII e confete em volta dele.
- [x] **Aniversário do aquário.** Uma pequena festa no dia em que ele foi instalado, com um resumo do ano: peixes nascidos, visitantes vistos e o melhor amigo de cada um.
- [x] **Páscoa.** Ovinhos coloridos escondidos no fundo, para achar com o mouse.
- [x] **Álbum na Coleção.** As fotos e GIFs tirados ficam numa galeria dentro do aquário, com a data.
- [x] **Tema claro.** Água e letras pensadas para papel de parede claro.
- [x] **Criar o peixe na compra.** Ao comprar, escolher entre **Surpresa** (sorteado, como hoje) e **Escolher...**, que abre uma janelinha própria no estilo do menu: prévia do peixe ao vivo, paleta de cores e, no peixinho, o formato do corpo. O jeito continua sorteado.

## Etapa C: maiores

- [x] **4.2 Cartão do peixe (★★).** Imagem com o desenho do peixe, idade, melhor amigo, confiança, comida preferida e momentos marcantes, para salvar ou mandar a alguém. Fica para o fim porque aproveita a comida preferida, a idade e o resto que entrar antes.
- [x] **2.1 Truques (★★★).** Só os peixes mansos aprendem. Desenhar um círculo com o mouse perto de um deles faz ele dar uma volta, e um clique duplo faz ele saltar. Depois de 5 repetições, o truque fica aprendido e ele passa a fazer sozinho de vez em quando. É a mais trabalhosa, deixada por último.

## Depois do roadmap

- [ ] **Tags assinadas com GPG.** Criar uma chave GPG, cadastrar no GitHub e assinar as tags das releases, para cada versão sair com o selo "Verified" e reforçar a prova de autoria (junto do SHA-256 que já vai nas notas).

## Fora por agora

Ideias discutidas e deixadas de lado, para não serem esquecidas:

- **1.1 Dançar com a música.** Já existe uma versão simples em Ajustes → Reações ("Dançar com o som do PC").
- **1.2 Respeitar a digitação.** Peixes mais calmos enquanto você digita.
- **1.3 Água quente com CPU alta.** Bolhas e peixes lentos com a CPU alta por muito tempo.
- **4.1 Resumo do dia.** Diário com o que aconteceu no aquário.
- **Modo reunião.** Sumir ou parar a animação ao apresentar ou compartilhar a tela.
- **Vários monitores.** Um aquário por tela, com peixes passando de um para o outro.
- **Sincronizar entre PCs.** Save numa pasta do OneDrive ou Google Drive.
- **Visitar o aquário de um amigo.** Código que traz os peixes do amigo como visitas.
- **Easter egg.** Sequência secreta que faz os peixes nadarem em formação de coração.

## Já feito

- **Etapa C (1.18.0):** cartão do peixe com momentos marcantes e truques (volta e salto).
- **Datas, memórias e personalização (1.17.0):** aniversário dos peixes e do aquário, ovinhos de Páscoa, álbum e tema claro.
- **Licença e autoria (1.16.1):** PolyForm Noncommercial 1.0.0, aviso de autoria no código, janela Sobre e SHA-256 nas notas das releases.
- **Estruturas e etapa B, parte 2 (1.16.0):** túnel, ostra com pérola, fonte termal, sino, comedouro, ruínas de Atlântida, pequenos moradores e plantas.
- **Estruturas e etapa B, parte 1 (1.15.0):** pedra de bolhas e roda d'água, farol submarino e plâncton que brilha, pista de corrida com aposta.
- **Novas espécies e estruturas parceiras (1.14.0):** tiktaalik, náutilo, betta, moreia, axolote, celacanto, peixe-voador e peixe-anjo; navio naufragado e espelho; Surpresa ou Escolher... na compra.
- **Bloco 1, sono (1.7.0):** passar o mouse não acorda, acordar aos poucos ou de susto, cantinho para dormir e carinhas em ASCII.
- **Bloco 2, relações (1.8.0):** amizades, território, ciúme, pais e filhotes.
- **Bloco 3, mouse (1.9.0):** confiança, e reações ao mouse parado, devagar e sacudido.
- **Etapa A (1.13.0):** comida preferida, velhice, cardume migrando e tesouro ao limpar.
- **Moedas (1.12.0):** visita diária, missões do dia, gorjeta, moedas afundando, visitantes generosos e moedas ao crescer e nascer. A aposta espera a pista de corrida.
- **Painel e capacidade (1.11.0):** painel com resumo do aquário, lista de peixes e vista fixa de cada peixe; tamanho ajustável; até 12 peixes.
- **Bloco 4, rotina (1.10.0):** horário de comida aprendido, exploração de manhã, cochilo à tarde e agitação à noite.
