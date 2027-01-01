#!/usr/bin/env python3
"""
Aquario ASCII - um bichinho de area de trabalho feito de caracteres.
So usa a biblioteca padrao do Python (3.8 ou mais novo).

  Duplo clique em aquario.pyw          fica no canto da tela, sem janela
  python aquario.pyw --terminal        roda dentro do terminal
  python aquario.pyw alimentar         joga comida no aquario que ja esta aberto
  python aquario.pyw status            mostra como os peixes estao
  python aquario.pyw atualizar         baixa a versao mais nova do GitHub

O save fica em  <sua pasta de usuario>/.aquario-ascii/save.json

Copyright (c) 2026 Gustavo B. Bueno - https://github.com/gustavo-B-bueno/aquario-ascii-ptbr
Licenca: PolyForm Noncommercial 1.0.0 (arquivo LICENSE). Uso pessoal, educacional e sem
fins lucrativos e livre; uso comercial so com autorizacao do autor. Ao copiar ou modificar,
mantenha este aviso e a linha abaixo.
Required Notice: Copyright (c) 2026 Gustavo B. Bueno (https://github.com/gustavo-B-bueno/aquario-ascii-ptbr)
"""
import base64
import bisect
import colorsys
import json
import math
import os
import random
import re
import struct
import sys
import time
import zlib
from functools import lru_cache
from pathlib import Path

VERSAO = "1.20.1"                  # suba a cada envio ao GitHub: e o que o atualizador compara
REPOSITORIO = "gustavo-B-bueno/aquario-ascii-ptbr"
AUTOR, LICENCA = "Gustavo B. Bueno", "PolyForm Noncommercial 1.0.0"

# ----------------------------------------------------------------- idioma
IDIOMA = "pt"
EN = {}                                   # preenchido mais abaixo, junto dos textos


def tr(texto):
    """Traduz um texto do programa para o idioma escolhido."""
    return EN.get(texto, texto) if IDIOMA == "en" else texto


def idioma_do_sistema():
    """Portugues se o Windows (ou o sistema) estiver em portugues; senao, ingles."""
    try:
        if sys.platform == "win32":
            import ctypes
            return "pt" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x16 else "en"
        import locale
        nome = os.environ.get("LC_ALL") or os.environ.get("LANG") or (locale.getlocale()[0] or "")
        return "pt" if nome.lower().startswith("pt") else "en"
    except Exception:
        return "pt"


# ------------------------------------------------------------------ ajustes
FPS = 30
LARGURA, ALTURA = 46, 18          # tamanho inicial do aquario, em caracteres
CHAO = ALTURA - 2                 # linha onde comeca a areia
# (LARGURA e CHAO mudam quando o aquario e redimensionado com o mouse)
LARGURA_INICIAL, CHAO_INICIAL = LARGURA, CHAO
MAX_COLUNAS = 400
HORAS_ATE_FOME = 8                # tempo para a saciedade ir de 100 a 0
XP_POR_FLOCO = 5
SACIEDADE_POR_FLOCO = 12
FASES = [(0, "alevino"), (40, "filhote"), (120, "jovem"),
         (280, "adulto"), (560, "grande"), (1000, "gigante")]
MAX_PEIXES = 20
HORA_DORMIR, HORA_ACORDAR = 23, 6

PASTA = Path(os.environ.get("AQUARIO_PASTA") or Path.home() / ".aquario-ascii")
NOMES = ["Bolha", "Pixel", "Byte", "Coral", "Escama", "Ping", "Netuno", "Sushi",
         "Marola", "Pipoca", "Anzol", "Cookie", "Maré", "Faísca", "Bento", "Lua"]
CORPOS = ["(", "{", "=", "["]
ESPELHO = str.maketrans("<>(){}[]/\\", "><)(}{][\\/")
WINDOWS = sys.platform == "win32"


def limitar(v, a, b):
    return a if v < a else b if v > b else v


@lru_cache(maxsize=8192)
def _hex(h, s, l):
    r, g, b = colorsys.hls_to_rgb((h % 120) / 120, l / 40, s / 20)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


TEMA = "recife"


def usar_tema(nome):
    global TEMA
    TEMA = nome


def cor(h, s=1.0, l=0.6):
    """h, s, l de 0 a 1. O tema troca as cores aqui, entao vale para tudo.

    Arredonda para reaproveitar cores ja calculadas.
    """
    if TEMA == "abismo":                      # so azuis, roxos e verde-agua
        h, l = .46 + h % 1 * .44, l * .94
    elif TEMA == "fosforo":                   # monitor antigo de uma cor so
        h, s = .36, .9
    elif TEMA == "claro":                     # papel de parede claro: o que brilhava vira traco escuro
        l = limitar(.95 - l * .85, .15, .9)
        s *= .9
    elif TEMA == "natal":                     # vermelho, dourado, verde e gelo
        h %= 1
        if .47 < h < .62:
            h, s, l = .56, s * .5, min(.95, l + .1)
        else:
            h = .36 if .2 < h <= .47 else .13 if .06 < h <= .2 else 0.0
    return _hex(round(h * 120), round(limitar(s, 0, 1) * 20),
                round(limitar(l, 0, 1) * 40))


def barra(v, n=10):
    cheio = round(limitar(v, 0, 100) / 100 * n)
    return "#" * cheio + "-" * (n - cheio)


# --------------------------------------------------------------------- save
CONFIG_PADRAO = {"pos": None, "escala": 1.0, "fundo": "transparente",
                 "topo": True, "relogio": True, "tam": None,
                 "pos_relogio": [.5, 0.0], "travado": False,
                 "tema": "recife", "cardume": True, "comida_auto": [], "cidade": None,
                 "reacoes": None, "fps": 30, "fps_revisto": False, "painel_tam": 1.0, "borda_auto": True, "letras_nitidas": True, "agua": "salgada", "chao": "areia",
                 "algas": "medias", "tipos_alga": ["fita", "arbusto", "folha"], "efeitos": None,
                 "atualizar_auto": True, "instalar_sozinho": False, "ult_verificacao": 0, "lembretes": None, "atalhos": True,
                 "idioma": None}
# texto, a cada quantos minutos (ou "HH:MM" para todo dia), ligado
LEMBRETES_PRONTOS = [["Beber água", 60, False], ["Alongar e levantar", 120, False],
                     ["Postura!", 45, False], ["Olhar para longe por 20 s", 30, False]]
EFEITOS = {"raios": "Raios de luz", "particulas": "Partículas na água",
           "bolhas": "Bolhas", "brilho": "Brilho nos peixes",
           "dia": "Luz do dia e da noite", "chuva": "Chuva quando chove na cidade",
           "epoca": "Enfeites de datas especiais"}
AGUAS = {"salgada": "Água salgada", "doce": "Água doce"}
CHAOS = {"areia": "Areia", "cascalho": "Cascalho", "pedras": "Pedras"}
DENSIDADES = {"nenhuma": ("Sem algas", 0.0), "poucas": ("Poucas", .35),
              "medias": ("Médias", .65), "muitas": ("Muitas", 1.01)}
TIPOS_ALGA = {"fita": "Fitas", "arbusto": "Arbustos", "folha": "Folhas"}
# jeito de cada peixe: muda como ele reage a voce
JEITOS = {"curioso": "curioso", "timido": "tímido", "guloso": "guloso",
          "brincalhao": "brincalhão", "preguicoso": "preguiçoso"}
BRINQUEDOS = {"bola": ("Bolinha", 15), "anel": ("Anel de mergulho", 25),
              "roda": ("Roda d'água", 30), "pista": ("Pista de corrida", 40),
              "comedouro": ("Comedouro", 25), "caracol": ("Caracol", 20), "camaraozinho": ("Camarãozinho", 25)}
MORADORES = ("caracol", "camaraozinho")
# truque -> (nome, duracao em s, o que fazer com o mouse)
TRUQUES = {"volta": ("dar uma volta", 1.6, "desenhe um círculo com o mouse perto dele"),
           "salto": ("saltar", 1.3, "clique duas vezes nele")}
VEZES_TRUQUE = 5                          # repeticoes ate o truque ficar aprendido  # limpam o aquario devagar, sozinhos
PRECO_SEMENTE, MAX_PLANTAS = 15, 6
APOSTA = 10                              # quanto custa apostar num peixe da corrida (ganha o dobro)
PRECO_CAMARAO = 5
# nome no menu e se ja vem ligada
REACOES = {"cliques": ("Cliques fazem ondas", True),
           "atividade": ("Acompanhar seu ritmo de uso", True),
           "desempenho": ("CPU e memória", True),
           "internet": ("Avisar se a internet cair", True),
           "som": ("Dançar com o som do PC", False)}


def _numero(v, padrao, a, b):
    if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
        return limitar(v, a, b)
    return padrao


def carregar():
    """Le o save; se estiver corrompido, tenta a copia de seguranca."""
    for nome in ("save.json", "save.bak"):
        arq = PASTA / nome
        try:
            dados = json.loads(arq.read_text("utf-8"))
            if isinstance(dados, dict) and isinstance(dados.get("peixes"), list):
                return dados
        except FileNotFoundError:
            continue
        except (OSError, ValueError):
            try:                      # guarda o arquivo ruim em vez de apagar
                os.replace(arq, PASTA / (nome + ".corrompido"))
            except OSError:
                pass
    return {}


def gravar(dados):
    """Escreve num temporario e troca: queda de energia nao estraga o save."""
    try:
        PASTA.mkdir(parents=True, exist_ok=True)
        tmp, final = PASTA / "save.tmp", PASTA / "save.json"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        if final.exists():
            os.replace(final, PASTA / "save.bak")
        os.replace(tmp, final)
        return True
    except OSError:
        return False


def travar():
    """Impede dois aquarios abertos ao mesmo tempo brigando pelo save."""
    PASTA.mkdir(parents=True, exist_ok=True)
    f = open(PASTA / "trava", "a+")
    try:
        if WINDOWS:
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None


# ---------------------------------------------------------------- catalogos
# nome, preco, agua em cima, agua embaixo, areia
TEMAS = {
    "recife": ("Recife", 0, (10, 44, 82), (5, 21, 36), "#1a1710"),
    "abismo": ("Abismo", 40, (14, 10, 46), (2, 3, 14), "#0e0d1a"),
    "fosforo": ("Fósforo verde", 40, (4, 28, 13), (1, 10, 5), "#06140a"),
    "natal": ("Natal", 40, (30, 52, 84), (14, 24, 48), "#2a3038"),
    "claro": ("Claro, para papel de parede claro", 0, (214, 233, 245), (176, 210, 232), "#dccfb2")}

# nome, preco, matiz, desenho
ENFEITES = {
    "coral": ("Coral", 20, .95, [
        r" \ |  / _ ",
        r"  \| / / |",
        r" \ Y/_/_/ ",
        r"  \|/ /   ",
        r"   |_/    "]),
    "ancora": ("Âncora", 25, .57, [
        r"    o    ",
        r"  --+--  ",
        r" .  |  . ",
        r" \\_|_// ",
        r"   `-'   "]),
    "bau": ("Baú do tesouro", 35, .09, [
        r"  ______  ",
        r" /______\ ",
        r" |__[]__| "]),
    "castelo": ("Castelo", 50, .78, [
        r"        |>       ",
        r"  _    _|_    _  ",
        r" |#|__|###|__|#| ",
        r" |######_######| ",
        r" |#####/ \#####| ",
        r" |#####| |#####| "]),
    "navio": ("Navio naufragado", 45, .07, [
        r"        |\         ",
        r"       _|_\____    ",
        r"   ___/ o  o  o\__ ",
        r"   \_____________/ "]),
    "espelho": ("Espelho", 25, .55, [
        r" .---. ",
        r" |   | ",
        r" |   | ",
        r" '---' "]),
    "pedra": ("Pedra de bolhas", 30, .1, [
        r"  _.-._  ",
        r" (_o_o_) "]),
    "tunel": ("Túnel de pedra", 35, .08, [
        r"    _.-----._    ",
        r"  .'         '.  ",
        r" /             \ ",
        r"|               |"]),
    "ostra": ("Ostra com pérola", 35, .9, [
        r"         ",
        r"  ,___,  ",
        r" (_____) "]),
    "fonte": ("Fonte termal", 40, .05, [
        r"  _/^\_  ",
        r" /_____\ "]),
    "sino": ("Sino submerso", 30, .12, [
        r" _______ ",
        r" |  |  | ",
        r" | /^\ | ",
        r" |/___\| ",
        r" |     | "]),
    "ruinas": ("Ruínas de Atlântida", 120, .45, [
        r" _      .---.      _ ",
        r"| |    / o o \    | |",
        r"| |    \  ^  /    | |",
        r"| |     |===|     | |",
        r"|_|   __|___|__   |_|"]),
    "farol": ("Farol submarino", 40, .02, [
        r"   _   ",
        r"  /o\  ",
        r"  |=|  ",
        r"  |#|  ",
        r" _|=|_ "])}
BOLO = [
    r"  i i i  ",
    r" [~~~~~] ",
    r" [_____] "]
OSTRA_ABERTA = [
    r" .-----. ",
    r"  \   /  ",
    r" (_____) "]
BAU_ABERTO = [
    r" .------. ",
    r" \ $*$* / ",
    r" |__[]__| "]

# nome, preco, tamanho, velocidade, anda em cardume, o que faz
ESPECIES = {
    "comum": ("Peixinho", 30, 1.0, 1.0, True, "clássico"),
    "palhaco": ("Peixe-palhaço", 40, 1.0, 1.0, True, "mora no coral"),
    "cascudo": ("Cascudo", 45, 1.0, .6, False, "ajuda a limpar"),
    "baiacu": ("Baiacu", 50, 1.0, .8, True, "infla no susto"),
    "cavalo": ("Cavalo-marinho", 60, .72, .45, False, "flutua em pé"),
    "medusa": ("Água-viva", 60, .66, .4, False, "brilha à noite"),
    "espada": ("Peixe-espada", 70, .9, 1.6, True, "o mais rápido"),
    "tiktaalik": ("Tiktaalik", 80, 1.0, .7, False, "anda no fundo e sobe para respirar"),
    "nautilo": ("Náutilo", 65, 1.0, .55, False, "nada de ré, em impulsos"),
    "betta": ("Betta", 55, .95, 1.0, False, "briga por território"),
    "moreia": ("Moreia", 60, 1.0, .9, False, "mora no navio naufragado"),
    "axolote": ("Axolote", 55, .9, .55, False, "sempre sorrindo, já nasce manso"),
    "celacanto": ("Celacanto", 75, 1.05, .7, False, "fóssil vivo, fica de cabeça para baixo"),
    "voador": ("Peixe-voador", 65, .9, 1.3, True, "salta e plana fora da água"),
    "anjo": ("Peixe-anjo", 55, 1.0, .6, True, "desliza perto das algas"),
    "plesio": ("Plesiossauro", 90, 1.0, .5, False, "pescoço longo, sobe a cabeça para respirar")}
FOSSEIS = {"tiktaalik", "nautilo", "celacanto", "plesio"}   # os fosseis vivos da conquista "Museu vivo"
ESPECIAIS = {"tiktaalik", "axolote", "nautilo", "moreia", "celacanto", "voador", "plesio"}
# tons da paleta: nome, saturacao, luz (a cauda muda um pouco de cor, como sempre)
TONS = {"vivo": ("Vivo", 1.0, .60), "pastel": ("Pastel", .55, .76), "escuro": ("Escuro", .9, .42),
        "neon": ("Neon", 1.0, .68)}
# cores especiais: nome, matiz, saturacao, luz (quase a mesma cor da cabeca ate a cauda)
CORES_ESPECIAIS = {"branco": ("Branco", .58, .05, .88), "prata": ("Prata", .58, .08, .68),
                   "grafite": ("Grafite", .6, .1, .38), "dourado": ("Dourado", .12, .85, .6),
                   "cobre": ("Cobre", .06, .65, .5), "rose": ("Rosé", .97, .45, .75)}


@lru_cache(maxsize=512)
def arte_peixe(especie, corpo, n, inflado, quadro):
    """Linhas do desenho, virado para a direita. n cresce com a idade."""
    if especie == "palhaco":
        return (">=" + "(|(|(|(|(|(|"[:n + 1] + "°>",)
    if especie == "cascudo":
        return (">=" + "#" * (n + 1) + "°)" + "~-"[quadro],)
    if especie == "baiacu":
        if inflado:
            m = n // 2
            return (" \\" + "'" * (m + 1) + "|" + "'" * m + "/ ",
                    ">(" + ":" * (2 * m + 2) + "°)",
                    " /" + "," * (m + 1) + "|" + "," * m + "\\ ")
        return (">{" + "o" * (n // 2 + 1) + "°)",)
    if especie == "cavalo":
        return ("  ,^, ", " (°==>", " /:)  ", " \\:\\  ", "  `@  ") if n >= 2 else (" ^, ", "(°=>", " )) ", " `@ ")
    if especie == "medusa":
        pernas = (" )|(|( ", " (|)|) ")
        return (" .---. ", "( °_° )") + (pernas if quadro else pernas[::-1])[:1 + (n >= 2)]
    if especie == "espada":
        return (">>" + "=" * (n + 1) + "°>" + "-" * (2 + n // 2),)
    if especie == "plesio":                   # pescoco esticado para a frente; nadadeiras remando
        corpo_ = " ~=<(" + "#" * (n // 2 + 3) + ")=-'"
        pescoco = " " * (len(corpo_) - 3) + "____.-°>"
        nad = [" "] * len(corpo_)
        for k in (int(len(corpo_) * .3), int(len(corpo_) * .62)):
            nad[k:k + 2] = "\\\\" if quadro else "//"
        w = len(pescoco)
        return (pescoco, corpo_.ljust(w), "".join(nad).ljust(w))
    if especie == "tiktaalik":                # perninhas que alternam ao andar
        c = ">~" + "=:" * (n // 2 + 1) + "_°_>"
        pernas = [" "] * len(c)
        for k in (int(len(c) * .35), int(len(c) * .62)):
            pernas[k] = "/" if quadro else "|"
        return (c, "".join(pernas))
    if especie == "nautilo":                  # concha em espiral; tentaculos ondulam
        if n < 2:
            linhas = (" .-.", "(@ )°" + ("~~" if quadro else "-~"), " `-'")
        else:
            linhas = ("  .--.", " ( @  )°" + ("~~~" if quadro else "-~-"), "  `--'")
        w = max(map(len, linhas))
        return tuple(x.ljust(w) for x in linhas)
    if especie == "betta":                    # cauda longa; abre as nadadeiras na briga
        cauda = "}}}}}" if inflado else ("}}}" if quadro else ")}}")
        c = cauda + "=" * (n // 2) + "=(°>"
        if inflado:
            k = len(cauda) + 1
            return ((" " * k + "\\").ljust(len(c)), c, (" " * k + "//").ljust(len(c)))
        return (c,)
    if especie == "moreia":
        return (("~^" if quadro else "^~") * (n // 2 + 2) + "~°>",)
    if especie == "axolote":
        return (">~" + "=" * (n // 2) + "(°w°)",)
    if especie == "celacanto":                # nadadeiras lobadas aparecem embaixo
        c = ">={" + ":" * (n // 2 + 1) + "}°>"
        nad = [" "] * len(c)
        for k in (int(len(c) * .35), int(len(c) * .62)):
            nad[k] = "'"
        return (c, "".join(nad))
    if especie == "voador":                   # asas abertas no salto
        c = ">-" + "=" * (n // 2 + 1) + "°>"
        if inflado:
            k = len(c) // 2
            return ((" " * k + "/").ljust(len(c)), c, (" " * k + "\\").ljust(len(c)))
        return (c,)
    if especie == "anjo":                     # alto e triangular
        meio = "<(" + " " * (n // 2 + 1) + "°>"
        return (("  /|").ljust(len(meio)), meio, ("  \\|").ljust(len(meio)))
    return ("><" + corpo * n + "°>",)


# missoes do dia: texto, moedas. Tres sorteadas por dia entre as que fazem sentido agora
MISSOES = {
    "carinho_todos": ("Faça carinho em todos os peixes", 10),
    "camarao": ("Dê um camarão", 8),
    "horario": ("Alimente no horário de sempre", 8),
    "alimentar3": ("Alimente os peixes 3 vezes", 5),
    "limpar": ("Limpe o aquário", 6),
    "podar": ("Pode as algas", 6),
    "foco": ("Faça uma sessão de foco", 8),
    "moeda": ("Pegue uma moeda afundando", 6),
    "passeio": ("Leve um peixe para passear", 5),
}
BONUS_MISSOES, TETO_GORJETA = 10, 20

# tesouros que podem aparecer ao limpar: nome, moedas, desenho
TESOUROS = {"moeda_antiga": ("Moeda antiga", 15, "¤"), "concha": ("Concha rara", 10, "@"),
            "dente": ("Dente de tubarão", 12, "v"), "perola": ("Pérola", 20, "o")}   # a perola so vem da ostra
CHANCE_TESOURO = .15

# nome, matiz, velocidade, onde nada, linhas acima da agua, quadros (virados para a direita)
VISITANTES = {
    "polvo": ("Polvo", .83, 2.2, "meio", 0, [
        [r"(o_o)", r"/|\|\ "], [r"(o_o)", r"\/|/| "]]),
    "tubarao": ("Tubarão", .58, 6.5, "meio", 0, [[
        r"           /|           ",
        r" |\    ___/ |______     ",
        r" | \__/            `-.  ",
        r" |  __   )))        o \ ",
        r" | /  `--.___  ____vvv' ",
        r" |/          \|         "]]),
    "baleia": ("Baleia", .6, 2.6, "alto", 0, [[
        r"            .-------.   ",
        r" |\_/|    .'         `. ",
        r"  \  `---'         o  | ",
        r"   `-._            ___/ ",
        r"       `----------'     "]]),
    "golfinho": ("Golfinho", .55, 6.0, "salto", 0, [[
        r"       __/|__     ",
        r" |\___/     ' `-._",
        r" |/---.__,\\_,--' "]]),
    "patos": ("Patos", .13, 2.4, "agua", 1.4, [
        [r" _(')>  _(')>  _(')> ", r" \__/   \__/   \__/  "],
        [r" _(')>  _(')>  _(')> ", r" \_./   \_./   \_./  "]]),
    "navio": ("Navio", .09, 2.0, "agua", 3.4, [[
        r"      |\      ",
        r"     /| \     ",
        r"    /_|__\    ",
        r" \__o__o__o_/ "]]),
    "tartaruga": ("Tartaruga", .3, 2.0, "meio", 0, [[
        r"      _____         ",
        r"   .-'\_|_/`-.  ___ ",
        r"  /_/ \_|_/ \_\/ o >",
        r" <__.-._____.-.__.' ",
        r"    \_\     \_\     "], [
        r"      _____         ",
        r"   .-'\_|_/`-.  ___ ",
        r"  /_/ \_|_/ \_\/ o >",
        r" <__.-._____.-.__.' ",
        r"    /_/     /_/     "]]),
    "arraia": ("Arraia", .72, 3.2, "meio", 0, [[
        r"         .--.      ",
        r"      .-'    `-.   ",
        r" ----<     ' '  `> ",
        r"      `-.    .-'   ",
        r"         `--'      "], [
        r"                   ",
        r"      .--------.   ",
        r" ----<     ' '  `> ",
        r"      `--------'   ",
        r"                   "]]),
    "lula": ("Lula", .96, 4.0, "meio", 0, [[
        r" ~~~~\ .-------.   ",
        r"  ~~~~( o        `>",
        r" ~~~~/ `-------'   "], [
        r"  ~~~\ .-------.   ",
        r" ~~~~~( o        `>",
        r"  ~~~/ `-------'   "]]),
    "migracao": ("Cardume migrando", .5, 4.2, "meio", 0, [[
        r" >  >   >  >   >  >  >   > ",
        r"   >  >  >   >  >   >  >   ",
        r" >   >  >  >   >  >   >  > ",
        r"   >  >   >  >  >   >  >   ",
        r" >  >  >   >  >   >  >  >  "], [
        r"  >  >   >  >   >  >  >  > ",
        r" >  >  >   >  >   >  >   > ",
        r"  >   >  >  >   >  >   >   ",
        r" >  >   >  >  >   >  >  >  ",
        r"  >  >  >   >  >   >  >  > "]]),
    "sardinhas": ("Sardinhas", .56, 6.0, "meio", 0, [[
        r"   ><>    ><>   ><>     ",
        r" ><>   ><>   ><>    ><> ",
        r"    ><>   ><>   ><>     ",
        r"  ><>   ><>    ><>      "]]),
    "mergulhador": ("Mergulhador", .12, 2.6, "meio", 0, [[
        r"            ___    ",
        r" \\__.-----.(o_o)   ",
        r" //  |[###]|-'--=> ",
        r"     `-----'       "], [
        r"            ___    ",
        r" //__.-----.(o_o)   ",
        r" \\  |[###]|-'--=> ",
        r"     `-----'       "]]),
    "garrafa": ("Garrafa com mensagem", .38, 1.8, "agua", 2.3, [[
        r" .------.__  ",
        r" | ~~~~ |__] ",
        r" `------'    "]]),
    "lanterna": ("Peixe-lanterna", .62, 2.0, "meio", 0, [[
        r"           .--.     ",
        r"  .    .--'-.  (*)  ",
        r"  |\_.'   O  `.     ",
        r"  | _    vvvvvv'    ",
        r"  |/ `.__^^^^^.     "]]),
    "submarino": ("Submarino", .14, 2.4, "meio", 0, [[
        r"           __|       ",
        r"        __|__|__     ",
        r" |   .-'        `-.  ",
        r" +--(  (o) (o) (o) ) ",
        r" |   `-.________.-'  "], [
        r"           __|       ",
        r"        __|__|__     ",
        r"     .-'        `-.  ",
        r" ---(  (o) (o) (o) ) ",
        r"     `-.________.-'  "]]),
    "monstro": ("Monstro do lago", .4, 1.6, "agua", 3.3, [[
        r"                      ___  ",
        r"                     / o `>",
        r"    .--.     .--.   / .--' ",
        r" .-'    `._.'    `-'_/     "]]),
    "ovni": ("OVNI", .33, 3.4, "ceu", 3.4, [[
        r"     .-^-.     ",
        r"  .-(_____)-.  ",
        r"  `-o-.-o-.-'  "], [
        r"     .-^-.     ",
        r"  .-(_____)-.  ",
        r"  `-.-o-.-o-'  "]]),
    "treno": ("Trenó", .99, 4.2, "ceu", 4.0, [[
        r"   _                  \|/  ",
        r"  (_)_$$               (oo)*",
        r" \_|___|_/- - - - .----/    ",
        r" `-------'        /\  /\    "], [
        r"   _                  \|/  ",
        r"  (_)_$$               (oo)*",
        r" \_|___|_/- - - - .----/    ",
        r" `-------'        ||  ||    "]]),
    "fantasma": ("Barco fantasma", .47, 1.6, "agua", 3.4, [[
        r"     ~|\~     ",
        r"    ~/| ~\    ",
        r"    /_|~ _\~  ",
        r" \__x__o__x_/ "], [
        r"    ~ |\ ~    ",
        r"     /|~ \~   ",
        r"   ~/_| ~_\   ",
        r" \__o__x__o_/ "]])}
for _v in VISITANTES.values():                # todas as linhas com a mesma largura
    for _q in _v[5]:
        _q[:] = [l.ljust(max(map(len, _q))) for l in _q]
# quanto maior o peso, mais comum; o resto vale 10
PESOS = {"mergulhador": 6, "garrafa": 6, "submarino": 2, "monstro": 2, "ovni": 1}
RECADOS = ["beba água!", "alongue as costas", "hoje vai dar certo", "salve seu trabalho",
           "um abraço do mar", "faça um backup", "olhe para longe um pouco"]

CONTAS = ("flocos", "carinhos", "focos", "limpezas", "podas", "filhotes", "lendarios", "garrafas", "aneis", "camaroes", "pegas", "presentes", "fotos",
          "planctons", "corridas", "apostas", "correntes", "tuneis", "badaladas", "ovinhos", "festas", "truques", "cartoes")
# nome, descricao, secreta, teste
CONQUISTAS = {
    "museu": ("Museu vivo", "tiktaalik, náutilo, celacanto e plesiossauro juntos", False,
              lambda a: FOSSEIS <= {p.especie for p in a.peixes}),
    "plancton": ("Noite brilhante", "viu o plâncton brilhar", False, lambda a: a.contas["planctons"] >= 1),
    "elevador": ("Elevador de bolhas", "10 subidas na corrente de bolhas", False,
                 lambda a: a.contas["correntes"] >= 10),
    "torcida": ("Na torcida", "assistiu a uma corrida", False, lambda a: a.contas["corridas"] >= 1),
    "aposta": ("Pé quente", "ganhou uma aposta na corrida", False, lambda a: a.contas["apostas"] >= 1),
    "perola": ("Pérola rara", "pegou uma pérola da ostra", False, lambda a: a.tesouros.get("perola", 0) >= 1),
    "flor": ("Mão verde", "uma planta cresceu até florir", False,
             lambda a: any(a.crescimento(pl) >= 1 for pl in a.plantas)),
    "tunel": ("Passagem secreta", "20 passagens pelo túnel", False, lambda a: a.contas["tuneis"] >= 20),
    "pascoa": ("Caçador de ovos", "achou todos os ovinhos de Páscoa", False, lambda a: a.contas["ovinhos"] >= 5),
    "parabens": ("Parabéns!", "um peixe fez aniversário", False, lambda a: a.contas["festas"] >= 1),
    "truque": ("Adestrador", "um peixe aprendeu um truque", False,
               lambda a: any(n >= VEZES_TRUQUE for p in a.peixes for n in p.truques.values())),
    "cartao": ("Cartão de visita", "salvou o cartão de um peixe", False, lambda a: a.contas["cartoes"] >= 1),
    "refeicao": ("Primeira refeição", "um peixe comeu", False, lambda a: a.contas["flocos"] >= 1),
    "banquete": ("Banquete", "200 flocos comidos", False, lambda a: a.contas["flocos"] >= 200),
    "carinho": ("Amigo dos peixes", "50 carinhos", False, lambda a: a.contas["carinhos"] >= 50),
    "adulto": ("Já é gente grande", "um peixe adulto", False, lambda a: any(p.fase >= 3 for p in a.peixes)),
    "gigante": ("Colosso", "um peixe gigante", False, lambda a: any(p.fase >= 5 for p in a.peixes)),
    "casa": ("Casa cheia", "6 peixes juntos", False, lambda a: len(a.peixes) >= 6),
    "foco": ("Cabeça no lugar", "1 sessão de foco", False, lambda a: a.contas["focos"] >= 1),
    "maratona": ("Maratona", "20 sessões de foco", False, lambda a: a.contas["focos"] >= 20),
    "faxina": ("Água cristalina", "5 limpezas", False, lambda a: a.contas["limpezas"] >= 5),
    "jardim": ("Jardineiro", "5 podas", False, lambda a: a.contas["podas"] >= 5),
    "decorador": ("Decorador", "todos os enfeites", False, lambda a: len(a.enfeites) == len(ENFEITES)),
    "familia": ("Família", "nasceu um filhote", False, lambda a: a.contas["filhotes"] >= 1),
    "colecao": ("Colecionador", "4 espécies juntas", False, lambda a: len({p.especie for p in a.peixes}) >= 4),
    "vigia": ("Vigia do mar", "viu 6 visitantes", False, lambda a: len(a.vistos) >= 6),
    "oceano": ("Conhece o oceano", "viu 14 visitantes", False, lambda a: len(a.vistos) >= 14),
    "correio": ("Correio marítimo", "abriu uma garrafa", False, lambda a: a.contas["garrafas"] >= 1),
    "lendario": ("Lenda viva", "nasceu um peixe lendário", True, lambda a: a.contas["lendarios"] >= 1),
    "coruja": ("Lanche da madrugada", "alimentou entre 0h e 4h", True, lambda a: a.coruja),
    "acrobata": ("Acrobata", "10 passagens pelo anel", False, lambda a: a.contas["aneis"] >= 10),
    "petisco": ("Chef do mar", "5 camarões servidos", False, lambda a: a.contas["camaroes"] >= 5),
    "pega": ("Tá com você!", "peixes brincaram de pega-pega", False, lambda a: a.contas["pegas"] >= 1),
    "amizade": ("Amizade", "recebeu um peixe de presente", False, lambda a: a.contas["presentes"] >= 1),
    "foto": ("Fotógrafo", "tirou uma foto do aquário", False, lambda a: a.contas["fotos"] >= 1),
    "geracao": ("Dinastia", "um peixe da 3ª geração", False,
                lambda a: any(h["geracao"] >= 3 for h in a.historico.values())),
    "ovni": ("Não estamos sós", "viu o OVNI", True, lambda a: "ovni" in a.vistos),
    "susto": ("Que susto!", "sobreviveu ao tubarão", True, lambda a: "tubarao" in a.vistos)}

PRECO_CASAL, PRECO_ISCA = 20, 10
MOEDAS_INICIAIS = 50
DIAS_ATE_SUJAR, DIAS_ATE_CRESCER_ALGA = 3, 4
HORAS_CHOCAR, HORAS_ENTRE_OVOS = 1, 12


# -------------------------------------------------------------------- peixe
class Peixe:
    def __init__(self, d=None):
        d = d if isinstance(d, dict) else {}
        self.nome = str(d.get("nome") or random.choice(NOMES))[:14]
        self.matiz = _numero(d.get("matiz"), random.random(), 0, 1)
        self.tom = d.get("tom") if d.get("tom") in TONS or d.get("tom") in CORES_ESPECIAIS else "vivo"
        self.matiz2 = _numero(d.get("matiz2"), 0, 0, 1) if d.get("matiz2") is not None else None   # cor da cauda
        self.corpo = d.get("corpo") if d.get("corpo") in CORPOS else random.choice(CORPOS)
        e = d.get("especie")
        self.especie = e if isinstance(e, str) and e in ESPECIES else "comum"
        self.inflado, self.quadro = 0.0, 0
        self.mastiga, self.ult_som = 0.0, -9.0  # segundos de mastigacao; ultimo "chomp" escrito
        j = d.get("jeito")
        self.jeito = j if isinstance(j, str) and j in JEITOS else random.choice(list(JEITOS))
        self.rt, self.ry = [], []     # alturas recentes da cabeca: o corpo segue esse caminho
        self.preso, self.olhar, self.rota, self.mira_bola = False, None, [], 0.0
        self.xp = _numero(d.get("xp"), 0, 0, 1e6)
        self.saciedade = _numero(d.get("saciedade"), 45, 0, 100)
        self.humor = _numero(d.get("humor"), 70, 0, 100)
        self.ajuste = _numero(d.get("ajuste"), 1.0, 0.6, 1.6)
        self.nasceu = _numero(d.get("nasceu"), time.time(), 0, 1e11)
        self.lendario = d.get("lendario") is True
        self.pais = str(d.get("pais") or "")[:40]
        pid = d.get("pais_id")
        self.pais_id = [x for x in pid if isinstance(x, str)][:2] if isinstance(pid, list) else []
        self.prefere = d.get("prefere") if d.get("prefere") in ("flocos", "camarao") else random.choice(
            ("flocos", "flocos", "camarao"))      # comida preferida: rende mais humor
        # confianca no dono: decide quem chega perto do mouse e quem foge dele
        self.confianca = _numero(d.get("confianca"), 80 if self.especie == "axolote" else
                                 35 if self.jeito == "timido" else 50, 0, 100)
        self.ult_carinho = _numero(d.get("ult_carinho"), time.time(), 0, 1e11)
        am = d.get("amigos")                  # id de outro peixe -> afinidade (0 a 100)
        self.amigos = ({k: _numero(v, 0, 0, 100) for k, v in list(am.items())[:12] if isinstance(k, str)}
                       if isinstance(am, dict) else {})
        i = d.get("id")
        self.id = i if isinstance(i, str) and 4 <= len(i) <= 16 and i.isalnum() else "%08x" % random.getrandbits(32)
        self.x = LARGURA * random.uniform(.2, .8)
        self.y = random.uniform(CHAO * .35, CHAO * .8)
        self.vx, self.vy = random.choice((-3, 3)), 0.0
        self.lado = self.virando = math.copysign(1, self.vx)   # -1 esquerda, 1 direita
        self.fase_nado = random.random() * 6
        self.alvo, self.troca_alvo = (self.x, self.y), 0.0
        self.pisca = random.uniform(1, 5)
        self.dormindo = False
        self.sono = 0.0          # segundos dormindo (0 = acordado)
        self.acordando = 0.0     # animacao de acordar, contando para baixo
        self.desperto = 0.0      # ate quando fica acordado depois de um susto ou comida
        self.cama = None         # onde dorme: perto de uma alga ou enfeite
        self.preguica = 0.0      # quanto tempo o dono ja esta ativo enquanto este dorme
        # vida social (so enquanto o aquario esta aberto): (id do outro, ate quando)
        self.com = self.persegue = self.ciume = None
        self.segue_pais = self.ronda_ovo = self.patrulha = self.calma = 0.0
        self.explora, self.soneca, self.soneca_dia = (0.0, 0.0), 0.0, -1
        # especies novas: respirar (tiktaalik), cabeca para baixo (celacanto), salto (voador),
        # toca (moreia), espelho
        self.respira = self.de_ponta = self.salto = self.espelho = self.briga = 0.0
        self.voo, self.em_casa = None, False
        # estruturas: subindo na corrente de bolhas [etapa, prazo], seguindo o facho do farol, coroa da corrida
        self.corrente, self.farol, self.coroa = None, 0.0, 0.0
        self.tunel, self.descansa = None, 0.0     # atravessando o tunel [lado, etapa, prazo]; nas ruinas
        self.festa = int(_numero(d.get("festa"), 0, 0, 1e7))   # dia do ultimo aniversario comemorado
        tq = d.get("truques") if isinstance(d.get("truques"), dict) else {}
        self.truques = {k: int(_numero(tq.get(k), 0, 0, 999)) for k in TRUQUES if tq.get(k)}  # vezes ensinado
        mo = d.get("momentos") if isinstance(d.get("momentos"), list) else []
        self.momentos = [[_numero(m[0], 0, 0, 1e11), str(m[1])[:60]] for m in mo
                         if isinstance(m, list) and len(m) == 2][-10:]
        self.truque = None                        # truque em andamento: [tipo, inicio, x, y, lado]
        self.tam = self.tamanho_alvo()

    def dados(self):
        return {k: getattr(self, k) for k in
                ("id", "nome", "especie", "jeito", "matiz", "corpo", "xp", "saciedade", "humor", "ajuste", "nasceu",
                 "lendario", "pais", "pais_id", "amigos", "confianca", "ult_carinho", "prefere", "festa", "truques", "momentos",
                 "tom", "matiz2")}

    def cor_de(self, rabo, faixa=.13):
        """(matiz, saturacao, luz) de um ponto do corpo; rabo 1 e a ponta da cauda."""
        if self.tom in CORES_ESPECIAIS:
            h, s, l = CORES_ESPECIAIS[self.tom][1:]
            return h + rabo * .02, s, l
        s, l = TONS[self.tom][1:]
        if self.matiz2 is not None:           # degrade: da cor da cabeca para a da cauda
            return self.matiz + ((self.matiz2 - self.matiz + .5) % 1 - .5) * rabo, s, l
        return self.matiz + rabo * faixa, s, l

    @property
    def fase(self):
        return sum(self.xp >= x for x, _ in FASES) - 1

    def progresso(self):
        """0 a 100 ate a proxima fase."""
        f = self.fase
        if f == len(FASES) - 1:
            return 100
        a, b = FASES[f][0], FASES[f + 1][0]
        return (self.xp - a) / (b - a) * 100

    def tamanho_alvo(self):
        return ESPECIES[self.especie][2] * self.ajuste * (0.9 + 0.22 * (self.fase + self.progresso() / 100))

    def linhas(self, terminal=False):
        n = self.fase
        if terminal:                  # no terminal a letra nao cresce, o corpo sim
            n = limitar(n + round((self.ajuste - 1) * 5), 0, 8)
        return arte_peixe(self.especie, self.corpo, n, self.inflado > 0, self.quadro)

    def velhice(self):
        """0 ate os 60 dias de vida; cresce ate 1 aos 120. Mais lento, calmo e de cor suave."""
        return limitar((time.time() - self.nasceu) / 86400 / 60 - 1, 0, 1)

    def meio(self, terminal=False):
        """Metade do comprimento."""
        return len(self.linhas(terminal)[0]) * (1.0 if terminal else self.tam) / 2

    def alto(self, terminal=False):
        """Metade da altura."""
        return len(self.linhas(terminal)) * (1.0 if terminal else self.tam) / 2


# ------------------------------------------------------------ datas e codigos
def pascoa(ano):
    """Domingo de Pascoa (algoritmo de Meeus)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * l) // 433
    mes = (h + l - 7 * m + 90) // 25
    return ano, mes, (h + l - 7 * m + 33 * mes + 19) % 32


def epoca(quando=None, sul=True):
    """Qual data especial esta acontecendo: carnaval, outono, junina, halloween, natal, ano_novo ou None."""
    d = time.localtime(quando)
    dia = (d.tm_mon, d.tm_mday)
    if dia >= (12, 31) or dia <= (1, 1):
        return "ano_novo"
    if (12, 1) <= dia <= (12, 26):
        return "natal"
    if (10, 25) <= dia <= (10, 31):
        return "halloween"
    if d.tm_mon == 6:
        return "junina"
    p = time.mktime((*pascoa(d.tm_year), 12, 0, 0, 0, 0, -1))
    if abs(time.mktime((d.tm_year, d.tm_mon, d.tm_mday, 12, 0, 0, 0, 0, -1)) - (p - 47 * 86400)) <= 3 * 86400:
        return "carnaval"
    if ((3, 20) <= dia <= (6, 20)) if sul else ((9, 22) <= dia <= (12, 20)):
        return "outono"
    return None


def codigo_peixe(p):
    """O peixe vira um texto que pode ser colado no aquario de outra pessoa."""
    dados = {k: getattr(p, k) for k in ("nome", "especie", "jeito", "matiz", "corpo", "lendario", "tom", "matiz2")}
    corpo = base64.urlsafe_b64encode(zlib.compress(json.dumps(dados).encode())).decode().rstrip("=")
    return "AQ1.%s.%06x" % (corpo, zlib.crc32(corpo.encode()) & 0xFFFFFF)


def ler_codigo_peixe(texto):
    """Devolve o dicionario do peixe, ou None se o codigo estiver errado."""
    partes = "".join(str(texto).split()).split(".")   # "-" faz parte do base64, "." nao
    if len(partes) != 3 or partes[0] != "AQ1":
        return None
    corpo, soma = partes[1], partes[2]
    try:
        if "%06x" % (zlib.crc32(corpo.encode()) & 0xFFFFFF) != soma.lower():
            return None
        d = json.loads(zlib.decompress(base64.urlsafe_b64decode(corpo + "=" * (-len(corpo) % 4)), bufsize=4096))
    except (ValueError, zlib.error):
        return None
    return d if isinstance(d, dict) else None


# --------------------------------------------------------------- atualizacao
def ler_versao(texto):
    """Acha a linha VERSAO = "x.y.z" e devolve (x, y, z), ou None."""
    import re
    m = re.search(r'^VERSAO = "(\d+)\.(\d+)\.(\d+)"', texto, re.M)
    return tuple(map(int, m.groups())) if m else None


def nome_versao(v):
    return ".".join(map(str, v))


def instalar_codigo(texto, destino):
    """Troca o programa pelo texto novo, guardando o atual como .anterior.

    Antes de trocar, confere se o texto e mesmo deste programa e se o Python
    consegue le-lo. Se algo der errado, o arquivo atual fica como estava.
    """
    destino = Path(destino)
    if not ler_versao(texto) or "class Aquario" not in texto:
        raise ValueError(tr("o arquivo baixado não é do Aquário ASCII"))
    compile(texto, str(destino), "exec")      # erro de sintaxe para aqui
    novo, anterior = destino.with_name(destino.name + ".novo"), destino.with_name(destino.name + ".anterior")
    novo.write_text(texto, encoding="utf-8")
    try:
        import shutil
        shutil.copy2(destino, anterior)
        os.replace(novo, destino)
    finally:
        if novo.exists():
            novo.unlink()
    return anterior


class Atualizador:
    """Procura no GitHub uma versao mais nova deste arquivo.

    So acessa a internet quando voce pede ou, se a opcao estiver ligada, uma
    vez por dia. Baixa apenas o aquario.pyw do repositorio oficial.
    """
    ARQUIVO = "https://raw.githubusercontent.com/%s/main/aquario.pyw" % REPOSITORIO
    LANCAMENTO = "https://api.github.com/repos/%s/releases/latest" % REPOSITORIO
    COMMITS = "https://api.github.com/repos/%s/commits?path=aquario.pyw&per_page=1" % REPOSITORIO

    def __init__(self):
        self.ocupado = False
        self.resposta = None          # ("nova", versao, texto, novidade), ("em_dia",) ou ("erro", motivo)
        self.disponivel = None        # a ultima ("nova", ...) encontrada
        self.manual = False

    @staticmethod
    def _baixar_binario(url):
        from urllib.request import Request, urlopen
        with urlopen(Request(url, headers={"User-Agent": "aquario-ascii"}), timeout=60) as r:
            return r.read(80_000_000)

    @staticmethod
    def _baixar(url):
        from urllib.request import Request, urlopen
        pedido = Request(url, headers={"User-Agent": "aquario-ascii", "Cache-Control": "no-cache"})
        with urlopen(pedido, timeout=15) as r:
            return r.read(3_000_000).decode("utf-8")

    def procurar(self, manual):
        if self.ocupado:
            return False
        import threading
        self.ocupado, self.manual = True, manual
        threading.Thread(target=self._procurar, daemon=True).start()
        return True

    def _procurar(self):
        if getattr(sys, "frozen", False):
            return self._procurar_exe()
        try:
            texto = self._baixar(self.ARQUIVO)
            versao = ler_versao(texto)
            if not versao:
                self.resposta = ("erro", tr("não reconheci o arquivo do GitHub"))
            elif versao <= ler_versao('VERSAO = "%s"' % VERSAO):
                self.resposta = ("em_dia",)
            else:
                novidade = ""
                try:                          # a mensagem do ultimo envio, so para mostrar
                    c = json.loads(self._baixar(self.COMMITS))
                    novidade = c[0]["commit"]["message"].splitlines()[0][:90]
                except Exception:
                    pass
                self.resposta = self.disponivel = ("nova", versao, texto, novidade)
        except Exception as e:                # sem internet, GitHub fora do ar...
            self.resposta = ("erro", tr("sem conexão com o GitHub (%s)") % type(e).__name__)
        finally:
            self.ocupado = False

    def _procurar_exe(self):
        """No .exe, a novidade vem da ultima versao publicada (release) no GitHub."""
        try:
            r = json.loads(self._baixar(self.LANCAMENTO))
            versao = ler_versao('VERSAO = "%s"' % str(r.get("tag_name", "")).lstrip("v"))
            exe = next((a["browser_download_url"] for a in r.get("assets", []) if a["name"].endswith(".exe")), None)
            if not versao or not exe:
                self.resposta = ("erro", tr("não achei o .exe no GitHub"))
            elif versao <= ler_versao('VERSAO = "%s"' % VERSAO):
                self.resposta = ("em_dia",)
            else:
                self.resposta = self.disponivel = ("nova", versao, exe, str(r.get("name") or "")[:90])
        except Exception as e:
            self.resposta = ("erro", tr("sem conexão com o GitHub (%s)") % type(e).__name__)
        finally:
            self.ocupado = False


def programa():
    """O arquivo deste programa: o .pyw, ou o .exe quando empacotado."""
    return Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve()


def arquivo_anterior():
    p = programa()
    return p.with_name(p.stem + ".anterior.exe") if p.suffix == ".exe" else p.with_name(p.name + ".anterior")


def trocar_exe(conteudo):
    """Troca o .exe em uso: o Windows deixa renomear um .exe aberto, so nao apagar."""
    if conteudo[:2] != b"MZ" or len(conteudo) < 1_000_000:
        raise ValueError(tr("o arquivo baixado não é um programa válido"))
    exe, anterior = programa(), arquivo_anterior()
    novo = exe.with_name(exe.stem + ".novo.exe")
    novo.write_bytes(conteudo)
    if anterior.exists():
        anterior.unlink()
    os.replace(exe, anterior)
    os.replace(novo, exe)


# ------------------------------------------------------------ icone e imagens
def icone_ico():
    """Icone do programa (um peixinho laranja), desenhado aqui mesmo, de 16 a 256 px.
    Os grandes servem para a area de trabalho e o Explorer em icones grandes."""
    def ponto(u, v):
        if math.hypot(u - .7, v - .45) <= .055:
            return (255, 255, 255, 255)                                    # olho
        if (((u - .56) / .3) ** 2 + ((v - .5) / .2) ** 2 <= 1               # corpo
                or (.12 <= u <= .3 and abs(v - .5) <= (.3 - u) * 1.3)):    # rabo
            return (36, 140 + int(60 * (1 - v)), 255, 255)                 # laranja (BGRA)
        if math.hypot(u - .5, v - .5) <= .5:
            return (110 - int(70 * v), 60 - int(30 * v), 12, 255)          # agua azul
        return (0, 0, 0, 0)

    def linha(t, y, amostras):                # uma linha de pixels, com bordas suavizadas
        px = bytearray()
        for x in range(t):
            soma = [0, 0, 0, 0]
            for i in range(amostras):
                for j in range(amostras):
                    c = ponto((x + (i + .5) / amostras) / t, (y + (j + .5) / amostras) / t)
                    for k in range(3):
                        soma[k] += c[k] * c[3]
                    soma[3] += c[3]
            a = soma[3] / amostras ** 2
            px += bytes([round(soma[k] / soma[3]) if soma[3] else 0 for k in range(3)] + [round(a)])
        return px

    imagens = []
    for t in (16, 24, 32, 48, 64, 128, 256):
        n = 1 if t <= 16 else 3
        if t == 256:                          # o de 256 vai em PNG, como o Windows espera
            imagens.append((0, fazer_png(t, t, b"".join(linha(t, y, n) for y in range(t)), alfa=True)))
            continue
        px = b"".join(linha(t, y, n) for y in range(t - 1, -1, -1))   # BMP: de baixo para cima
        mascara = bytes(((t + 31) // 32 * 4) * t)
        cab = struct.pack("<IiiHHIIiiII", 40, t, t * 2, 1, 32, 0, len(px) + len(mascara), 0, 0, 0, 0)
        imagens.append((t, cab + px + mascara))
    saida = struct.pack("<HHH", 0, 1, len(imagens))
    inicio = 6 + 16 * len(imagens)
    for t, dados in imagens:
        saida += struct.pack("<BBBBHHII", t, t, 0, 0, 1, 32, len(dados), inicio)
        inicio += len(dados)
    return saida + b"".join(d for _, d in imagens)


def arquivo_icone():
    caminho = PASTA / "icone.ico"
    try:
        dados = icone_ico()
        if not caminho.exists() or caminho.read_bytes() != dados:
            PASTA.mkdir(parents=True, exist_ok=True)
            caminho.write_bytes(dados)
        return caminho
    except OSError:
        return None


def fazer_png(w, h, bgra, alfa=False):
    """PNG a partir de pixels BGRA, de cima para baixo, so com a biblioteca padrao."""
    n = 4 if alfa else 3
    rgb = bytearray(w * h * n)
    rgb[0::n], rgb[1::n], rgb[2::n] = bgra[2::4], bgra[1::4], bgra[0::4]
    if alfa:
        rgb[3::4] = bgra[3::4]
    passo = w * n
    linhas = b"".join(b"\0" + bytes(rgb[i * passo:(i + 1) * passo]) for i in range(h))

    def bloco(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6 if alfa else 2, 0, 0, 0))
            + bloco(b"IDAT", zlib.compress(linhas, 6)) + bloco(b"IEND", b""))


def fazer_gif(w, h, quadros, centesimos):
    """GIF animado com 125 cores fixas.

    Truque para nao precisar do algoritmo LZW completo: cada pixel vira um
    codigo de 8 bits e a tabela e reiniciada a cada 120 pixels, entao os
    codigos nunca crescem. O arquivo fica maior, mas sai rapido e certo.
    """
    nivel = [min(4, (v * 5) // 256) for v in range(256)]
    tr, tg, tb = (bytes(n * k for n in nivel) for k in (25, 5, 1))
    paleta = b"".join(bytes((round(i // 25 * 63.75), round(i // 5 % 5 * 63.75), round(i % 5 * 63.75)))
                      for i in range(125)) + bytes(9)
    saida = bytearray(b"GIF89a" + struct.pack("<HHBBB", w, h, 0xE6, 0, 0) + paleta)
    saida += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"           # repete sempre
    n = w * h
    for bgra in quadros:
        # soma os tres canais de uma vez, como numeros grandes: nao ha "vai um"
        idx = (int.from_bytes(bgra[2::4].translate(tr), "big") + int.from_bytes(bgra[1::4].translate(tg), "big")
               + int.from_bytes(bgra[0::4].translate(tb), "big")).to_bytes(n, "big")
        fluxo = b"".join(b"\x80" + idx[i:i + 120] for i in range(0, n, 120)) + b"\x81"
        saida += b"\x21\xF9\x04\x00" + struct.pack("<H", centesimos) + b"\x00\x00"
        saida += b"\x2C" + struct.pack("<HHHHB", 0, 0, w, h, 0) + b"\x07"
        for i in range(0, len(fluxo), 255):
            pedaco = fluxo[i:i + 255]
            saida += bytes((len(pedaco),)) + pedaco
        saida += b"\x00"
    return bytes(saida + b"\x3B")


def capturar_tela(x, y, w, h):
    """Copia um retangulo da tela (Windows), em BGRA de cima para baixo."""
    import ctypes
    from ctypes import wintypes as wt
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    u.GetDC.restype, u.GetDC.argtypes = wt.HDC, [wt.HWND]
    u.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
    g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = wt.HDC, [wt.HDC]
    g.CreateCompatibleBitmap.restype = wt.HBITMAP
    g.CreateCompatibleBitmap.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int]
    g.SelectObject.restype, g.SelectObject.argtypes = wt.HGDIOBJ, [wt.HDC, wt.HGDIOBJ]
    g.BitBlt.argtypes = [wt.HDC] + [ctypes.c_int] * 4 + [wt.HDC, ctypes.c_int, ctypes.c_int, wt.DWORD]
    g.GetDIBits.argtypes = [wt.HDC, wt.HBITMAP, wt.UINT, wt.UINT, ctypes.c_void_p, ctypes.c_void_p, wt.UINT]
    g.DeleteObject.argtypes, g.DeleteDC.argtypes = [wt.HGDIOBJ], [wt.HDC]

    class Cabecalho(ctypes.Structure):
        _fields_ = [("tam", wt.DWORD), ("w", wt.LONG), ("h", wt.LONG), ("planos", wt.WORD),
                    ("bits", wt.WORD), ("comp", wt.DWORD), ("img", wt.DWORD), ("xm", wt.LONG),
                    ("ym", wt.LONG), ("usadas", wt.DWORD), ("importantes", wt.DWORD)]
    tela = u.GetDC(None)
    mem = g.CreateCompatibleDC(tela)
    bmp = g.CreateCompatibleBitmap(tela, w, h)
    velho = g.SelectObject(mem, bmp)
    try:
        g.BitBlt(mem, 0, 0, w, h, tela, x, y, 0x00CC0020 | 0x40000000)   # copia, incluindo janelas em camadas
        g.SelectObject(mem, velho)
        cab = Cabecalho(ctypes.sizeof(Cabecalho), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(w * h * 4)
        if not g.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(cab), 0):
            raise OSError(tr("não consegui ler a tela"))
        return buf.raw
    finally:
        g.DeleteObject(bmp)
        g.DeleteDC(mem)
        u.ReleaseDC(None, tela)


_GANCHOS = []                          # mantem vivos os ponteiros usados pelo Tk


def letras_sem_suavizacao():
    """So neste processo: faz o Tk criar fontes sem suavizacao (NONANTIALIASED_QUALITY).

    Com fundo transparente, a suavizacao mistura a borda de cada letra com a
    cor-chave e desenha um contorno em volta dos peixes, que nenhuma cor-chave
    resolve em papel de parede com contraste. Troca, na tabela de importacao da
    DLL do Tk, a CreateFontIndirectW por uma versao que pede letra sem suavizar.
    Nao mexe em nada do Windows nem dos outros programas.
    """
    if not WINDOWS:
        return False
    import ctypes
    from ctypes import wintypes as wt
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetModuleHandleW.restype, k32.GetModuleHandleW.argtypes = ctypes.c_void_p, [wt.LPCWSTR]
    k32.VirtualProtect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, ctypes.POINTER(wt.DWORD)]
    base = next((b for b in map(k32.GetModuleHandleW, ("tk86t.dll", "tcl9tk90.dll", "tk90.dll", "tk86.dll")) if b),
                None)
    if not base:
        return False
    u32 = lambda a: ctypes.c_uint32.from_address(a).value
    ptr = ctypes.sizeof(ctypes.c_void_p)
    nt = base + u32(base + 0x3C)
    opcional = nt + 24
    diretorio = opcional + (120 if ctypes.c_uint16.from_address(opcional).value == 0x20b else 104)
    imp = base + u32(diretorio)
    while u32(imp + 12):
        dll = ctypes.string_at(base + u32(imp + 12)).lower()
        nomes, slots = base + (u32(imp) or u32(imp + 16)), base + u32(imp + 16)
        imp += 20
        if dll != b"gdi32.dll":
            continue
        i = 0
        while True:
            v = ctypes.c_size_t.from_address(nomes + i * ptr).value
            if not v:
                return False
            if not v >> (ptr * 8 - 1) and ctypes.string_at(base + v + 2) == b"CreateFontIndirectW":
                slot = slots + i * ptr
                tipo = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)
                original = tipo(ctypes.c_size_t.from_address(slot).value)

                def criar(logfont):
                    if logfont:
                        ctypes.c_ubyte.from_address(logfont + 26).value = 3   # lfQuality
                    return original(logfont)
                novo = tipo(criar)
                velho = wt.DWORD()
                if not k32.VirtualProtect(slot, ptr, 0x04, ctypes.byref(velho)):
                    return False
                ctypes.c_size_t.from_address(slot).value = ctypes.cast(novo, ctypes.c_void_p).value
                k32.VirtualProtect(slot, ptr, velho.value, ctypes.byref(velho))
                _GANCHOS.extend((original, novo))
                return True
            i += 1
    return False


def tom_medio(bgra, passo=37):
    """Cor media de uma captura BGRA, ja como cor-chave de transparencia.
    O Windows suaviza as letras misturando-as com a cor-chave; se ela for
    parecida com o papel de parede, essa mistura some (antes era um contorno escuro)."""
    n = len(bgra) // 4
    idx = range(0, n, passo) if n > passo else range(n)
    soma = [0, 0, 0]
    for i in idx:
        for c in range(3):
            soma[c] += bgra[i * 4 + c]
    b, g, r = (round(v / max(1, len(idx))) for v in soma)
    # bits incomuns: evita que alguma cor do proprio desenho caia exatamente na chave
    return "#%02x%02x%02x" % (r | 1, g & 0xfe | (0 if g else 2), b | 1)


def papel_de_parede_mudou(antes=[None]):
    """O Windows regrava este arquivo a cada troca de papel de parede (inclusive na apresentacao)."""
    try:
        t = (Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Themes/TranscodedWallpaper").stat().st_mtime
    except OSError:
        return False
    mudou, antes[0] = antes[0] is not None and t != antes[0], t
    return mudou


def pasta_imagens():
    for nome in ("Pictures", "Imagens"):
        base = Path.home() / nome
        if base.is_dir():
            break
    else:
        base = PASTA
    destino = base / "Aquario ASCII"
    destino.mkdir(parents=True, exist_ok=True)
    return destino


class Bandeja:
    """Icone perto do relogio do Windows e atalhos de teclado globais.

    Cria uma janela invisivel so para receber os avisos do Windows; o Tk
    entrega essas mensagens junto com as dele, na mesma linha de execucao.
    """
    CHAMADA = 0x8001                          # WM_APP + 1
    ATALHOS = {1: ord("A"), 2: ord("H"), 3: ord("M")}

    def __init__(self, icone, ao_clicar, ao_menu, ao_atalho):
        import ctypes
        from ctypes import wintypes as w
        self.c, self.w = ctypes, w
        u = self.u = ctypes.WinDLL("user32")
        k = ctypes.WinDLL("kernel32")
        self.shell = ctypes.WinDLL("shell32")
        resultado = ctypes.c_ssize_t
        Proc = ctypes.WINFUNCTYPE(resultado, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        u.DefWindowProcW.argtypes, u.DefWindowProcW.restype = [w.HWND, w.UINT, w.WPARAM, w.LPARAM], resultado

        class Classe(ctypes.Structure):
            _fields_ = [("estilo", w.UINT), ("proc", Proc), ("extra1", ctypes.c_int), ("extra2", ctypes.c_int),
                        ("inst", w.HINSTANCE), ("icone", w.HICON), ("cursor", w.HANDLE),
                        ("fundo", w.HBRUSH), ("menu", w.LPCWSTR), ("nome", w.LPCWSTR)]

        class Aviso(ctypes.Structure):           # NOTIFYICONDATAW
            _fields_ = [("tam", w.DWORD), ("hwnd", w.HWND), ("id", w.UINT), ("flags", w.UINT),
                        ("msg", w.UINT), ("icone", w.HICON), ("dica", w.WCHAR * 128), ("estado", w.DWORD),
                        ("mascara", w.DWORD), ("info", w.WCHAR * 256), ("versao", w.UINT),
                        ("titulo", w.WCHAR * 64), ("info_flags", w.DWORD), ("guid", ctypes.c_byte * 16),
                        ("icone_balao", w.HICON)]
        self.chamadas = (ao_clicar, ao_menu, ao_atalho)
        u.RegisterWindowMessageW.argtypes, u.RegisterWindowMessageW.restype = [w.LPCWSTR], w.UINT
        self.recriada = u.RegisterWindowMessageW("TaskbarCreated")
        self.aviso = None                     # o Windows ja manda mensagens enquanto a janela nasce
        self.proc = Proc(self._proc)          # guardar a referencia: senao o Python apaga
        k.GetModuleHandleW.restype, k.GetModuleHandleW.argtypes = w.HMODULE, [w.LPCWSTR]
        inst = k.GetModuleHandleW(None)
        u.RegisterClassW.argtypes = [ctypes.POINTER(Classe)]
        u.RegisterClassW(ctypes.byref(Classe(0, self.proc, 0, 0, inst, None, None, None, None, "AquarioASCIIBandeja")))
        u.CreateWindowExW.restype = w.HWND
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [
            w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
        self.hwnd = u.CreateWindowExW(0, "AquarioASCIIBandeja", "Aquario ASCII", 0, 0, 0, 0, 0, None, None, inst, None)
        if not self.hwnd:
            raise OSError("não consegui criar a janela da bandeja")
        u.LoadImageW.restype = w.HANDLE
        u.LoadImageW.argtypes = [w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT]
        ico = u.LoadImageW(None, str(icone), 1, 16, 16, 0x10) if icone else None
        if not ico:
            u.LoadIconW.restype, u.LoadIconW.argtypes = w.HICON, [w.HINSTANCE, ctypes.c_void_p]
            ico = u.LoadIconW(None, ctypes.c_void_p(32512))
        self.aviso = Aviso()
        self.aviso.tam, self.aviso.hwnd, self.aviso.id = ctypes.sizeof(Aviso), self.hwnd, 1
        self.aviso.flags, self.aviso.msg, self.aviso.icone = 1 | 2 | 4, self.CHAMADA, ico
        self.aviso.dica = tr("Aquário ASCII")
        self.shell.Shell_NotifyIconW.argtypes = [w.DWORD, ctypes.POINTER(Aviso)]
        self.shell.Shell_NotifyIconW(0, ctypes.byref(self.aviso))
        u.RegisterHotKey.argtypes = [w.HWND, ctypes.c_int, w.UINT, w.UINT]
        u.UnregisterHotKey.argtypes = [w.HWND, ctypes.c_int]
        self.atalhos_ok = {}

    def _proc(self, hwnd, msg, wp, lp):
        try:
            if msg == self.CHAMADA:
                evento = lp & 0xFFFF
                if evento == 0x0202:          # clique esquerdo solto
                    self.chamadas[0]()
                elif evento == 0x0205:        # clique direito solto
                    self.chamadas[1]()
                return 0
            if msg == 0x0312:                 # WM_HOTKEY
                self.chamadas[2](wp)
                return 0
            if msg == self.recriada and self.aviso:   # o Explorer reiniciou: o icone some, entao volta
                self.shell.Shell_NotifyIconW(0, self.c.byref(self.aviso))
        except Exception:
            anotar_erro()
        return self.u.DefWindowProcW(hwnd, msg, wp, lp)

    def ligar_atalhos(self, ligar):
        for i, tecla in self.ATALHOS.items():
            self.u.UnregisterHotKey(self.hwnd, i)
            # Ctrl + Alt, sem repetir enquanto a tecla fica apertada
            self.atalhos_ok[i] = bool(ligar and self.u.RegisterHotKey(self.hwnd, i, 2 | 1 | 0x4000, tecla))

    def notificar(self, titulo, texto):
        a = self.aviso
        a.flags, a.titulo, a.info, a.info_flags = 1 | 2 | 4 | 0x10, titulo[:63], texto[:255], 1
        self.shell.Shell_NotifyIconW(1, self.c.byref(a))
        a.flags = 1 | 2 | 4

    def fechar(self):
        self.ligar_atalhos(False)
        self.shell.Shell_NotifyIconW(2, self.c.byref(self.aviso))


def autostart_rapido(atual, exe, arquivo):
    """Comando novo de inicio com o Windows, se o atual abre este mesmo arquivo com um Python que
    tem o Tk 9 (bem mais lento no Windows). None: nao mexer."""
    partes = re.findall(r'"([^"]+)"', str(atual))
    if len(partes) != 2 or partes[1].lower() != str(arquivo).lower():
        return None
    if not list((Path(partes[0]).parent / "DLLs").glob("*tk9*.dll")):
        return None
    w = Path(exe).with_name("pythonw.exe")
    return '"%s" "%s"' % (w if w.exists() else exe, arquivo)


def reabrir(argumentos=()):
    """Abre de novo este programa; o novo processo espera este fechar."""
    import subprocess
    exe = sys.executable
    if WINDOWS and not getattr(sys, "frozen", False):
        w = Path(exe).with_name("pythonw.exe")
        exe = str(w) if w.exists() else exe
    cmd = [exe] if getattr(sys, "frozen", False) else [exe, str(programa())]
    subprocess.Popen(cmd + ["--reabrir"] + list(argumentos), close_fds=True)


# -------------------------------------------------------------------- clima
class Clima:
    """Temperatura e umidade pelo Open-Meteo (gratuito, sem cadastro).

    So acessa a internet depois que uma cidade e escolhida no menu. Os pedidos
    correm em outra linha de execucao para a animacao nunca travar.
    """
    BUSCA = "https://geocoding-api.open-meteo.com/v1/search?"
    TEMPO = "https://api.open-meteo.com/v1/forecast?"

    def __init__(self):
        self.dados, self.em = None, 0.0       # (temperatura, umidade, vento)
        self.sol, self.chuva = None, False    # (nascer, por) de hoje, em segundos
        self.proxima, self.ocupado = 0.0, False
        self.achada = None                    # cidade encontrada, False se nao achou

    @staticmethod
    def _json(base, **campos):
        from urllib.parse import urlencode
        from urllib.request import Request, urlopen
        pedido = Request(base + urlencode(campos), headers={"User-Agent": "aquario-ascii"})
        with urlopen(pedido, timeout=10) as r:
            return json.loads(r.read(200000).decode("utf-8"))

    def _em_paralelo(self, tarefa, *args):
        import threading
        self.ocupado = True

        def rodar():
            try:
                tarefa(*args)
            finally:
                self.ocupado = False
        threading.Thread(target=rodar, daemon=True).start()

    def procurar(self, texto):
        if not self.ocupado:
            self._em_paralelo(self._procurar, texto)
            return True
        return False

    def _procurar(self, texto):
        try:
            for nome in dict.fromkeys((texto, texto.split(",")[0].strip())):
                r = self._json(self.BUSCA, name=nome, count=1, language="pt", format="json")
                if r.get("results"):
                    c = r["results"][0]
                    self.achada = {"nome": str(c["name"])[:24], "regiao": str(c.get("admin1") or "")[:24],
                                   "lat": float(c["latitude"]), "lon": float(c["longitude"])}
                    return
            self.achada = False
        except Exception:                     # sem internet, resposta estranha...
            self.achada = False

    def manter(self, cidade):
        """Chamado sempre; so consulta a cada meia hora (5 min depois de falhar)."""
        if cidade and not self.ocupado and time.time() >= self.proxima:
            self.proxima = time.time() + 300
            self._em_paralelo(self._consultar, cidade)

    def _consultar(self, cidade):
        try:
            r = self._json(self.TEMPO, latitude=cidade["lat"], longitude=cidade["lon"],
                           current="temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation,weather_code",
                           daily="sunrise,sunset", timezone="auto", forecast_days=1)
            a = r["current"]
            try:
                self.sol = tuple(time.mktime(time.strptime(r["daily"][k][0], "%Y-%m-%dT%H:%M"))
                                 for k in ("sunrise", "sunset"))
            except (KeyError, IndexError, ValueError, OverflowError):
                self.sol = None
            codigo = a.get("weather_code") or 0
            self.chuva = (a.get("precipitation") or 0) > 0 or 51 <= codigo <= 67 or 80 <= codigo <= 99
            self.dados = (round(a["temperature_2m"]), round(a["relative_humidity_2m"]),
                          round(a["wind_speed_10m"]))
            self.em = time.time()
            self.proxima = self.em + 1800
        except Exception:
            pass

    def atual(self):
        """Dados com mais de 3 horas nao sao mostrados como se fossem de agora."""
        return self.dados if self.dados and time.time() - self.em < 10800 else None


# ----------------------------------------------------------------- simulacao
def ler_horario(texto):
    """'8', '8h30' ou '08:30' viram '08:30'; qualquer outra coisa vira None."""
    partes = str(texto).strip().lower().replace("h", ":").rstrip(":").split(":")
    if 1 <= len(partes) <= 2 and all(p.isascii() and p.isdigit() for p in partes):
        h, m = int(partes[0]), int(partes[1]) if len(partes) == 2 else 0
        if h < 24 and m < 60:
            return "%02d:%02d" % (h, m)
    return None


class Aquario:
    """Toda a vida do aquario. Nao sabe se vai para a tela ou para o terminal."""

    def __init__(self, terminal=False):
        self.terminal = terminal
        d = carregar()
        self._ler_config(d.get("config") if isinstance(d.get("config"), dict) else {})
        self.peixes = [Peixe(p) for p in d["peixes"][:MAX_PEIXES]] if d else []
        if not self.peixes:
            self.peixes = [Peixe({"nome": tr("Bolha"), "matiz": 0.08, "corpo": "("})]
        self.relogio_real = _numero(d.get("visto"), time.time(), 0, 1e11)
        self._ler_estado(d.get("estado") if isinstance(d.get("estado"), dict) else {})
        for p in self.peixes:                 # peixes de saves antigos entram no historico
            self.registrar(p, "inicio")
        usar_tema(self.config["tema"])
        self.clima = Clima()
        self.placa = None             # lembrete que um peixe esta carregando
        self.lembrado = {}            # quando cada lembrete apareceu pela ultima vez
        self.gotas = []
        self.comida, self.bolhas, self.efeitos, self.avisos = [], [], [], []
        self.t = 0.0
        self.cursor = None            # (x, y) do mouse, em caracteres
        self.noite = False
        self.prox_bolha = 1.0
        self.visita, self.prox_visita = None, random.uniform(60, 180)
        self.nivel = 0.0              # quanto a agua baixou para caber um navio
        self.juntos, self.prox_cardume, self.alvo_cardume = False, 15.0, (LARGURA / 2, CHAO / 2)
        self.sessao = None            # foco ou pausa em andamento
        self.esponja = None           # posicao da esponja durante a limpeza
        self.sino = False
        self.ondas = []               # [x, y, idade] de cada clique por perto
        self.brincadeira, self.prox_brinca = None, random.uniform(20, 50)
        self.bola = {"x": LARGURA * .3, "y": 2.0, "vx": 0.0, "vy": 0.0, "giro": 0.0, "chute": 0.0}
        # sinais do computador; ficam assim, neutros, no terminal e fora do Windows
        self.cpu, self.mem, self.ocioso, self.som = None, None, 0.0, 0.0
        self.ativo = 0.0                      # ha quantos segundos o dono esta mexendo no PC
        self.territorios = {}                 # enfeite -> id do peixe que cuida dele
        self.moedas_agua = []                 # moedas afundando: [x, y, ja_no_fundo_ha]
        self.plancton, self.plancton_fim = [], 0.0        # [x, y, fase] de cada pontinho brilhante
        self.corrida = None                   # corrida na pista em andamento
        self.roda_ang, self.roda_vel, self.prox_coluna, self.aceso = 0.0, 1.2, 0.0, False
        self.perola, self.badalo, self.prox_vapor, self.frio = False, 0.0, 0.0, False
        self.bolo = None                      # aniversario em andamento: {"peixe", "x", "fim"}
        self.semente_mao = None               # (x, y) da semente que segue o mouse
        # caracol: posicao no caminho pelo vidro e pelo fundo; camarao: x, alvo, pulo
        self.caracol_u, self.camarao = random.uniform(0, 50), [LARGURA * .6, LARGURA * .6, 0.0]
        # o mouse: velocidade, ha quanto tempo esta parado e sustos por sacudir
        self.cursor_ant, self.cursor_vel, self.parado = None, 0.0, 0.0
        self.rastro, self.espanto = [], 0.0
        self.caminho = []                     # posicoes recentes do mouse: circulos ensinam truques
        self.encontros = {}                   # par de amigos -> ultima vez que estavam juntos
        self.online, self.ritmo, self.calor = True, .5, 0.0
        self.ult_save, self.salvou, self.segundo = 0.0, True, 0.0
        self.ult_refeicao = self.relogio_real
        rnd = random.Random(7)        # cenario sempre igual entre execucoes
        # x, altura, fase do balanco, sorteio (tipo e cor), raridade (densidade)
        self.algas = [(x + rnd.uniform(-.4, .4), rnd.randint(3, 7), rnd.random() * 6,
                       rnd.randrange(1000), rnd.random())
                      for base in range(0, MAX_COLUNAS, 46)
                      for x in (base + d for d in (3, 5.5, 8, 11, 14, 17, 19.5, 24, 27,
                                                   30, 33.5, 37, 39.5, 42.5))]
        self.detalhes = [(rnd.random(), rnd.random(), rnd.random()) for _ in range(MAX_COLUNAS)]
        pedras = ""
        while len(pedras) < MAX_COLUNAS:
            pedras += "(" + "_" * rnd.randint(0, 3) + ")" + " " * rnd.randint(0, 1)
        self.pedras = pedras
        self.particulas = [(rnd.random(), rnd.random(), rnd.uniform(.5, 1.5), rnd.random() * 6)
                           for _ in range(90)]
        self.areia = [(rnd.choice(".,:;.'\"`"), rnd.uniform(.3, .55))
                      for _ in range(MAX_COLUNAS)]
        self.manchas = [(rnd.random(), rnd.random(), rnd.choice(".,'`:%"), rnd.uniform(.2, .3))
                        for _ in range(260)]
        self.passar_tempo()           # fome acumulada enquanto estava fechado

    # -- persistencia
    def _ler_config(self, cfg):
        self.config = {k: cfg.get(k, v) for k, v in CONFIG_PADRAO.items()}
        c = self.config
        c["escala"] = _numero(c["escala"], 1.0, 0.6, 2.5)
        for chave in ("pos", "tam"):
            v = c[chave]
            if not (isinstance(v, list) and len(v) == 2 and all(type(n) is int for n in v)):
                c[chave] = None
        v = c["pos_relogio"]          # fracao da largura e da altura, de 0 a 1
        v = v if isinstance(v, list) and len(v) == 2 else [.5, 0.0]
        c["pos_relogio"] = [_numero(v[0], .5, 0, 1), _numero(v[1], 0.0, 0, 1)]
        h = c["comida_auto"] if isinstance(c["comida_auto"], list) else []
        c["comida_auto"] = sorted({ler_horario(x) for x in h} - {None})[:12]
        v = c["reacoes"] if isinstance(c["reacoes"], dict) else {}
        c["reacoes"] = {k: v[k] if isinstance(v.get(k), bool) else ligada for k, (_, ligada) in REACOES.items()}
        c["fps"] = c["fps"] if c["fps"] in (30, 60) else 30
        c["painel_tam"] = c["painel_tam"] if c["painel_tam"] in (.85, 1.0, 1.2, 1.4) else 1.0
        if c["fps_revisto"] is not True:   # ate a 1.6.2 o padrao era 60: todos passam a 30 uma vez
            c["fps"], c["fps_revisto"] = 30, True
        c["atualizar_auto"] = c["atualizar_auto"] is not False
        c["atalhos"] = c["atalhos"] is not False
        c["idioma"] = c["idioma"] if c["idioma"] in ("pt", "en") else None
        v = c["lembretes"] if isinstance(c["lembretes"], list) else [list(x) for x in LEMBRETES_PRONTOS]
        c["lembretes"] = [[str(t)[:40], q, bool(a)] for t, q, a in
                          (x for x in v if isinstance(x, list) and len(x) == 3)
                          if (isinstance(q, int) and 5 <= q <= 1440) or ler_horario(q) == q][:12]
        c["ult_verificacao"] = _numero(c["ult_verificacao"], 0, 0, 1e11)
        for chave, opcoes, padrao in (("agua", AGUAS, "salgada"), ("chao", CHAOS, "areia"),
                                      ("algas", DENSIDADES, "medias")):
            c[chave] = c[chave] if isinstance(c[chave], str) and c[chave] in opcoes else padrao
        v = c["tipos_alga"] if isinstance(c["tipos_alga"], list) else []
        c["tipos_alga"] = [k for k in TIPOS_ALGA if k in v] or list(TIPOS_ALGA)
        v = c["efeitos"] if isinstance(c["efeitos"], dict) else {}
        c["efeitos"] = {k: v[k] if isinstance(v.get(k), bool) else True for k in EFEITOS}
        v = c["cidade"]
        if not (isinstance(v, dict) and isinstance(v.get("nome"), str)
                and all(isinstance(v.get(k), (int, float)) for k in ("lat", "lon"))):
            c["cidade"] = None

    def _ler_estado(self, e):
        def lista(chave, validos):
            v = e.get(chave)
            return [x for x in v if isinstance(x, str) and x in validos] if isinstance(v, list) else []
        self.moedas = int(_numero(e.get("moedas"), MOEDAS_INICIAIS, 0, 1e9))
        contas = e.get("contas") if isinstance(e.get("contas"), dict) else {}
        self.contas = {k: int(_numero(contas.get(k), 0, 0, 1e9)) for k in CONTAS}
        self.conquistas = lista("conquistas", CONQUISTAS)
        self.vistos = set(lista("vistos", VISITANTES))
        self.temas = {"recife", "claro"} | set(lista("temas", TEMAS))
        if self.config["tema"] not in self.temas:
            self.config["tema"] = "recife"
        enf = e.get("enfeites") if isinstance(e.get("enfeites"), dict) else {}
        self.enfeites = {k: {"x": _numero(v.get("x"), .5, 0, 1), "visivel": v.get("visivel") is not False}
                         for k, v in enf.items() if k in ENFEITES and isinstance(v, dict)}
        h = e.get("historico") if isinstance(e.get("historico"), dict) else {}
        self.historico = {}
        for k, v in h.items():
            if isinstance(v, dict) and isinstance(k, str):
                self.historico[k] = {
                    "nome": str(v.get("nome", "?"))[:14],
                    "especie": v.get("especie") if v.get("especie") in ESPECIES else "comum",
                    "matiz": _numero(v.get("matiz"), .5, 0, 1),
                    "pais": [x for x in v.get("pais", []) if isinstance(x, str)][:2] if isinstance(v.get("pais"), list) else [],
                    "geracao": int(_numero(v.get("geracao"), 1, 1, 999)),
                    "lendario": v.get("lendario") is True,
                    "origem": v.get("origem") if v.get("origem") in ("inicio", "loja", "ovo", "amigo") else "inicio",
                    "saiu": v.get("saiu") is True}
        b = e.get("brinquedos") if isinstance(e.get("brinquedos"), dict) else {}
        self.brinquedos = {k: {"visivel": v.get("visivel") is not False}
                           for k, v in b.items() if k in BRINQUEDOS and isinstance(v, dict)}
        self.sujeira = _numero(e.get("sujeira"), 0, 0, 100)
        self.mato = _numero(e.get("mato"), 0, 0, 100)
        self.coruja = e.get("coruja") is True
        self.plancton_dia = int(_numero(e.get("plancton_dia"), 0, 0, 1e7))
        # dia em que o aquario foi instalado (saves antigos: o peixe mais velho)
        self.instalado = _numero(e.get("instalado"), min((p.nasceu for p in self.peixes), default=time.time()), 0, 1e11)
        self.festa_aquario = int(_numero(e.get("festa_aquario"), 0, 0, 1e7))
        ov = e.get("ovinhos") if isinstance(e.get("ovinhos"), dict) else {}
        self.ovinhos = {"ano": int(_numero(ov.get("ano"), 0, 0, 9999)),
                        "achados": [int(i) for i in ov.get("achados", []) if isinstance(i, int) and 0 <= i < 5][:5]
                        if isinstance(ov.get("achados"), list) else []}
        pl = e.get("plantas") if isinstance(e.get("plantas"), list) else []
        self.plantas = [{"x": _numero(q.get("x"), .5, 0, 1), "plantou": _numero(q.get("plantou"), time.time(), 0, 1e11),
                         "sorteio": int(_numero(q.get("sorteio"), 0, 0, 999))}
                        for q in pl if isinstance(q, dict)][:MAX_PLANTAS]
        rf = e.get("refeicoes")               # [hora do dia em minutos, posicao 0-1, dia] das ultimas
        self.refeicoes = ([x for x in rf if isinstance(x, list) and len(x) == 3
                           and all(isinstance(v, (int, float)) for v in x)][-40:] if isinstance(rf, list) else [])
        self.ultimo_ovo = _numero(e.get("ultimo_ovo"), 0, 0, 1e11)
        te = e.get("tesouros") if isinstance(e.get("tesouros"), dict) else {}
        self.tesouros = {k: int(_numero(v, 0, 0, 1e6)) for k, v in te.items() if k in TESOUROS}
        di = e.get("diario") if isinstance(e.get("diario"), dict) else {}
        ms = di.get("missoes") if isinstance(di.get("missoes"), list) else []
        self.diario = {
            "dia": int(_numero(di.get("dia"), 0, 0, 1e7)), "seq": int(_numero(di.get("seq"), 0, 0, 1e6)),
            "gorjeta": int(_numero(di.get("gorjeta"), 0, 0, 1e3)), "aberto": _numero(di.get("aberto"), 0, 0, 4e3),
            "alimentou": int(_numero(di.get("alimentou"), 0, 0, 1e3)),
            "carinhos": [x for x in di.get("carinhos", []) if isinstance(x, str)][:40]
            if isinstance(di.get("carinhos"), list) else [],
            "feitos": [x for x in di.get("feitos", []) if x in MISSOES] if isinstance(di.get("feitos"), list) else [],
            "missoes": [[m[0], int(_numero(m[1], 0, 0, 1e9)), m[2] is True] for m in ms
                        if isinstance(m, list) and len(m) == 3 and m[0] in MISSOES][:3],
            "bonus": di.get("bonus") is True}
        o = e.get("ovo")
        self.ovo = None
        if isinstance(o, dict):
            self.ovo = {"x": _numero(o.get("x"), .5, 0, 1), "nasce": _numero(o.get("nasce"), 0, 0, 1e11),
                        "matiz": _numero(o.get("matiz"), .5, 0, 1), "corpo": o.get("corpo"),
                        "especie": o.get("especie"), "jeito": o.get("jeito"),
                        "lendario": o.get("lendario") is True, "pais": str(o.get("pais") or ""),
                        "tom": o.get("tom"), "matiz2": o.get("matiz2"),
                        "pais_id": [x for x in o.get("pais_id", []) if isinstance(x, str)][:2]
                        if isinstance(o.get("pais_id"), list) else []}

    def salvar(self):
        self.ult_save = self.t
        self.salvou = gravar({
            "versao": 2, "visto": time.time(), "config": self.config,
            "peixes": [p.dados() for p in self.peixes],
            "estado": {"moedas": self.moedas, "contas": self.contas, "conquistas": self.conquistas,
                       "vistos": sorted(self.vistos), "temas": sorted(self.temas),
                       "enfeites": self.enfeites, "brinquedos": self.brinquedos, "historico": self.historico, "sujeira": self.sujeira, "mato": self.mato,
                       "coruja": self.coruja, "ultimo_ovo": self.ultimo_ovo, "ovo": self.ovo,
                       "refeicoes": self.refeicoes, "diario": self.diario, "tesouros": self.tesouros,
                       "plancton_dia": self.plancton_dia, "plantas": self.plantas,
                       "instalado": self.instalado, "festa_aquario": self.festa_aquario, "ovinhos": self.ovinhos}})

    def passar_tempo(self):
        agora = time.time()
        horas = max(0.0, agora - self.relogio_real) / 3600
        self.relogio_real = agora
        ajuda = max(.25, 1 - .35 * sum(p.especie == "cascudo" for p in self.peixes)
                    - .15 * sum(self.tem(k) for k in MORADORES))
        self.sujeira = min(100, self.sujeira + ajuda * horas / 24 / DIAS_ATE_SUJAR * 100)
        self.mato = min(100, self.mato + horas / 24 / DIAS_ATE_CRESCER_ALGA * 100)
        for p in self.peixes:
            p.saciedade = max(0.0, p.saciedade - 100 / HORAS_ATE_FOME * horas)
            # o humor caminha devagar para a saciedade; o peixe nunca morre
            meta = max(p.saciedade - max(0, self.sujeira - 60) * .6, 15)
            p.humor += (meta - p.humor) * (1 - math.exp(-horas / 4))

    # -- acoes de cuidado
    def alimentar(self, x=None, n=5, manual=True):
        if x is None and self.tem("comedouro"):
            x = self.x_comedouro()            # a comida sem lugar marcado cai do comedouro
        x = LARGURA * random.uniform(.2, .8) if x is None else x
        if manual and time.localtime().tm_hour < 4:
            self.coruja = True
        if manual:                            # os peixes lembram a hora e o lugar
            h = time.localtime()
            self.diario["alimentou"] += 1
            agora = h.tm_hour * 60 + h.tm_min
            if any(min(abs(m - agora), 1440 - abs(m - agora)) <= 15 for m in self.horarios_comida()):
                self.marcar_feito("horario")
            dia = int(time.time() // 86400)
            ult = self.refeicoes[-1] if self.refeicoes else None
            if not ult or ult[2] != dia or abs(ult[0] - (h.tm_hour * 60 + h.tm_min)) > 20:
                self.refeicoes = (self.refeicoes + [[h.tm_hour * 60 + h.tm_min, round(x / LARGURA, 3), dia]])[-40:]
        for _ in range(min(n, 40 - len(self.comida))):
            self.comida.append({"x": limitar(x + random.uniform(-2.5, 2.5), 1, LARGURA - 1),
                                "y": random.uniform(.6, 1.8), "f": random.random() * 6,
                                "vida": 40.0, "c": random.choice("o°.o:"),
                                "h": random.uniform(.08, .13), "manual": manual})

    def dar_camarao(self):
        if not self.gastar(PRECO_CAMARAO):
            return False
        self.comida.append({"x": LARGURA * random.uniform(.2, .8), "y": 1.0, "f": random.random() * 6,
                            "vida": 60.0, "c": "&", "h": .02, "camarao": True, "manual": True})
        self.contas["camaroes"] += 1
        return True

    def comprar_brinquedo(self, k):
        if k == "roda" and "pedra" not in self.enfeites:      # a roda fica sobre a pedra de bolhas
            return False
        if k in self.brinquedos or not self.gastar(BRINQUEDOS[k][1]):
            return False
        self.brinquedos[k] = {"visivel": True}
        self.bola.update(x=LARGURA * .3, y=1.0)
        self.salvar()
        return True

    def tem(self, k):
        return self.brinquedos.get(k, {}).get("visivel", False)

    def anel(self):
        """Centro do anel, que flutua devagar."""
        return LARGURA * .68, max(3.5 + self.nivel, CHAO * .5) + math.sin(self.t * .8) * .6

    # -- sono: passar o mouse nao acorda; acordam aos poucos, ou de susto
    def acordar(self, p, susto=False, por=60.0):
        if p.sono <= 0 and p.acordando <= 0:
            p.desperto = max(p.desperto, self.t + por)
            return
        p.sono, p.preguica, p.dormindo, p.soneca = 0.0, 0.0, False, 0.0
        p.desperto = max(p.desperto, self.t + por)
        if susto:                             # acorda de uma vez, de olho arregalado
            p.acordando = .45
            p.vy -= 2.0
            self.emote(p, "?", .6, sempre=True)
        elif p.acordando <= 0:
            p.acordando = 1.7                 # olho abre aos poucos, pisca e se espreguica

    def escolher_cama(self, p):
        lugares = [a[0] for a in self.alguns_algas()]
        lugares += [self.x_enfeite(k) for k, e in self.enfeites.items() if e.get("visivel") and k in ENFEITES]
        lugares += [self.x_planta(pl) for pl in self.plantas] * 2     # as plantas sao o lugar preferido
        if self.frio and self.visivel("fonte"):
            lugares = [self.x_enfeite("fonte")]                     # noite fria: todos perto da fonte
        meio = p.meio(self.terminal)
        x = random.choice(lugares) + random.uniform(-2, 2) if lugares else random.uniform(meio, LARGURA - meio)
        p.cama = limitar(x, meio + .5, max(meio + 1, LARGURA - meio - .5))

    # -- especies com jeito proprio de nadar
    def casa_moreia(self):
        for k in ("navio", "castelo", "ancora"):
            if self.enfeites.get(k, {}).get("visivel"):
                return k
        return None

    def especial(self, p, meio, dt, dormindo):
        """Para onde as especies com comportamento proprio vao (ou None: nada como os outros)."""
        esp, t = p.especie, self.t
        if dormindo and esp != "moreia":
            return None
        def andar_no_fundo(v):
            p.troca_alvo -= dt
            if p.troca_alvo <= 0:
                p.alvo, p.troca_alvo = (random.uniform(meio, max(meio + 1, LARGURA - meio)), CHAO), random.uniform(5, 12)
            return (p.alvo[0], CHAO), v
        if esp == "tiktaalik":                # anda no fundo; de vez em quando sobe para respirar
            if t < p.respira:
                topo = .9 + self.nivel + p.alto(self.terminal)
                if p.y < topo + .6 and random.random() < dt * 3:
                    self.bolhas.append([p.x + p.lado * meio, topo - .6, random.random() * 6, .2])
                return (p.x + p.lado, topo), 4.0
            if random.random() < dt / 70:
                p.respira = t + 5
            return andar_no_fundo(2.6)
        if esp == "plesio":                   # nada devagar; de vez em quando leva a cabeca ate a superficie
            if t < p.respira:
                topo = .9 + self.nivel + p.alto(self.terminal)
                if p.y < topo + .6 and random.random() < dt * 3:
                    self.bolhas.append([p.x + p.lado * meio, topo - 1.2, random.random() * 6, .2])
                return (p.x + p.lado * 2, topo), 3.0
            if random.random() < dt / 90:
                p.respira = t + 6
            return None
        if esp == "axolote":                  # anda devagar no fundo (o mouse ainda atrai: e manso)
            return None if self.cursor else andar_no_fundo(1.8)
        if esp == "nautilo":                  # de ré, em impulsos; de dia no fundo, de noite em cima
            p.troca_alvo -= dt
            if p.troca_alvo <= 0:
                y = random.uniform(3, 6) if self.noite else random.uniform(CHAO - 4, CHAO - 1.5)
                p.alvo, p.troca_alvo = (random.uniform(meio, max(meio + 1, LARGURA - meio)), y), random.uniform(6, 12)
            impulso = max(0.0, math.sin(t * 1.8 + p.matiz * 9)) ** 2
            return p.alvo, .6 + 4.5 * impulso
        if esp == "moreia":                   # mora na toca: so a cabeca para fora
            casa = self.casa_moreia()
            if not casa:
                p.em_casa = False
                return None if not dormindo else andar_no_fundo(.5)
            cx = self.x_enfeite(casa) + (2 if p.matiz > .5 else -2)
            p.em_casa = abs(p.x - cx) < 2.5 and abs(p.y - (CHAO - 1.4)) < 1.5
            return (cx, CHAO - 1.4), (.5 if dormindo else 2.5)
        if esp == "celacanto" and t < p.de_ponta:
            p.vx *= 1 - min(1, dt * 6)        # freia e fica parado de cabeca para baixo
            return (p.x, p.y), 0.0
        if esp == "voador" and t < p.salto:   # pega impulso para o salto
            topo = .9 + self.nivel + p.alto(self.terminal)
            if p.y < 2.4 + self.nivel + p.alto(self.terminal) and self.nivel > 1.8:
                p.salto, p.voo = 0.0, [p.x, self.t, math.copysign(1, p.lado or 1)]
                self.respingo(p.x, .5 + self.nivel)
            return (p.x + p.lado * 4, topo), 9.0
        return None

    def respingo(self, x, y):
        for _ in range(6):
            self.efeito(x, y, random.choice(".'"), .55, random.uniform(-3, 3), random.uniform(-3, -1), .6)

    def voar(self, p, dt):
        """O peixe-voador sai da agua, plana alguns caracteres e cai com um respingo."""
        x0, t0, lado = p.voo
        f = (self.t - t0) / 1.6
        superficie = .5 + self.nivel
        p.inflado = .3                        # asas abertas
        p.x = limitar(x0 + lado * 11 * f, 2, LARGURA - 2)
        p.y = superficie - 1.9 * math.sin(math.pi * min(f, 1)) + .4
        p.vx, p.vy, p.virando, p.lado = lado * 7, 0.0, lado, lado
        p.fase_nado += dt * 6
        self._rastrear(p)
        if f >= 1:
            p.voo, p.vy = None, 3.0
            self.respingo(p.x, superficie)

    # -- vida social: amizades, territorio, ciume, pais e filhotes
    AMIGO = 30                                # afinidade que ja conta como amizade

    # -- estruturas: pedra de bolhas, roda d'agua, farol, plancton e pista de corrida
    def visivel(self, k):
        return self.enfeites.get(k, {}).get("visivel", False)

    def roda(self):
        """Centro da roda d'agua, presa no meio da coluna de bolhas (None sem a pedra ou sem a roda)."""
        if not (self.tem("roda") and self.visivel("pedra")):
            return None
        return self.x_enfeite("pedra"), max(4.5 + self.nivel, CHAO - 9)

    def facho(self, d, abre=0.0):
        """Ponto do facho do farol a d linhas da lampada; o facho varre devagar de um lado ao outro."""
        a = -math.pi / 2 + math.sin(self.t * .3) * 1.05 + abre
        return self.x_enfeite("farol") + math.cos(a) * d * 2, CHAO - 3.2 + math.sin(a) * d

    def subir_corrente(self, p):
        """Na corrente de bolhas: vai ate a pedra, sobe levado pelas bolhas e as vezes repete."""
        x = self.x_enfeite("pedra")
        if p.corrente[0] == 0:
            if abs(p.x - x) < 1.6 and abs(p.y - (CHAO - 3.5)) < 1.3:
                p.corrente[0] = 1
            return (x, CHAO - 3.5), 6.0
        topo = 2.2 + self.nivel + p.alto(self.terminal)
        rd = self.roda()
        if rd and abs(p.y - rd[1]) < 1.5:
            self.roda_vel = max(self.roda_vel, 5.0)        # empurra a roda ao passar
        if p.y < topo + .6:
            self.contas["correntes"] += 1
            p.humor = min(100, p.humor + 1)
            p.corrente = [0, p.corrente[1]] if random.random() < .55 else None
            if random.random() < .5:
                self.emote(p, "^o^", .14)
        return (x + math.sin(self.t * 4 + p.matiz * 9) * .4, topo), 11.0

    def plancton_hoje(self):
        """Nem toda noite tem plancton: sorteado pelo dia (com o farol, mais vezes)."""
        return random.Random(self.hoje() * 7 + 3).random() < (.6 if "farol" in self.enfeites else .35)

    def soltar_plancton(self):
        self.plancton_dia = self.hoje()
        self.plancton_fim = self.t + 240
        self.plancton = [[random.uniform(2, LARGURA - 2), random.uniform(3 + self.nivel, CHAO - 2), random.random() * 6]
                         for _ in range(36)]
        self.contas["planctons"] += 1
        self.avisar(tr("O plâncton está brilhando!"))
        self.salvar()

    def _mover_plancton(self, dt):
        if self.t > self.plancton_fim:
            self.plancton = []
        alvo = self.facho(6) if self.aceso else None      # o facho do farol atrai o plancton
        for pl in self.plancton:
            x, y, f = pl
            x += math.sin(self.t * .7 + f) * .7 * dt
            y += math.cos(self.t * .5 + f * 2) * .35 * dt
            if alvo:
                x += limitar(alvo[0] - x, -1, 1) * .6 * dt
                y += limitar(alvo[1] - y, -1, 1) * .3 * dt
            pl[0], pl[1] = limitar(x, 1, LARGURA - 1), limitar(y, 2 + self.nivel, CHAO - 1)

    def plancton_perto(self, p):
        """O pontinho que o peixe acordado vai cacar (e come o que ja alcancou)."""
        if not self.plancton or p.especie in ("medusa", "cascudo"):
            return None
        pl = min(self.plancton, key=lambda q: (q[0] - p.x) ** 2 + 4 * (q[1] - p.y) ** 2)
        if abs(pl[0] - p.x) < p.meio(self.terminal) + .4 and abs(pl[1] - p.y) < .9:
            self.plancton.remove(pl)
            p.humor = min(100, p.humor + 1)
            self.efeito(pl[0], pl[1], "*", .5, 0, -.6, .5)
            return None
        return (pl[0], pl[1]) if math.hypot(pl[0] - p.x, (pl[1] - p.y) * 2) < 24 else None

    def linha_corrida(self):
        """x das duas boias: a largada na esquerda, a chegada na direita."""
        return 3.0, LARGURA - 3.0

    def corredores(self):
        return [p for p in self.peixes if not p.dormindo and p.acordando <= 0 and not p.preso and not p.voo
                and p.especie not in ("medusa", "cascudo", "cavalo")]

    def iniciar_corrida(self, aposta=None, valor=APOSTA):
        """Os mais rapidos (e o peixe da aposta, se houver) vao para a largada."""
        if self.corrida or not self.tem("pista") or self.noite:
            return False
        livres = self.corredores()
        favorito = self.por_id(aposta) if aposta else None
        if aposta and favorito not in livres:
            return False
        vagas = int(limitar((CHAO - 6.5 - self.nivel) // 2.6 + 1, 2, 4))
        outros = sorted((q for q in livres if q is not favorito),
                        key=lambda q: -ESPECIES[q.especie][3] * random.uniform(.7, 1.3))
        grupo = (([favorito] if favorito else []) + outros)[:vagas]
        if len(grupo) < 2 or (favorito and not self.gastar(valor)):
            return False
        random.shuffle(grupo)
        topo, fundo = 4 + self.nivel, CHAO - 2.5
        raia = (fundo - topo) / max(1, len(grupo) - 1)
        self.corrida = {"fase": "largada", "ate": self.t + 4 + LARGURA / 8, "ids": [q.id for q in grupo],
                        "raia": {q.id: topo + i * raia for i, q in enumerate(grupo)},
                        "forca": {q.id: random.uniform(.8, 1.2) for q in grupo},
                        "aposta": (favorito.id, valor) if favorito else None, "conta": None,
                        # todos largam com a cabeca na mesma linha: o comprido nao sai na frente
                        "linha": self.linha_corrida()[0] + 2 * max(q.meio(self.terminal) for q in grupo) + .5}
        for q in grupo:
            q.corrente, q.farol, q.rota, q.mira_bola = None, 0.0, [], 0.0
        self.efeito(LARGURA / 2, topo - 1, tr("corrida!"), .14, 0, -.5, 2.0)
        return True

    def correr(self, p, meio):
        """Alvo de quem esta na corrida (None para quem nao esta)."""
        c = self.corrida
        if not c or p.id not in c["raia"]:
            return None
        y = c["raia"][p.id]
        x0, x1 = self.linha_corrida()
        if c["fase"] == "corrida":
            # a especie pesa menos que na natacao normal: o peixe-espada nao ganha sempre
            folego = .12 * math.sin(self.t * 1.4 + p.matiz * 20)       # arrancadas e cansaco
            return (x1 + 6, y), 15.0 * (c["forca"][p.id] + folego) * ESPECIES[p.especie][3] ** -.85
        if c["fase"] == "conta":
            p.virando = 1.0                   # todos olhando para a chegada
            return (c["linha"] - meio, y), 3.0
        return (c["linha"] - meio, y), 7.0

    def _correr(self, dt):
        c = self.corrida
        if not c:
            return
        grupo = [self.por_id(i) for i in c["ids"]]
        if None in grupo or any(q.dormindo or q.preso for q in grupo) or self.noite or not self.tem("pista"):
            if c["aposta"]:                   # corrida cancelada: a aposta volta
                self.moedas += c["aposta"][1]
            self.corrida = None
            return
        x0, x1 = self.linha_corrida()
        if c["fase"] == "largada":
            prontos = all(abs(q.x + q.meio(self.terminal) - c["linha"]) < 2 and abs(q.y - c["raia"][q.id]) < 1.2
                          for q in grupo)
            if prontos or self.t > c["ate"]:
                c["fase"], c["ate"] = "conta", self.t + 3
        elif c["fase"] == "conta":
            n = math.ceil(c["ate"] - self.t)
            if n != c["conta"]:
                c["conta"] = n
                self.efeito(LARGURA / 2, 3 + self.nivel, str(n) if n > 0 else tr("vai!"), .14, 0, -.4, .9)
            if self.t >= c["ate"]:
                c["fase"], c["ate"] = "corrida", self.t + 30
        else:
            lider = max(grupo, key=lambda q: q.x + q.meio(self.terminal))
            if lider.x + lider.meio(self.terminal) >= x1 - .5 or self.t > c["ate"]:
                self.vencer(lider)

    def vencer(self, p):
        c, self.corrida = self.corrida, None
        p.coroa = self.t + 10
        p.humor = min(100, p.humor + 6)
        self.lembrar(p, tr("venceu uma corrida"))
        self.contas["corridas"] += 1
        if c["aposta"] and c["aposta"][0] == p.id:
            self.contas["apostas"] += 1
            self.avisar(tr("%s venceu! A aposta rendeu $%d") % (p.nome, 2 * c["aposta"][1]))
            self.moedas += 2 * c["aposta"][1]
        else:
            self.avisar(tr("%s venceu a corrida") % p.nome)
        self.salvar()

    # -- tunel, ostra, fonte termal, sino, comedouro, ruinas, moradores e plantas
    def x_comedouro(self):
        return LARGURA * .12

    def ostra_aberta(self):
        return self.visivel("ostra") and self.t % 45 > 33

    def no_tunel(self, p):
        return (self.visivel("tunel") and abs(p.x - self.x_enfeite("tunel")) < 6.5
                and p.y > CHAO - 2.4 and not p.preso)

    def atravessar_tunel(self, p, meio):
        """Entra por um lado do tunel, rente ao chao, e sai pelo outro."""
        lado, etapa, _ = p.tunel
        xt, y = self.x_enfeite("tunel"), CHAO - .4 - p.alto(self.terminal)
        a, b = meio + .5, max(meio + 1, LARGURA - meio - .5)       # ate onde o peixe consegue ir
        entrada, saida = limitar(xt - lado * (9 + meio), a, b), limitar(xt + lado * (10 + meio), a, b)
        if abs(entrada - xt) < 7.5 or abs(saida - xt) < 7.5:      # encostado no vidro: nao da para passar
            p.tunel = None
            return (p.x, p.y - 1), 2.0
        if etapa == 0:
            if abs(p.x - entrada) < 2 and abs(p.y - y) < 1:
                p.tunel[1] = 1
            return (entrada, y), 5.0
        if (p.x - saida) * lado > -1.5:
            p.tunel = None
            self.contas["tuneis"] += 1
            p.humor = min(100, p.humor + 1)
            return (p.x + lado * 3, y - 1), 4.0
        return (saida, y), 6.0

    def esconderijo(self, p):
        """Onde o timido se esconde do mouse sacudido: dentro do tunel ou atras de uma planta."""
        lugares = [(pl, CHAO - 1.5) for pl in map(self.x_planta, self.plantas)]
        if self.visivel("tunel") and p.alto(self.terminal) < 1:
            lugares.append((self.x_enfeite("tunel"), CHAO - .4 - p.alto(self.terminal)))
        return min(lugares, key=lambda l: abs(l[0] - p.x), default=None)

    def topo_ruinas(self, p):
        """Lugar de descanso em cima da cabeca de pedra."""
        return self.x_enfeite("ruinas") + math.sin(p.matiz * 20) * 1.5, CHAO - 4.9 - p.alto(self.terminal)

    def badalar(self, forte=True):
        """O sino balanca: anel de bolhas (fim do foco) ou so um toque (peixe esbarrou)."""
        if not self.visivel("sino"):
            return
        x = self.x_enfeite("sino")
        self.badalo = self.t + (3.0 if forte else 1.2)
        self.contas["badaladas"] += 1
        if forte:
            self.ondas.append([x, CHAO - 3.5, 0.0])
        for k in range(6 if forte else 2):
            self.bolhas.append([x + random.uniform(-2, 2), CHAO - 4.5, random.random() * 6, .3])

    def pegar_perola(self, x, y):
        if not (self.perola and self.ostra_aberta()):
            return False
        xo = self.x_enfeite("ostra")
        if abs(x - xo) > 2.2 or abs(y - (CHAO - 1.2)) > 1.6:
            return False
        self.perola = False
        nome, valor, _ = TESOUROS["perola"]
        self.tesouros["perola"] = self.tesouros.get("perola", 0) + 1
        self.moedas += valor
        for _ in range(6):
            self.efeito(xo, CHAO - 1.2, random.choice("*+·"), .55, random.uniform(-3, 3), random.uniform(-3, 0), .9)
        self.avisar(tr("Achou: %s! +%d moedas") % (tr(nome), valor))
        self.salvar()
        return True

    def x_planta(self, pl):
        return 1.5 + pl["x"] * max(1, LARGURA - 3)

    @staticmethod
    def crescimento(pl):
        """0 (semente) a 1 (adulta, com flor), ao longo de 4 dias."""
        return limitar((time.time() - pl["plantou"]) / 86400 / 4, 0, 1)

    def plantar(self, x, y=None):
        """A semente afunda de onde o mouse estava ate a areia e so entao brota."""
        if len(self.plantas) >= MAX_PLANTAS:
            return False
        y = limitar(CHAO - 3 if y is None else y, 2 + self.nivel, CHAO - .45)
        queda = (CHAO - .45 - y) / 5
        self.efeito(x, y, "°", .1, 0, 5, queda)
        self.plantas.append({"x": round(limitar((x - 1.5) / max(1, LARGURA - 3), 0, 1), 3),
                             "plantou": time.time() + queda, "sorteio": random.randrange(1000)})
        self.salvar()
        return True

    def altura_planta(self, pl):
        """Quantas linhas a planta ocupa agora (0 enquanto a semente cai)."""
        g = self.crescimento(pl)
        if time.time() < pl["plantou"]:
            return 0
        if g < .3:
            return 1
        return 2 + round((g - .3) / .7 * (max(2, min(6, round(CHAO * .35))) - 2))

    def planta_em(self, x, y):
        """A planta sob o ponto (x, y), se houver."""
        for pl in reversed(self.plantas):
            alt = self.altura_planta(pl)
            if alt and abs(x - self.x_planta(pl)) < 1.6 and CHAO - .4 - alt - .6 < y < CHAO + .6:
                return pl
        return None

    def comprar_semente(self):
        return len(self.plantas) < MAX_PLANTAS and self.gastar(PRECO_SEMENTE)

    def arrancar_planta(self, pl=None):
        if pl in self.plantas:
            self.plantas.remove(pl)
        elif self.plantas and pl is None:
            self.plantas.pop()
        else:
            return
        self.salvar()

    def caminho_caracol(self):
        """O caracol sobe e desce pelo vidro dos lados e atravessa o fundo, ida e volta."""
        alto, baixo = CHAO * .45, CHAO - .45
        parede, chao = baixo - alto, LARGURA - 1.6
        total = 2 * parede + chao
        u = self.caracol_u % (2 * total)
        ida = u < total
        u = u if ida else 2 * total - u
        if u < parede:
            return .8, alto + u, "parede", ida
        if u < parede + chao:
            return .8 + u - parede, baixo, "chao", ida
        return LARGURA - .8, baixo - (u - parede - chao), "parede", ida

    def _moradores(self, dt):
        if self.tem("caracol"):
            self.caracol_u += .3 * dt
        if self.tem("camaraozinho"):
            c = self.camarao
            c[2] = max(0.0, c[2] - dt)
            if abs(c[1] - c[0]) < .5:
                if c[2] <= 0:                 # para um pouco, depois escolhe outro lugar
                    c[1], c[2] = limitar(c[0] + random.uniform(-15, 15), 2, LARGURA - 2), random.uniform(2, 6)
            elif c[2] <= 0:
                c[0] += limitar(c[1] - c[0], -4 * dt, 4 * dt)

    def lugar_morador(self, k):
        if k == "caracol":
            x, y, _, _ = self.caminho_caracol()
            return x, y
        c = self.camarao
        return c[0], CHAO - .45

    def _estruturas_por_segundo(self):
        """Fonte termal, sino esbarrado, perola e moradores: decisoes de cada segundo."""
        noite = self.noite or self.luz() < .8
        clima = self.clima.atual() if self.config["cidade"] else None
        self.frio = noite and (clima[0] < 16 if clima else time.localtime().tm_mon in (6, 7, 8))
        if self.visivel("ostra"):
            fase = self.t % 45
            if 33 < fase < 34.2 and not self.perola and random.random() < .12:
                self.perola = True
            elif fase < 33:
                self.perola = False
        if self.visivel("sino") and self.t > self.badalo and random.random() < .04:
            x = self.x_enfeite("sino")
            if any(abs(q.x - x) < 3 and q.y > CHAO - 5 and not q.dormindo for q in self.peixes):
                self.badalar(forte=False)
        visiveis = [k for k in MORADORES if self.tem(k)]
        for k in visiveis:                    # limpam devagar: ~1% por hora cada um
            self.sujeira = max(0.0, self.sujeira - 1 / 3600)
        if visiveis and random.random() < 1 / 40:     # alguem vai espiar o morador
            mx, my = self.lugar_morador(random.choice(visiveis))
            curiosos = [q for q in self.peixes if not q.dormindo and not q.preso and abs(q.x - mx) < 25]
            if curiosos:
                q = random.choice(curiosos)
                q.olhar = [mx, my - 1, 4.0 if q.jeito == "curioso" else 2.0]

    # -- datas: aniversarios, festa do aquario e Pascoa
    @staticmethod
    def completa_hoje(desde, agora=None):
        """Meses completados hoje (0 se hoje nao e dia de festa): todo mes no 1o ano, depois todo ano."""
        import calendar
        a, b = time.localtime(desde), time.localtime(agora)
        meses = (b.tm_year - a.tm_year) * 12 + b.tm_mon - a.tm_mon
        if meses < 1 or b.tm_mday != min(a.tm_mday, calendar.monthrange(b.tm_year, b.tm_mon)[1]):
            return 0
        return meses if meses < 12 or meses % 12 == 0 else 0

    @staticmethod
    def idade_texto(meses):
        if meses < 12:
            return tr("1 mês") if meses == 1 else tr("%d meses") % meses
        return tr("1 ano") if meses == 12 else tr("%d anos") % (meses // 12)

    def confete(self, x, y, n=12):
        for _ in range(n):
            self.efeito(x + random.uniform(-4, 4), y, random.choice("*·'.,"), random.random(),
                        random.uniform(-3, 3), random.uniform(-3, .5), random.uniform(1, 2))

    def _aniversarios(self):
        hoje = self.hoje()
        if self.festa_aquario != hoje and (m := self.completa_hoje(self.instalado)) and m % 12 == 0:
            self.festa_aquario = hoje
            self.avisos = []
            self.avisar(tr("O aquário faz %s!") % self.idade_texto(m))
            for linha in self.resumo():
                self.avisar(linha)
            for k in range(6):
                self.confete(LARGURA * (k + .5) / 6, 3 + self.nivel)
            self.salvar()
        if self.bolo or self.noite:
            return
        for p in self.peixes:
            if p.festa != hoje and (m := self.completa_hoje(p.nasceu)):
                p.festa = hoje
                self.bolo = {"peixe": p, "x": limitar(p.x, 6, LARGURA - 6), "fim": self.t + 40}
                p.humor = min(100, p.humor + 10)
                self.contas["festas"] += 1
                self.avisar(tr("%s faz %s!") % (p.nome, self.idade_texto(m)))
                self.lembrar(p, tr("fez %s") % self.idade_texto(m))
                self.confete(p.x, p.y - 1)
                self.salvar()
                return

    def resumo(self):
        """Resumo do aquario ate aqui: filhotes, visitantes e melhores amigos."""
        linhas = [tr("Desde %s: %d filhotes, %d de %d visitantes vistos")
                  % (time.strftime("%d/%m/%Y", time.localtime(self.instalado)), self.contas["filhotes"],
                     len(self.vistos), len(VISITANTES))]
        vistos = set()
        for p in self.peixes:
            q = self.melhor_amigo(p)
            if q and (q.id, p.id) not in vistos:
                vistos.add((p.id, q.id))
                linhas.append(tr("%s e %s: melhores amigos") % (p.nome, q.nome))
        return linhas[:6]

    def mostrar_resumo(self):
        self.avisos = []
        for linha in self.resumo():
            self.avisar(linha)

    def _festejar(self, dt):
        b = self.bolo
        if not b:
            return
        if self.t > b["fim"] or b["peixe"] not in self.peixes:
            self.bolo = None
        elif random.random() < dt * 1.5:
            self.confete(b["x"], CHAO - 3, 3)

    def pascoa_agora(self):
        """Da quinta-feira santa ate a segunda depois da Pascoa."""
        d = time.localtime()
        p = time.mktime((*pascoa(d.tm_year), 12, 0, 0, 0, 0, -1))
        hoje = time.mktime((d.tm_year, d.tm_mon, d.tm_mday, 12, 0, 0, 0, 0, -1))
        return -3 <= round((hoje - p) / 86400) <= 1

    def lugares_ovinhos(self):
        """Os 5 ovinhos do ano, escondidos no fundo (sempre nos mesmos lugares no mesmo ano)."""
        ano = time.localtime().tm_year
        if self.ovinhos["ano"] != ano:
            self.ovinhos = {"ano": ano, "achados": []}
        rnd = random.Random(ano)
        return [(rnd.uniform(.05, .95) * (LARGURA - 4) + 2, rnd.random()) for _ in range(5)]

    def pegar_ovinho(self, x, y):
        if not self.pascoa_agora() or abs(y - (CHAO - .45)) > 1.4:
            return False
        for i, (ox, _) in enumerate(self.lugares_ovinhos()):
            if i not in self.ovinhos["achados"] and abs(x - ox) < 1.6:
                self.ovinhos["achados"].append(i)
                self.contas["ovinhos"] += 1
                self.confete(ox, CHAO - 1, 6)
                if len(self.ovinhos["achados"]) == 5:
                    self.avisar(tr("Achou todos os ovinhos!"))
                    self.ganhar(13)
                else:
                    self.ganhar(3)
                self.salvar()
                return True
        return False

    # -- truques: so os mansos aprendem
    def ensinavel(self, p):
        return (p.confianca >= 65 and not p.dormindo and not p.preso and not p.voo and p.acordando <= 0
                and p.especie != "medusa" and not (self.corrida and p.id in self.corrida["raia"]))

    def truque(self, p, tipo, ensinado=True):
        """Comeca o truque. Ensinado pelo mouse conta para aprender; sozinho, so os ja aprendidos."""
        if p.truque or not self.ensinavel(p):
            if ensinado and p.confianca < 65 and not p.dormindo:
                self.emote(p, "?", .6)        # ainda nao confia o bastante para aprender
            return False
        meio, lado = p.meio(self.terminal), p.lado if abs(p.lado) > .3 else 1
        alcance = 4 if tipo == "volta" else 6
        if not meio + 1 < p.x + math.copysign(alcance, lado) < LARGURA - meio - 1:
            lado = -lado                      # sem espaco na frente: vira para o outro lado
        p.truque = [tipo, self.t, p.x, p.y, math.copysign(1, lado)]
        if ensinado:
            n = p.truques.get(tipo, 0)
            p.truques[tipo] = min(VEZES_TRUQUE, n + 1)
            self.confiar(p, 1)
            if n + 1 == VEZES_TRUQUE:
                self.contas["truques"] += 1
                self.avisar(tr("%s aprendeu a %s!") % (p.nome, tr(TRUQUES[tipo][0])))
                self.lembrar(p, tr("aprendeu a %s") % tr(TRUQUES[tipo][0]))
                self.salvar()
        return True

    def fazer_truque(self, p, dt):
        tipo, t0, x0, y0, lado = p.truque
        k = (self.t - t0) / TRUQUES[tipo][1]
        meio, alto = p.meio(self.terminal), p.alto(self.terminal)
        if k >= 1:
            p.truque = None
            p.humor = min(100, p.humor + 2)
            return
        if tipo == "volta":                   # um looping: para frente, para cima e de volta
            a = 2 * math.pi * k
            x, y = x0 + lado * 3.5 * math.sin(a), y0 - 1.7 * (1 - math.cos(a))
        else:                                 # salto em arco, ate perto da superficie
            x, y = x0 + lado * 6 * k, y0 - 4.5 * math.sin(math.pi * k)
        x = limitar(x, meio + .4, LARGURA - meio - .4)
        topo = 1.6 + self.nivel + .9 * alto
        if y < topo:
            if tipo == "salto" and p.y >= topo:
                self.respingo(x, topo - .4)
            y = topo
        y = min(y, CHAO - .2 - alto)
        p.vx, p.vy = (x - p.x) / max(dt, 1e-3), (y - p.y) / max(dt, 1e-3)
        p.x, p.y = x, y
        if abs(p.vx) > .5:
            p.virando = math.copysign(1, p.vx)
        p.lado += limitar(p.virando - p.lado, -10 * dt, 10 * dt)
        p.fase_nado += dt * 7
        self._rastrear(p)

    def circulo_do_mouse(self):
        """O mouse desenhou um circulo nos ultimos 2 s? Devolve o centro (ou None)."""
        pts = [(x, y * 2) for _, x, y in self.caminho]
        if len(pts) < 12:
            return None
        cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
        raios = [math.hypot(x - cx, y - cy) for x, y in pts]
        r = sum(raios) / len(raios)
        if not 2.5 <= r <= 16 or max(raios) > r * 1.8 or min(raios) < r * .35:
            return None
        giro, ant = 0.0, None
        for x, y in pts:
            a = math.atan2(y - cy, x - cx)
            if ant is not None:
                giro += (a - ant + math.pi) % (2 * math.pi) - math.pi
            ant = a
        return (cx, cy / 2, r) if abs(giro) > 1.8 * math.pi else None

    def _ver_truques(self):
        c = self.circulo_do_mouse()
        if c:
            self.caminho = []
            cx, cy, r = c
            perto = [q for q in self.peixes if math.hypot(q.x - cx, (q.y - cy) * 2) < r + 10]
            alvo = min(perto, key=lambda q: math.hypot(q.x - cx, (q.y - cy) * 2), default=None)
            if alvo:
                self.truque(alvo, "volta")

    def por_id(self, i):
        return next((q for q in self.peixes if q.id == i), None)

    def melhor_amigo(self, p):
        ids = {q.id for q in self.peixes if q is not p}
        k = max((k for k in p.amigos if k in ids), key=p.amigos.get, default=None)
        return self.por_id(k) if k and p.amigos[k] >= self.AMIGO else None

    def territorio_de(self, p):
        return next((k for k, i in self.territorios.items() if i == p.id), None)

    def relacoes(self):
        """Uma vez por segundo: amizades crescem, encontros, territorio e o que cada um vai fazer."""
        t, acordados = self.t, [p for p in self.peixes if not p.dormindo and not p.preso]
        for p in acordados:                   # amizade sem convivio esfria devagar
            for k in list(p.amigos):
                p.amigos[k] = max(0.0, p.amigos[k] - .02)
        for i, p in enumerate(acordados):
            for q in acordados[i + 1:]:
                perto = abs(p.x - q.x) < 8 and abs(p.y - q.y) < 3
                if perto:                     # tempo juntos vira amizade: ~2,5 min perto ja e amigo
                    for a, b in ((p, q), (q, p)):
                        antes = a.amigos.get(b.id, 0)
                        a.amigos[b.id] = min(100.0, antes + .2)
                        if antes < self.AMIGO <= a.amigos[b.id]:
                            self.lembrar(a, tr("ficou amigo de %s") % b.nome)
                if p.amigos.get(q.id, 0) >= self.AMIGO:
                    par = tuple(sorted((p.id, q.id)))
                    if perto:
                        if t - self.encontros.get(par, t) > 90:     # ficaram um bom tempo longe: festa
                            self.emote(p, "^-^", .15)
                            self.emote(q, "^-^", .15)
                        self.encontros[par] = t
                    else:
                        self.encontros.setdefault(par, t)
        # especies novas: quando fazem o que so elas fazem
        espelho = self.enfeites.get("espelho", {}).get("visivel") and self.x_enfeite("espelho")
        for p in acordados:
            if p.especie == "celacanto" and t > p.de_ponta + 30 and random.random() < 1 / 200:
                p.de_ponta = t + random.uniform(8, 15)
            if (p.especie == "voador" and not self.visita and t > p.salto + 40 and not p.voo
                    and random.random() < 1 / 60):
                p.salto = t + 4
            if espelho and abs(p.x - espelho) < 8 and p.y > CHAO - 6 and t > p.espelho + 25 and random.random() < .15:
                p.espelho = t + 5             # para e se olha no espelho
                if p.especie == "betta":      # o betta briga com o reflexo
                    p.briga = t + 5
                    self.emote(p, ">:(", .0, sempre=True)
        # territorio: cada enfeite pode ter um dono (nunca o timido); o betta sempre quer um
        visiveis = [k for k, e in self.enfeites.items() if e.get("visivel") and k in ENFEITES]
        ids = {p.id for p in self.peixes}
        self.territorios = {k: i for k, i in self.territorios.items() if k in visiveis and i in ids}
        for k in visiveis:
            if k not in self.territorios and random.random() < .02:
                livres = [p for p in self.peixes if p.jeito != "timido" and p.especie not in ("medusa", "cascudo")
                          and not self.territorio_de(p) and not (k == "navio" and p.especie == "moreia")]
                bettas = [p for p in livres if p.especie == "betta"]
                if livres:
                    self.territorios[k] = random.choice(bettas or livres).id
        for k, i in self.territorios.items():
            dono = self.por_id(i)
            if not dono or dono.dormindo or dono.preso or t < dono.calma:
                continue
            ex = self.x_enfeite(k)
            for q in acordados:
                if (q is not dono and not (k == "navio" and q.especie == "moreia")   # a moreia mora la
                        and (dono.especie == "betta" or dono.amigos.get(q.id, 0) < self.AMIGO)
                        and abs(q.x - ex) < 5
                        and q.y > CHAO - 7 and abs(dono.x - ex) < 22):
                    dono.persegue, dono.calma = (q.id, t + 1.6), t + 25
                    self.emote(dono, ">:(", .0, sempre=True)
                    break
        # o que cada um faz quando esta livre
        for p in acordados:
            if p.com and t > p.com[1]:
                p.com = None
            momento = self.momento()
            if (momento == "tarde" and p.soneca_dia != int(time.time() // 86400) and not p.preso
                    and p.especie not in ("medusa",) and random.random() < (1 / 300 if p.jeito == "preguicoso"
                                                                             else 1 / 1500)):
                p.soneca_dia = int(time.time() // 86400)   # um cochilo por tarde, no maximo
                p.sono, p.soneca = .01, t + random.uniform(120, 300)
                self.escolher_cama(p)
                continue
            ocupado = p.com or t < p.segue_pais or t < p.ronda_ovo or t < p.patrulha or t < p.explora[1]
            if ocupado or random.random() > .06:
                continue
            amigo = self.melhor_amigo(p)
            pais = [q for q in (self.por_id(x) for x in p.pais_id) if q and not q.dormindo]
            sorte = random.random()
            if pais and p.fase <= 1 and sorte < .6:         # filhote vai atras de pai ou mae
                p.segue_pais = t + random.uniform(10, 25)
            elif self.ovo and p.id in self.ovo.get("pais_id", []) and sorte < .5:
                p.ronda_ovo = t + random.uniform(8, 16)
            elif self.territorio_de(p) and sorte < .3:
                p.patrulha = t + random.uniform(8, 15)
            elif amigo and not amigo.dormindo and sorte < .65:
                p.com = (amigo.id, t + random.uniform(8, 20))
            elif momento == "manha" and sorte < .85:          # de manha: explorar os cantinhos
                lugares = [a[0] for a in self.alguns_algas()] + [
                    self.x_enfeite(k) for k, e in self.enfeites.items() if e.get("visivel") and k in ENFEITES]
                if lugares:
                    p.explora = (random.choice(lugares) + random.uniform(-2, 2), t + random.uniform(6, 12))

    def social(self, p, meio):
        """Para onde a vida social leva este peixe agora (ou None)."""
        t = self.t
        if t < p.espelho:                     # se olhando no espelho (o betta, brigando com ele)
            mx = self.x_enfeite("espelho") if self.enfeites.get("espelho", {}).get("visivel") else None
            if mx is not None:
                lado = math.copysign(1, p.x - mx) or 1
                if t < p.briga:
                    p.inflado = .3
                    return (mx + lado * (meio + 1 + 3 * abs(math.sin(t * 4))), CHAO - 2.2), 9.0
                return (mx + lado * (meio + 2.5), CHAO - 2.2), 2.0
        v = self.visita
        if v and v["tipo"] in ("migracao", "sardinhas") and abs(v["x"] - p.x) < 30:
            return (p.x - math.copysign(.3, v["x"] - p.x), p.y), .6   # para e fica olhando o cardume passar
        espera = self.esperando_comida()
        if espera is not None and p.especie not in ("cascudo",):   # sabem que a comida vem ai
            i = self.peixes.index(p)
            if random.random() < .0015:
                self.emote(p, ":o", .1)
            return (espera + (i % 5 - 2) * 3 + math.sin(t + i) * 1.2, 2.2 + (i // 5) * 1.6), 4.0
        for campo in ("persegue", "ciume"):
            v = getattr(p, campo)
            if v and t < v[1]:
                q = self.por_id(v[0])
                if q:
                    if campo == "persegue" and p.especie == "betta":
                        p.inflado = .3                # abre as nadadeiras antes de atacar
                    if campo == "persegue":           # corre atras; o intruso leva um susto e foge
                        if abs(q.x - p.x) < meio + q.meio(self.terminal) + 1 and abs(q.y - p.y) < 2:
                            q.vx += math.copysign(10, q.x - p.x)
                            p.persegue = None
                        return (q.x, q.y), 11.0
                    lado = math.copysign(1, p.x - q.x) or 1
                    return (q.x + lado * (meio + q.meio(self.terminal) + .6), q.y - .3), 7.0
            elif v:
                setattr(p, campo, None)
        if t < p.segue_pais:
            pai = next((q for q in (self.por_id(x) for x in p.pais_id) if q and not q.dormindo), None)
            if pai:
                return (pai.x - pai.lado * (pai.meio(self.terminal) + meio + .8), pai.y + .8), 5.5
        if t < p.ronda_ovo and self.ovo:
            ox = 1 + self.ovo["x"] * (LARGURA - 2)
            return (ox + math.sin(t * .6 + p.matiz * 6) * 5, CHAO - 2.2 - p.alto(self.terminal)), 2.6
        if p.com:
            q = self.por_id(p.com[0])
            if q and not q.dormindo:          # lado a lado com o amigo
                return (q.x - q.lado * .4, q.y + (1.1 if p.id < q.id else -1.1)), 6.0
            p.com = None
        if t < p.explora[1]:                  # fucando perto da alga ou do enfeite
            return (p.explora[0] + math.sin(t * 1.3 + p.matiz * 9) * 1.5,
                    CHAO - 1.6 - p.alto(self.terminal) * .5 + math.sin(t * .9) * .6), 3.0
        k = self.territorio_de(p)
        if k and t < p.patrulha:
            ex = self.x_enfeite(k)
            return (ex + math.sin(t * .35 + p.matiz * 6) * 6, CHAO - 3 - p.alto(self.terminal)), 2.8
        return None

    # -- o mouse
    def confiar(self, p, quanto):
        p.confianca = limitar(p.confianca + quanto, 0, 100)

    def ler_mouse(self, dt):
        """Velocidade do cursor, tempo parado e sacudidas (vai e volta rapido)."""
        c = self.cursor
        if not c or not self.cursor_ant or dt <= 0:
            self.cursor_ant, self.cursor_vel, self.parado = c, 0.0, 0.0
            self.rastro, self.caminho = [], []
            return
        dx, dy = c[0] - self.cursor_ant[0], c[1] - self.cursor_ant[1]
        self.cursor_ant = c
        self.cursor_vel += (math.hypot(dx, dy * 2) / dt - self.cursor_vel) * min(1, dt * 8)
        self.parado = self.parado + dt if self.cursor_vel < 1.5 else 0.0
        self.rastro = [x for x in self.rastro if self.t - x[0] < .7] + [(self.t, dx, dy)]
        trocas = sum(1 for a, b in zip(self.rastro, self.rastro[1:]) if a[1] * b[1] < 0 and abs(b[1]) > .4)
        andou = sum(abs(x[1]) for x in self.rastro)
        vertical = sum(abs(x[2]) * 2 for x in self.rastro)
        if trocas >= 3 and andou > 25 and vertical < andou * .6 and self.t > self.espanto:
            self.sacudiu(c)                   # vai e volta na horizontal (um circulo nao conta)
        elif math.hypot(dx, dy) > 0:
            self.caminho = [x for x in self.caminho if self.t - x[0] < 2.0] + [(self.t, c[0], c[1])]

    def sacudiu(self, c):
        self.espanto, self.rastro = self.t + 4, []
        for p in self.peixes:
            if p.dormindo or p.preso or abs(p.x - c[0]) > 30:
                continue
            p.vx += math.copysign(8, p.x - c[0])
            p.vy += random.uniform(-2, 2)
            self.confiar(p, -3)
            self.emote(p, "!!", .0)

    def com_mouse(self, p, meio):
        """Para onde o mouse leva este peixe (ou None): depende da confianca nele."""
        c = self.cursor
        if not c or p.especie == "medusa" or p.dormindo or self.noite:
            return None
        lado = math.copysign(1, p.x - c[0]) or 1
        if self.t < self.espanto and p.jeito == "timido" and (esc := self.esconderijo(p)):
            return esc, 10.0                  # o timido corre para o esconderijo
        if self.t < self.espanto:             # sacudiu: todo mundo longe
            return (limitar(c[0] + lado * 25, meio, LARGURA - meio), p.y + random.uniform(-.5, .5)), 9.0
        perto = abs(p.x - c[0]) < 16 and abs(p.y - c[1]) < 6
        if p.confianca < 30:                  # arisco: so quer distancia
            return ((p.x + lado * 12, CHAO - 2.5), 6.0) if perto else None
        i = self.peixes.index(p)
        if self.parado > .8 and p.humor > 20:  # parado: os mansos chegam bem perto, aos poucos
            dist = meio + (1.3 if p.confianca >= 65 else 4.5)
            return (c[0] + math.cos(i * 2.4 + self.t * .4) * dist,
                    c[1] + math.sin(i * 2.4 + self.t * .6) * 2), (4.5 if p.confianca >= 65 else 3.5)
        if 1.5 <= self.cursor_vel < 25 and (p.jeito == "curioso" or p.confianca >= 65):
            return (c[0] + lado * (meio + 6), c[1] + (i % 3 - 1) * 1.5), 5.0   # seguem de longe, do seu lado
        return None

    # -- moedas do dia a dia: visita diaria, gorjeta, missoes, moedas afundando
    @staticmethod
    def hoje():
        return time.localtime().tm_yday + 400 * time.localtime().tm_year

    def cuidar_do_dia(self):
        d, hoje = self.diario, self.hoje()
        if d["dia"] != hoje:                  # dia novo: visita diaria e missoes novas
            ontem = time.localtime(time.time() - 86400)
            d["seq"] = d["seq"] + 1 if d["dia"] == ontem.tm_yday + 400 * ontem.tm_year else 1
            d.update(dia=hoje, gorjeta=0, alimentou=0, carinhos=[], feitos=[], bonus=False)
            d["missoes"] = self.sortear_missoes()
            bonus = min(15, 5 + round((d["seq"] - 1) * 10 / 6))
            self.moedas += bonus
            self.avisar(tr("Visita diária: +%d moedas") % bonus if d["seq"] == 1
                        else tr("Visita diária: +%d moedas (%d dias seguidos)") % (bonus, d["seq"]))
            self.salvar()
        for m in d["missoes"]:
            if not m[2] and self.missao_feita(m[0], m[1]):
                m[2] = True
                texto, valor = MISSOES[m[0]]
                self.moedas += valor
                self.avisar(tr("Missão: %s +%d") % (tr(texto), valor))
                self.salvar()
        if d["missoes"] and not d["bonus"] and all(m[2] for m in d["missoes"]):
            d["bonus"] = True
            self.moedas += BONUS_MISSOES
            self.avisar(tr("Missões do dia completas! +%d") % BONUS_MISSOES)
            self.festa(LARGURA / 2, CHAO / 2)
            self.salvar()

    def contador_missao(self, k):
        """Numero que a missao acompanha (comparado com o valor de quando foi sorteada)."""
        c = self.contas
        return {"camarao": c["camaroes"], "limpar": c["limpezas"], "podar": c["podas"],
                "foco": c["focos"]}.get(k, 0)

    def sortear_missoes(self):
        possiveis = [k for k in MISSOES
                     if not (k == "carinho_todos" and len(self.peixes) < 2)
                     and not (k == "horario" and not self.horarios_comida())
                     and not (k == "podar" and self.config["algas"] == "nenhuma")
                     and not (k in ("carinho_todos", "passeio") and not self.peixes)]
        return [[k, self.contador_missao(k), False] for k in random.sample(possiveis, min(3, len(possiveis)))]

    def missao_feita(self, k, base):
        d = self.diario
        if k == "carinho_todos":
            return bool(self.peixes) and {p.id for p in self.peixes} <= set(d["carinhos"])
        if k == "alimentar3":
            return d["alimentou"] >= 3
        if k in ("horario", "moeda", "passeio"):
            return k in d["feitos"]
        return self.contador_missao(k) > base

    def marcar_feito(self, k):
        if k not in self.diario["feitos"]:
            self.diario["feitos"].append(k)

    def gorjeta(self, dt):
        """A cada hora com o aquario aberto, cada peixe feliz deixa uma moeda."""
        d = self.diario
        d["aberto"] += dt
        if d["aberto"] < 3600:
            return
        d["aberto"] -= 3600
        n = min(sum(p.humor > 70 for p in self.peixes), TETO_GORJETA - d["gorjeta"])
        if n > 0:
            d["gorjeta"] += n
            self.moedas += n
            self.avisar(tr("Gorjeta dos peixes felizes: +%d") % n)

    def achar_tesouro(self):
        k = random.choice([k for k in TESOUROS if k != "perola"])
        nome, valor, desenho = TESOUROS[k]
        self.tesouros[k] = self.tesouros.get(k, 0) + 1
        x = random.uniform(4, LARGURA - 4)
        for _ in range(8):
            self.efeito(x, CHAO - 1, random.choice("*+·"), .14, random.uniform(-3, 3), random.uniform(-3, 0), 1.0)
        self.efeito(x, CHAO - 1.2, desenho, .13, 0, -1.2, 2.5)
        self.moedas += valor
        self.avisar(tr("Achou: %s! +%d moedas") % (tr(nome), valor))

    def soltar_moeda(self, x, y=None):
        if len(self.moedas_agua) < 4:
            self.moedas_agua.append([x, .6 + self.nivel if y is None else y, 0.0])

    def pegar_moeda(self, x, y):
        for m in self.moedas_agua:
            if abs(m[0] - x) < 1.8 and abs(m[1] - y) < 1.3:
                self.moedas_agua.remove(m)
                self.ganhar(3)
                self.marcar_feito("moeda")
                for _ in range(5):
                    self.efeito(m[0], m[1], random.choice("*·+"), .13, random.uniform(-2, 2), random.uniform(-2, .5), .7)
                return True
        return False

    def mover_moedas(self, dt):
        for m in list(self.moedas_agua):
            if m[1] < CHAO - .5:
                m[1] += dt * .55
                m[0] += math.sin(self.t * 1.7 + m[1]) * dt * .3
            else:                             # no fundo, fica um pouco e some
                m[2] += dt
                if m[2] > 8:
                    self.moedas_agua.remove(m)

    # -- rotina: horario de comida aprendido e momentos do dia
    def horarios_comida(self):
        """Horarios em que voce costuma alimentar: 3 dias diferentes na mesma meia hora."""
        achados = []
        for m, _, _ in sorted(self.refeicoes):
            dias = {d for mm, _, d in self.refeicoes if abs(mm - m) <= 15}
            if len(dias) >= 3 and all(abs(m - a) > 45 for a in achados):
                achados.append(sorted(mm for mm, _, d in self.refeicoes if abs(mm - m) <= 15)[len(dias) // 2])
        return achados

    def esperando_comida(self):
        """Faltam ate 10 min para um horario de comida? Devolve onde esperar (x) ou None."""
        if self.comida:
            return None
        h = time.localtime()
        agora = h.tm_hour * 60 + h.tm_min
        for m in self.horarios_comida():
            if 0 <= (m - agora) % 1440 <= 10:
                if self.tem("comedouro"):
                    return self.x_comedouro()
                xs = [x for mm, x, _ in self.refeicoes if abs(mm - m) <= 15]
                return sum(xs) / len(xs) * LARGURA
        return None

    def momento(self):
        h = time.localtime().tm_hour
        return ("manha" if HORA_ACORDAR <= h < 11 else "tarde" if 13 <= h < 16
                else "noitinha" if 19 <= h < HORA_DORMIR else "")

    def emote(self, p, txt, h, sempre=False):
        """Carinha em ASCII sobre o peixe: no maximo uma por peixe a cada 3 s e tres no aquario."""
        if not sempre and (self.t - p.ult_som < 3 or sum(len(e[2]) > 1 for e in self.efeitos) >= 3):
            return
        p.ult_som = self.t
        self.efeito(p.x, p.y - p.alto(self.terminal) - .8, txt, h, 0, -.9, 1.4)

    def olho_acordando(self, p):
        a = p.acordando                       # fechado, entreaberto, pisca, arregalado, pisca, aberto
        return ("-" if a > 1.25 else "." if a > .95 else "-" if a > .82 else "o" if a > .55
                else "-" if a > .45 else "o")

    def carinho(self, p=None):
        p = p or min(self.peixes, key=lambda q: q.humor)
        self.acordar(p)
        if p.id not in self.diario["carinhos"]:
            self.diario["carinhos"].append(p.id)
        self.confiar(p, 6)
        p.ult_carinho = time.time()
        amigo = self.melhor_amigo(p)          # o melhor amigo vem querer carinho tambem
        if amigo and not amigo.dormindo and not amigo.preso:
            amigo.ciume = (p.id, self.t + 4)
            self.emote(amigo, ":/", .58)
        p.humor = min(100, p.humor + 6)
        p.vy -= 1.2
        self.contas["carinhos"] += 1
        p.inflado = 2.5 if p.especie == "baiacu" else 0.0
        self.efeito(p.x, p.y - 1.2 * p.tam, "<3", .95)

    def limpar(self):
        if self.esponja is None and self.sujeira >= 5:
            self.esponja = 0.0

    def podar(self):
        if self.mato < 5:
            return
        for x, alt, _, sorteio, raro in self.alguns_algas():
            h = self.cor_alga(self.tipo_alga(sorteio), sorteio)
            if x < LARGURA - 1:
                topo = CHAO - self.altura_alga(alt)
                for _ in range(2):
                    self.efeito(x, topo + random.random(), random.choice("(){}"), h,
                                random.uniform(-1.5, 1.5), random.uniform(.6, 1.6), 2.2)
        self.contas["podas"] += 1
        self.ganhar(3 if self.mato >= 40 else 0)
        self.mato = 0.0
        self.salvar()

    def alguns_algas(self):
        """As algas que aparecem com a densidade escolhida."""
        limite = DENSIDADES[self.config["algas"]][1]
        return [a for a in self.algas if a[4] < limite]

    def tipo_alga(self, sorteio):
        tipos = self.config["tipos_alga"]
        return tipos[sorteio % len(tipos)]

    def cor_alga(self, tipo, sorteio):
        if self.config["agua"] == "doce":
            cores = {"fita": (.25, .30, .33), "arbusto": (.20, .28, .16), "folha": (.22, .27)}
        else:                                 # no mar, os arbustos viram corais
            cores = {"fita": (.30, .36, .42, .46), "arbusto": (.97, .04, .88, .08), "folha": (.24, .30)}
        c = cores[tipo]
        return c[sorteio // 3 % len(c)]

    def altura_alga(self, alt):
        cresceu = 1 + self.mato / 100
        return max(2, min(int(CHAO - 4), round(alt * limitar(CHAO / 16, .4, 1.8) * cresceu)))

    def redimensionar(self, p, delta):
        p.ajuste = round(limitar(p.ajuste + delta, .6, 1.6), 2)
        self.salvar()

    # -- moedas e compras
    def ganhar(self, n):
        if n:
            self.moedas += n
            self.avisar(tr("+%d moedas") % n)

    def gastar(self, n):
        if self.moedas < n:
            self.avisar(tr("Faltam %d moedas") % (n - self.moedas))
            return False
        self.moedas -= n
        return True

    def vagas(self):
        return MAX_PEIXES - len(self.peixes) - bool(self.ovo)

    def comprar_peixe(self, especie="comum", matiz=None, corpo=None, nome=None, tom=None, matiz2=None):
        """Sem matiz/corpo/nome e a "Surpresa"; com eles, o peixe escolhido na janelinha."""
        if self.vagas() <= 0 or not self.gastar(ESPECIES[especie][1]):
            return None
        if matiz is None:                     # escolhe a cor mais distante das que ja existem
            matiz = max((random.random() for _ in range(30)), key=lambda h: min(
                (min(abs(h - p.matiz), 1 - abs(h - p.matiz)) for p in self.peixes), default=1))
            matiz = {"palhaco": .05, "cascudo": .09}.get(especie, matiz)
        d = {"nome": (nome or "").strip()[:14] or self._nome_livre(), "matiz": matiz, "especie": especie,
             "tom": tom, "matiz2": matiz2}
        if corpo in CORPOS:
            d["corpo"] = corpo
        return self._chegar(Peixe(d), "loja")

    def _nome_livre(self):
        usados = {p.nome for p in self.peixes}
        return random.choice([n for n in NOMES if n not in usados] or NOMES)

    def registrar(self, p, origem, pais=()):
        if p.id in self.historico:
            return
        g = [self.historico[x]["geracao"] for x in pais if x in self.historico]
        self.historico[p.id] = {"nome": p.nome, "especie": p.especie, "matiz": p.matiz, "pais": list(pais),
                                "geracao": max(g) + 1 if g else 1, "lendario": p.lendario,
                                "origem": origem, "saiu": False}

    def lembrar(self, p, texto):
        """Momento marcante do peixe, para o cartao: guarda o primeiro e os mais recentes."""
        p.momentos = (p.momentos[:1] + p.momentos[1:][-8:] + [[time.time(), texto]])[-10:]

    def _chegar(self, p, origem="loja", pais=()):
        self.registrar(p, origem, pais)
        self.lembrar(p, {"loja": tr("chegou da loja"), "ovo": tr("nasceu no aquário"),
                         "amigo": tr("chegou de presente")}.get(origem, tr("chegou ao aquário")))
        self.peixes.append(p)
        self.salvar()
        return p

    def especies_vistas(self):
        return {h["especie"] for h in self.historico.values()}

    def receber_peixe(self, texto):
        """Cola o codigo de um amigo. Devolve o peixe, ou um texto dizendo o problema."""
        d = ler_codigo_peixe(texto)
        if not d:
            return tr("Código inválido. Confira se copiou tudo.")
        if self.vagas() <= 0:
            return tr("O aquário está cheio.")
        p = Peixe({k: d.get(k) for k in ("nome", "especie", "jeito", "matiz", "corpo", "lendario", "tom", "matiz2")})
        p.saciedade, p.y = 70.0, 2.5            # chega como alevino, bem alimentado
        self.contas["presentes"] += 1
        self.festa(p.x, p.y)
        self.avisar(tr("%s chegou de presente!") % p.nome)
        return self._chegar(p, "amigo")

    def soltar(self, p):
        if len(self.peixes) > 1 and p in self.peixes:
            self.peixes.remove(p)
            if p.id in self.historico:
                self.historico[p.id]["saiu"] = True
            self.avisar(tr("%s voltou para o mar") % p.nome)
            self.salvar()

    def comprar_tema(self, t):
        if t in self.temas or self.gastar(TEMAS[t][1]):
            self.temas.add(t)
            self.config["tema"] = t
            usar_tema(t)
            self.salvar()
            return True
        return False

    def comprar_enfeite(self, e):
        if e in self.enfeites or not self.gastar(ENFEITES[e][1]):
            return False
        self.enfeites[e] = {"x": .5, "visivel": True}
        self.salvar()
        return True

    def jogar_isca(self):
        if self.visita or self.prox_visita < 6 or not self.gastar(PRECO_ISCA):
            return
        self.prox_visita = 5.0
        self.avisar(tr("Algo se aproxima..."))
        self.salvar()

    # -- filhotes
    def casal(self):
        """Dois adultos bem alimentados e de bom humor, se houver vaga."""
        bons = [p for p in self.peixes if p.fase >= 3 and p.saciedade >= 50 and p.humor >= 60]
        return random.sample(bons, 2) if len(bons) >= 2 and not self.ovo and self.vagas() > 0 else None

    def formar_casal(self):
        par = self.casal()
        if par and self.gastar(PRECO_CASAL):
            self.botar_ovo(*par)

    def botar_ovo(self, a, b):
        # caminho mais curto entre as duas cores, com uma pequena mutacao
        dif = (b.matiz - a.matiz + .5) % 1 - .5
        puxou = random.choice((a, b))         # especie e corpo vem do mesmo pai
        chance = .25 if a.lendario or b.lendario else .05
        self.ovo = {"x": random.uniform(.15, .85), "nasce": time.time() + HORAS_CHOCAR * 3600,
                    "matiz": (a.matiz + dif * random.uniform(.2, .8) + random.gauss(0, .03)) % 1,
                    "corpo": puxou.corpo, "especie": puxou.especie,
                    "jeito": random.choice((a.jeito, b.jeito)), "lendario": random.random() < chance,
                    "tom": random.choice((a.tom, b.tom)), "matiz2": random.choice((a.matiz2, b.matiz2)),
                    "pais": tr("%s e %s") % (a.nome, b.nome), "pais_id": [a.id, b.id]}
        self.ultimo_ovo = time.time()
        for p in (a, b):
            self.efeito(p.x, p.y - 1.2 * p.tam, "<3", .95)
        self.avisar(tr("%s botaram um ovo!") % self.ovo["pais"])
        self.salvar()

    def chocar(self):
        o, self.ovo = self.ovo, None
        p = Peixe({"nome": self._nome_livre(), "matiz": o["matiz"], "corpo": o["corpo"],
                   "especie": o.get("especie"), "jeito": o.get("jeito"), "lendario": o["lendario"], "pais": o["pais"],
                   "pais_id": o.get("pais_id", []), "tom": o.get("tom"), "matiz2": o.get("matiz2")})
        p.x, p.y = 1 + o["x"] * (LARGURA - 2), CHAO - 1.2
        self.contas["filhotes"] += 1
        self.contas["lendarios"] += p.lendario
        self.festa(p.x, p.y)
        self.avisar(tr("Nasceu %s%s!") % (p.nome, tr(", um peixe lendário") if p.lendario else ""))
        for pai in map(self.por_id, o.get("pais_id", [])):
            if pai:
                self.lembrar(pai, tr("teve um filhote: %s") % p.nome)
        self.ganhar(10)
        return self._chegar(p, "ovo", o.get("pais_id", []))

    # -- foco (pomodoro)
    def iniciar_foco(self, minutos):
        self.sessao = {"tipo": "foco", "min": minutos, "fim": time.time() + minutos * 60}

    def _sessao(self):
        s = self.sessao
        if not s or time.time() < s["fim"]:
            return
        self.sino = True
        if s["tipo"] == "foco":
            pausa = 10 if s["min"] >= 50 else 5
            self.sessao = {"tipo": "pausa", "min": pausa, "fim": time.time() + pausa * 60}
            self.contas["focos"] += 1
            self.badalar()
            self.avisar(tr("Foco concluído! Hora da pausa"))
            self.ganhar(s["min"])
            self.salvar()
        else:
            self.sessao = None
            self.avisar(tr("Fim da pausa"))

    def linhas_relogio(self):
        linhas = []
        if self.sessao:
            seg = max(0, math.ceil(self.sessao["fim"] - time.time()))
            linhas.append("%s %02d:%02d" % (tr(self.sessao["tipo"]), seg // 60, seg % 60))
        clima = self.clima.atual() if self.config["cidade"] else None
        if clima:
            linhas.append("%d°C  %d%%" % clima[:2])
        return linhas

    # -- tarefas que bastam uma vez por segundo
    def luz(self, agora=None):
        """De .62 (noite) a 1 (dia), mudando aos poucos no nascer e no por do sol."""
        agora = time.time() if agora is None else agora
        sol = self.clima.sol if self.config["cidade"] else None
        d = time.localtime(agora)
        if sol and time.localtime(sol[0]).tm_yday == d.tm_yday:
            nascer, por = sol
        else:                                 # sem cidade: 6h e 18h30
            meia = time.mktime((d.tm_year, d.tm_mon, d.tm_mday, 0, 0, 0, 0, 0, -1))
            nascer, por = meia + 6 * 3600, meia + 18.5 * 3600
        dia = limitar(min(agora - nascer, por - agora) / 2400 + .5, 0, 1)    # 40 min de transicao
        return .62 + .38 * dia

    def chovendo(self):
        return bool(self.config["cidade"] and self.clima.chuva and self.clima.atual()
                    and self.config["efeitos"]["chuva"])

    def epoca(self):
        if not self.config["efeitos"]["epoca"]:
            return None
        c = self.config["cidade"]
        return epoca(sul=not (c and c["lat"] > 0))

    def _lembrar(self, agora):
        for i, (texto, quando, ligado) in enumerate(self.config["lembretes"]):
            chave = "%s|%s" % (texto, quando)
            ultimo = self.lembrado.setdefault(chave, agora)
            if not ligado:
                self.lembrado[chave] = agora
                continue
            if isinstance(quando, int):
                vencido = agora - ultimo >= quando * 60
            else:
                d = time.localtime(agora)
                ts = time.mktime((d.tm_year, d.tm_mon, d.tm_mday, int(quando[:2]), int(quando[3:]), 0, 0, 0, -1))
                vencido = ultimo < ts <= agora
            if vencido:
                self.lembrado[chave] = agora
                self.mostrar_placa(texto)
                return

    def mostrar_placa(self, texto):
        p = random.choice(self.peixes)
        self.placa = {"texto": texto, "peixe": p, "fim": self.t + 30}
        self.sino = True

    def _a_cada_segundo(self):
        self.relacoes()
        self.cuidar_do_dia()
        self.aceso = self.visivel("farol") and (self.noite or self.luz() < .8)
        self._estruturas_por_segundo()
        self._aniversarios()
        self._ver_truques()
        for p in self.peixes:                 # os aprendidos fazem sozinhos de vez em quando
            feitos = [k for k, n in p.truques.items() if n >= VEZES_TRUQUE]
            if feitos and p.humor > 60 and random.random() < 1 / 150:
                self.truque(p, random.choice(feitos), ensinado=False)
        if (not self.plancton and self.plancton_dia != self.hoje() and not self.noite and self.luz() < .8
                and random.random() < 1 / 600 and self.plancton_hoje()):
            self.soltar_plancton()            # em algumas noites, ~10 min depois de escurecer
        if self.tem("pista") and not self.corrida and not self.noite and random.random() < 1 / 900:
            self.iniciar_corrida()            # de vez em quando correm sozinhos (sem aposta)
        if random.random() < 1 / 1200 and not self.noite:      # ~1 a cada 20 min
            self.soltar_moeda(random.uniform(3, LARGURA - 3))
        agora = time.time()
        for p in self.peixes:                 # dois dias sem carinho: a confianca cai devagar
            if agora - p.ult_carinho > 2 * 86400:
                p.confianca = max(5.0, p.confianca - 2 / 86400)
        self._sessao()
        self._lembrar(time.time())
        agora = time.time()
        if self._refeicao_vencida(self.ult_refeicao, agora):
            self.alimentar(n=min(20, 3 * len(self.peixes)), manual=False)
        self.ult_refeicao = agora
        if self.ovo and agora >= self.ovo["nasce"]:
            self.chocar()
        elif (agora - self.ultimo_ovo > HORAS_ENTRE_OVOS * 3600 and random.random() < 1 / 14400):
            par = self.casal()
            if par:
                self.botar_ovo(*par)
        for k, (nome, _, secreta, teste) in CONQUISTAS.items():
            if k not in self.conquistas and teste(self):
                self.conquistas.append(k)
                self.avisar(tr("Conquista: ") + nome)
                self.ganhar(25 if secreta else 10)
                self.salvar()
        self._receber_cidade()
        self.clima.manter(self.config["cidade"])

    def _receber_cidade(self):
        c, self.clima.achada = self.clima.achada, None
        if c:
            self.config["cidade"] = c
            self.clima.dados, self.clima.proxima = None, 0.0
            self.avisar(tr("Clima de %s, %s") % (c["nome"], c["regiao"]) if c["regiao"] else tr("Clima de ") + c["nome"])
            self.salvar()
        elif c is False:
            self.avisar(tr("Não achei a cidade (há internet?)"))

    def _refeicao_vencida(self, antes, agora):
        """Algum horario passou desde a ultima checagem? Vale tambem para o tempo
        em que o programa ficou fechado, mas rende uma refeicao so."""
        for h in self.config["comida_auto"]:
            for dia in (0, 1):
                d = time.localtime(agora)
                ts = time.mktime((d.tm_year, d.tm_mon, d.tm_mday - dia, int(h[:2]), int(h[3:]), 0, 0, 0, -1))
                if antes < ts <= agora:
                    return True
        return False

    # -- sinais do computador
    def sentir(self, cpu=None, mem=None, ocioso=0.0, online=True):
        """Recebe as leituras da classe Maquina, a cada 2 segundos."""
        self.cpu, self.mem, self.ocioso = cpu, mem, ocioso
        if online != self.online:
            self.online = online
            self.avisar(tr("A internet voltou!") if online else tr("A internet caiu"))

    def susto(self, x, y):
        """Clique perto do aquario: onda na agua e peixes se afastando."""
        if len(self.ondas) < 6:
            self.ondas.append([x, y, 0.0])
        for p in self.peixes:
            dx, dy = p.x - x, (p.y - y) * 2
            d = math.hypot(dx, dy)
            if p.sono > 0:                    # dormindo: so quem esta perto do clique acorda
                if d < 22:
                    self.acordar(p, susto=True)
                continue
            # todos se viram para olhar; o curioso vai ver de perto
            p.olhar = [x, y, 4.0 if p.jeito == "curioso" else 2.0]
            if d < 16 and p.jeito != "curioso":
                f = 16 * (1 - d / 16) * (1.7 if p.jeito == "timido" else 1)
                p.vx += dx / (d or 1) * f
                p.vy += dy / (d or 1) * f * .5
                if p.especie == "baiacu":
                    p.inflado = 2.5

    # -- efeitos na tela
    def efeito(self, x, y, txt, h, vx=0.0, vy=-1.1, vida=1.6):
        if len(self.efeitos) < 300:
            self.efeitos.append([x, y, txt, h, vx, vy, vida, vida])

    def festa(self, x, y):
        for a in range(10):
            self.efeito(x, y, "*", a / 10, math.cos(a * .628) * 7, math.sin(a * .628) * 3.5, 1.2)

    def avisar(self, txt):
        """Recados aparecem um de cada vez, no meio do aquario."""
        if len(self.avisos) < 12:
            self.avisos.append([txt, 3.0])

    def perto(self, x, y, folga=1.0):
        """Peixe sob o ponto (x, y), se houver."""
        for p in reversed(self.peixes):
            if (abs(x - p.x) < p.meio(self.terminal) + folga
                    and abs(y - p.y) < p.alto(self.terminal) + .1 + folga * .5):
                return p
        return None

    # -- um passo da simulacao
    def passo(self, dt):
        dt = min(dt, .1)
        self.t += dt
        self.ler_mouse(dt)
        self.gorjeta(dt)
        self.mover_moedas(dt)
        self.passar_tempo()
        hora = time.localtime().tm_hour
        self.noite = hora >= HORA_DORMIR or hora < HORA_ACORDAR
        self.ativo = self.ativo + dt if self.ocioso < 5 else 0.0
        if time.time() - self.segundo >= 1 or self.segundo > time.time():
            self.segundo = time.time()
            self._a_cada_segundo()
        # tudo muda aos poucos: ninguem acelera nem esquenta de repente
        self.ritmo += ((1.0 if self.ocioso < 4 else 0.0) - self.ritmo) * min(1, dt / 6)
        self.calor += (limitar(((self.cpu or 0) - .6) / .35, 0, 1) - self.calor) * min(1, dt / 3)
        self.ondas = [[x, y, i + dt] for x, y, i in self.ondas if i + dt < 1.1]
        self._visitar(dt)
        self._cardume(dt)
        self._brincar(dt)
        self._mexer_bola(dt)
        self._correr(dt)
        self._moradores(dt)
        self._festejar(dt)
        if self.visivel("fonte"):             # a fonte termal solta bolhas quentes
            self.prox_vapor -= dt
            if self.prox_vapor <= 0:
                self.prox_vapor = random.uniform(.3, .7)
                self.efeito(self.x_enfeite("fonte") + random.uniform(-.8, .8), CHAO - 2, random.choice("°o."),
                            .05, random.uniform(-.3, .3), -random.uniform(1.2, 2), 2.2)
        if self.plancton:
            self._mover_plancton(dt)
        if self.roda():
            self.roda_vel += (1.2 - self.roda_vel) * min(1, dt * .35)
            self.roda_ang += self.roda_vel * dt
        for p in self.peixes:
            self._nadar(p, dt)

        for c in self.comida:
            c["vida"] -= dt
            c["x"], c["y"] = min(c["x"], LARGURA - 1), min(c["y"], CHAO - .6)
            if c["y"] < CHAO - .6:
                c["y"] += 1.1 * dt
                c["x"] = limitar(c["x"] + math.sin(self.t * 2 + c["f"]) * .9 * dt, 1, LARGURA - 1)
        self.comida = [c for c in self.comida if c["vida"] > 0]

        self.prox_bolha -= dt
        if self.prox_bolha <= 0:
            self.prox_bolha = random.uniform(.5, 2.2) / (1 + 5 * (self.cpu or 0) ** 2)
            if not self.config["efeitos"]["bolhas"]:
                pass
            elif random.random() < .5:
                p = random.choice(self.peixes)
                self.bolhas.append([p.x + p.lado * p.meio(self.terminal), p.y - .3, random.random() * 6, .3])
            else:
                self.bolhas.append([LARGURA * random.choice((.27, .54, .74)), CHAO - .5, random.random() * 6, .3])
        for b in self.bolhas:
            b[3] = min(1.0, b[3] + dt * .25)
            b[1] -= (1.3 + b[3] * 1.4) * dt
            b[0] += math.sin(self.t * 3 + b[2]) * .8 * dt
        if self.visivel("pedra") and self.config["efeitos"]["bolhas"]:      # a coluna da pedra porosa
            self.prox_coluna -= dt
            if self.prox_coluna <= 0:
                self.prox_coluna = random.uniform(.15, .35)
                self.bolhas.append([self.x_enfeite("pedra") + random.uniform(-.5, .5), CHAO - 1.6,
                                    random.random() * 6, .3])
        self.bolhas = [b for b in self.bolhas if b[1] > .7 + self.nivel]

        for e in self.efeitos:
            e[0] += e[4] * dt
            e[1] += e[5] * dt
            e[6] -= dt
        self.efeitos = [e for e in self.efeitos if e[6] > 0]
        if self.avisos:
            self.avisos[0][1] -= dt
            if self.avisos[0][1] <= 0:
                self.avisos.pop(0)

        if self.placa and (self.t > self.placa["fim"] or self.placa["peixe"] not in self.peixes):
            self.placa = None
        if self.chovendo():
            for _ in range(int(dt * LARGURA * .8) + (random.random() < dt * LARGURA * .8 % 1)):
                self.gotas.append([random.uniform(0, LARGURA), random.uniform(-1, 0)])
        for g in self.gotas:
            g[1] += 9 * dt
        superficie = .8 + self.nivel
        for g in self.gotas:
            if g[1] >= superficie and g[1] - 9 * dt < superficie and random.random() < .3:
                self.efeito(g[0], superficie + .1, ".", .55, 0, 0, .3)     # respingo
        self.gotas = [g for g in self.gotas if g[1] < superficie + 2.2][:240]
        if self.esponja is not None:
            self.esponja += LARGURA / 2.5 * dt
            if self.esponja > LARGURA:
                self.esponja = None
                self.contas["limpezas"] += 1
                self.ganhar(3 if self.sujeira >= 40 else 0)
                if self.sujeira >= 20 and random.random() < CHANCE_TESOURO:
                    self.achar_tesouro()
                self.sujeira = 0.0
                self.salvar()
        if self.t - self.ult_save > 30:
            self.salvar()

    def _visitar(self, dt):
        v = self.visita
        fora = 0.0
        if v:
            _, _, _, onde, fora, quadros = VISITANTES[v["tipo"]]
            v["x"] += v["v"] * (1 + (.6 * math.sin(self.t * 2.5) if v["tipo"] == "polvo" else 0)) * dt
            if (v["tipo"] in ("mergulhador", "fantasma") and not v.get("moeda")
                    and abs(v["x"] - LARGURA / 2) < 3):      # visitantes generosos deixam uma moeda
                v["moeda"] = True
                self.soltar_moeda(v["x"], max(.6 + self.nivel, v["y"] + 1))
            larg, alt = len(quadros[0][0]), len(quadros[0])
            if onde == "agua":                # boia: o casco acompanha a superficie
                v["y"] = self.nivel + 1.1 - alt + math.sin(self.t * 1.6) * .12
            elif onde == "ceu":
                v["y"] = .15 + self.nivel - fora + math.sin(self.t * 1.8) * .15
            elif onde == "salto":
                v["y"] = max(.2, CHAO * .3 - math.sin(self.t * 1.5) * CHAO * .28)
            elif onde == "alto":
                v["y"] = min(2.6, max(1.4, CHAO - alt - 1)) + math.sin(self.t) * .3
            else:
                v["y"] = limitar(v["alt"] * CHAO, 2, max(2, CHAO - alt)) + math.sin(self.t * 1.2) * .4
            passou = v["x"] > LARGURA + larg / 2 if v["v"] > 0 else v["x"] < -larg / 2
            if passou:
                self.visita, self.prox_visita, fora = None, random.uniform(150, 400), 0.0
                self.vistos.add(v["tipo"])    # conta quando a visita termina
            else:
                self._agir(v, dt)
        else:
            self.prox_visita -= dt
            if self.prox_visita <= 0:
                self.chamar(self.sortear_visita())
        if any(p.voo or p.salto > self.t for p in self.peixes):
            fora = max(fora, 2.6)             # o peixe-voador vai saltar: abre espaco em cima
        self.nivel += (fora - self.nivel) * min(1, dt * 1.2)

    def sortear_visita(self):
        mes = time.localtime().tm_mon
        pode = [k for k in VISITANTES if not (k == "lanterna" and not self.noite
                or k == "treno" and mes != 12 or k == "fantasma" and mes != 10)]
        # quem ainda nao apareceu tem o dobro de chance
        return random.choices(pode, [PESOS.get(k, 10) * (1 if k in self.vistos else 2) for k in pode])[0]

    def _agir(self, v, dt):
        """O que cada visitante apronta enquanto passa."""
        tipo, lado = v["tipo"], math.copysign(1, v["v"])
        meio_do_caminho = (v["x"] - LARGURA / 2) * lado > 0
        if tipo == "lula" and meio_do_caminho and not v.get("feito"):
            v["feito"] = True
            for _ in range(45):
                self.efeito(v["x"] - lado * 9, v["y"] + 1.5, random.choice("@%#&"), .76,
                            random.gauss(0, 2.6), random.gauss(0, 1.1), random.uniform(2, 4.5))
            v["v"] *= 2.2                     # e sai correndo
        elif tipo == "mergulhador":
            self.sujeira = max(0.0, self.sujeira - 7 * dt)
        if tipo in ("mergulhador", "submarino") and random.random() < dt * 2.5 and len(self.bolhas) < 80:
            self.bolhas.append([v["x"] + lado * 5, v["y"], random.random() * 6, .4])

    def garrafa(self):
        """A garrafa que esta boiando agora e ainda nao foi aberta."""
        v = self.visita
        return v if v and v["tipo"] == "garrafa" and not v.get("feito") else None

    def abrir_garrafa(self):
        v = self.garrafa()
        if v:
            v["feito"] = True
            self.contas["garrafas"] += 1
            self.festa(v["x"], v["y"] + 1)
            self.avisar(tr("Mensagem: ") + random.choice(RECADOS))
            self.ganhar(15)
            self.salvar()

    def chamar(self, tipo):
        s = random.choice((-1, 1))
        meia = len(VISITANTES[tipo][5][0][0]) / 2
        self.visita = {"tipo": tipo, "x": -meia if s > 0 else LARGURA + meia, "y": 3.0,
                       "v": VISITANTES[tipo][2] * s, "alt": random.uniform(.25, .6)}

    def _brincar(self, dt):
        """De tempos em tempos, dois peixes brincam de pega-pega."""
        b = self.brincadeira
        if b:
            if self.t > b["fim"] or self.noite or not {b["pega"], b["foge"]} <= set(self.peixes):
                self.brincadeira = None
                alegres = any(p.jeito == "brincalhao" for p in self.peixes)
                self.prox_brinca = random.uniform(25, 50) if alegres else random.uniform(50, 110)
            return
        self.prox_brinca -= dt
        if self.prox_brinca > 0 or self.noite or self.visita:
            return
        ageis = [p for p in self.peixes if p.especie not in ("medusa", "cascudo", "cavalo") and not p.preso]
        if len(ageis) < 2:
            self.prox_brinca = 30.0
            return
        ageis.sort(key=lambda p: (p.jeito != "brincalhao", random.random()))
        a, q = ageis[0], ageis[1]
        self.brincadeira = {"pega": a, "foge": q, "fim": self.t + random.uniform(10, 16), "trava": self.t + .8}
        self.efeito(a.x, a.y - 1.6, tr("pega-pega!"), .3, 0, -.8, 1.6)
        self.contas["pegas"] += 1

    def _mexer_bola(self, dt):
        if not self.tem("bola"):
            return
        b = self.bola
        boia = 1.35 + self.nivel                  # flutua na superficie
        b["vy"] += ((boia - b["y"]) * 7 - b["vy"] * 2.5) * dt
        b["y"] += b["vy"] * dt
        b["vx"] *= max(0.0, 1 - .7 * dt)
        b["x"] += b["vx"] * dt
        b["giro"] += b["vx"] * dt
        if not 1 < b["x"] < LARGURA - 1:          # quica no vidro
            b["x"] = limitar(b["x"], 1, LARGURA - 1)
            b["vx"] = -b["vx"] * .8
        b["chute"] -= dt
        for p in self.peixes:
            if (b["chute"] <= 0 and abs(p.x - b["x"]) < p.meio(self.terminal) + .9
                    and abs(p.y - b["y"]) < p.alto(self.terminal) + 1.1):
                b["chute"] = .4
                b["vx"] = limitar(b["vx"] + math.copysign(max(5, abs(p.vx) * 1.4), b["x"] - p.x), -14, 14)
                b["vy"] -= 3
                p.humor = min(100, p.humor + 1)

    def _cardume(self, dt):
        """Alterna entre nadar em grupo e cada um por si."""
        self.prox_cardume -= dt
        if self.prox_cardume <= 0:
            if self.juntos and random.random() < .75:
                self.prox_cardume = random.uniform(5, 8)
            else:
                self.juntos = not self.juntos and bool(self.config["cardume"]) and len(self.peixes) > 2
                self.prox_cardume = random.uniform(5, 8) if self.juntos else random.uniform(20, 40)
            lado = .2 if self.alvo_cardume[0] > LARGURA / 2 else .8
            self.alvo_cardume = (LARGURA * lado, random.uniform(CHAO * .35, CHAO * .75))
        if not self.config["cardume"]:
            self.juntos = False

    def _nadar(self, p, dt):
        p.tam += (p.tamanho_alvo() - p.tam) * min(1, dt * 2)
        esp = p.especie
        p.quadro = int(self.t * (1.6 if esp == "medusa" else 4) + p.matiz * 5) % 2
        p.inflado = max(0.0, p.inflado - dt)
        p.mastiga = max(0.0, p.mastiga - dt)
        meio = p.meio(self.terminal)
        if p.preso:                           # sendo levado pelo mouse
            p.dormindo = False
            p.fase_nado += dt * 9
            self._rastrear(p)
            return
        if p.voo:                             # peixe-voador planando fora da agua
            return self.voar(p, dt)
        if p.truque:
            return self.fazer_truque(p, dt)
        if p.olhar:
            p.olhar[2] -= dt
            if p.olhar[2] <= 0:
                p.olhar = None
        com_fome = p.saciedade < (99.5 if p.jeito == "guloso" else 96)
        presa = min(self.comida, key=lambda c: (c["x"] - p.x) ** 2 + 4 * (c["y"] - p.y) ** 2,
                    default=None) if com_fome else None
        if (presa and esp == "moreia" and p.em_casa and p.saciedade > 40
                and math.hypot(presa["x"] - p.x, (presa["y"] - p.y) * 2) > 12):
            presa = None                      # a moreia so da o bote no que passa perto da toca (com fome, sai)
        v, perigo = self.visita, False
        if v and v["tipo"] == "tubarao":
            perigo = abs(p.x - v["x"]) < 18 + meio
        corre = self.correr(p, meio) if self.corrida else None
        if corre:
            presa = None                      # na corrida ninguem para para comer
        sono = 120 if p.jeito == "preguicoso" else 300
        b = self.brincadeira
        if p.sono > 0:
            if perigo or self.som > .7:
                self.acordar(p, susto=True)
            elif presa:
                self.acordar(p)
            elif p.soneca:                    # cochilo da tarde: acorda sozinho na hora dele
                if self.t > p.soneca:
                    p.soneca = 0.0
                    self.acordar(p)
            elif not self.noite and self.ativo > 0:
                # o dono voltou: cada um acorda no seu tempo (o preguicoso por ultimo).
                # So passar o mouse nao basta: precisa de um tempo de uso de verdade
                p.preguica += dt
                if p.preguica > (90 if p.jeito == "preguicoso" else 40) + (p.matiz * 7919 % 1) * 30:
                    self.acordar(p)
            else:
                p.preguica = 0.0
        elif (p.acordando <= 0 and self.t >= p.desperto and not presa and not perigo and not p.preso
              and (self.noite or self.ocioso > sono)):
            p.sono = .01
            self.escolher_cama(p)
        if p.sono > 0:
            p.sono += dt
        if p.acordando > 0:
            p.acordando = max(0.0, p.acordando - dt)
        dormindo = p.sono > 0
        p.dormindo = dormindo
        if perigo and esp == "baiacu":
            p.inflado = 1.5
        if perigo:                            # foge para cima ou para baixo do tubarao
            presa = None
            meio_tub = v["y"] + 3
            espaco_baixo = CHAO - meio_tub > meio_tub - self.nivel
            alvo = (p.x + math.copysign(10, p.x - v["x"]), CHAO - 1 if espaco_baixo else 2 + self.nivel)
            vel = 13.0
        elif corre:
            alvo, vel = corre
        elif presa:
            dx = presa["x"] - p.x
            ax = presa["x"] - math.copysign(meio * .8, dx) if abs(dx) > meio else presa["x"]
            alvo, vel = (ax, presa["y"]), (14.0 if p.jeito == "guloso" else 12.0)
        elif self.bolo and p is self.bolo["peixe"] and not dormindo:
            bx = self.bolo["x"]               # o aniversariante nada em volta do bolo
            alvo, vel = (bx + math.cos(self.t * 1.2) * (meio + 6), CHAO - 4.5 + math.sin(self.t * 2.4) * 1.2), 6.0
        elif not dormindo and p.acordando <= 0 and (caca := self.plancton_perto(p)):
            alvo, vel = caca, 7.0             # cacando o plancton que brilha
        elif p.acordando > 0:                 # acordando: fica no lugar, tremendo um pouco
            alvo, vel = (p.x, p.y), 0.0
        elif dormindo and p.cama is not None and esp not in ("medusa", "cascudo"):
            alvo, vel = (p.cama, CHAO - 1.2 - p.alto(self.terminal) * .5), .9
            if self.visivel("ruinas") and abs(p.cama - self.x_enfeite("ruinas")) < 3:
                alvo = self.topo_ruinas(p)    # dorme em cima da cabeca de pedra
        elif p.olhar and p.jeito == "curioso" and not dormindo:
            ox, oy = p.olhar[:2]              # chega perto para ver o que foi
            alvo, vel = (ox - math.copysign(meio + 2, ox - p.x), oy), 7.0
        elif b and p is b["pega"]:
            q = b["foge"]
            alvo, vel = (q.x, q.y), (0.0 if self.t < b["trava"] else 9.5)
            if (self.t >= b["trava"] and abs(q.x - p.x) < meio + q.meio(self.terminal) + .3
                    and abs(q.y - p.y) < 1.3):
                b["pega"], b["foge"], b["trava"] = q, p, self.t + 1.0
                self.efeito(q.x, q.y - 1.4, "!", .14, 0, -1.6, .9)
                p.humor, q.humor = min(100, p.humor + 2), min(100, q.humor + 2)
        elif b and p is b["foge"]:
            pg = b["pega"]
            s = math.copysign(1, p.x - pg.x)
            ax = p.x + s * 10
            if not meio + 2 < ax < LARGURA - meio - 2:     # encurralado: da a volta
                ax = p.x - s * 10
            alvo = (ax, limitar(p.y + math.sin(self.t * 1.7 + p.matiz * 6) * 4, 3, CHAO - 2))
            vel = 8.0
        elif esp == "palhaco" and self.enfeites.get("coral", {}).get("visivel") and not self.cursor:
            x = self.x_enfeite("coral")       # brinca em volta do coral
            alvo = (x + math.cos(self.t * .5 + p.matiz * 9) * 8, CHAO - 4 + math.sin(self.t * .9 + p.nasceu) * 2)
            vel = .9 if dormindo else 4.5
        elif esp == "cascudo":                # so anda pelo fundo
            p.troca_alvo -= dt
            if p.troca_alvo <= 0:
                p.alvo, p.troca_alvo = (random.uniform(meio, max(meio + 1, LARGURA - meio)), CHAO), random.uniform(5, 12)
            alvo, vel = (p.alvo[0], CHAO), (.5 if dormindo else 3.0)
        elif esp in ESPECIAIS and (proprio := self.especial(p, meio, dt, dormindo)):
            alvo, vel = proprio
        elif not dormindo and esp != "medusa" and (social := self.social(p, meio)):
            alvo, vel = social
        elif (mouse := self.com_mouse(p, meio)):
            alvo, vel = mouse
        elif self.juntos and ESPECIES[esp][4] and not dormindo:
            i = self.peixes.index(p)          # formacao em fileiras atras do alvo comum
            k = min(1.0, LARGURA / 60)
            alvo = (self.alvo_cardume[0] + (i % 3 - 1) * 11 * k,
                    self.alvo_cardume[1] + (i // 3 - .5 * ((len(self.peixes) - 1) // 3)) * 2.6 + i % 3 % 2)
            vel = 5.5
        elif p.corrente and self.visivel("pedra") and not dormindo and self.t < p.corrente[1]:
            alvo, vel = self.subir_corrente(p)
        elif p.tunel and self.visivel("tunel") and not dormindo and self.t < p.tunel[2]:
            alvo, vel = self.atravessar_tunel(p, meio)
        elif p.descansa > self.t and self.visivel("ruinas") and not dormindo:
            alvo, vel = self.topo_ruinas(p), 2.0          # descansando em cima das ruinas
        elif (not dormindo and p.jeito == "curioso" and self.ostra_aberta()
              and abs(p.x - self.x_enfeite("ostra")) < 30):
            xo = self.x_enfeite("ostra")      # ronda a ostra aberta
            alvo, vel = (xo + math.cos(self.t * .8 + p.matiz * 9) * 5, CHAO - 2.6), 3.0
        elif p.farol > self.t and self.aceso and not dormindo:
            alvo, vel = self.facho(4 + p.matiz * 7), 3.5      # seguindo o facho do farol
        elif p.rota and self.tem("anel") and not dormindo and self.t < p.rota[2]:
            ax, ay = self.anel()                  # o anel balanca: a rota acompanha
            lado, etapa = p.rota[0], p.rota[1]
            if etapa == 0:                        # primeiro para na frente do anel...
                alvo, vel = (ax - lado * (meio + 4), ay), 5.5
                if abs(alvo[0] - p.x) < 2 and abs(alvo[1] - p.y) < 1:
                    p.rota[1] = 1
            else:                                 # ...depois atravessa reto
                alvo, vel = (ax + lado * (meio + 6), ay), 6.0
                if (p.x - ax) * lado > meio + 2:
                    p.rota = []
                    self.contas["aneis"] += 1
                    p.humor = min(100, p.humor + 2)
                    for a in range(6):
                        self.efeito(ax, ay, "*", .14, math.cos(a) * 4, math.sin(a) * 2, .8)
        elif p.mira_bola > self.t and self.tem("bola") and not dormindo:
            alvo, vel = (self.bola["x"], self.bola["y"] + 1.2), 6.0
        else:
            p.rota = []
            p.troca_alvo -= dt
            if p.troca_alvo <= 0 or abs(p.alvo[0] - p.x) + abs(p.alvo[1] - p.y) < 1.5:
                p.alvo = (random.uniform(meio, max(meio + 1, LARGURA - meio)),
                          CHAO - 1.5 if dormindo else random.uniform(3, CHAO - 1.5))
                algas = self.alguns_algas() if esp == "anjo" else []
                if algas and random.random() < .65:   # o peixe-anjo gosta das algas
                    p.alvo = (limitar(random.choice(algas)[0] + random.uniform(-3, 3), meio, LARGURA - meio),
                              random.uniform(CHAO - 7, CHAO - 2.5))
                p.troca_alvo = random.uniform(4, 10)
                gosta = p.jeito in ("brincalhao", "curioso")
                if not dormindo and esp not in ("cascudo", "medusa"):
                    if self.tem("anel") and random.random() < (.45 if gosta else .15):
                        ax, _ = self.anel()
                        p.rota = [math.copysign(1, ax - p.x), 0, self.t + 20]   # lado, etapa, prazo
                    elif self.tem("bola") and random.random() < (.45 if gosta else .12):
                        p.mira_bola = self.t + 6
                    elif self.visivel("pedra") and random.random() < (.4 if p.jeito == "brincalhao" else .06):
                        p.corrente = [0, self.t + 25]
                    elif self.aceso and random.random() < .5:
                        p.farol = self.t + random.uniform(10, 20)
                    elif (self.visivel("tunel") and p.alto(self.terminal) < 1
                          and random.random() < (.35 if gosta else .1)):
                        xt = self.x_enfeite("tunel")
                        lado = 1 if p.x < xt else -1      # entra pelo lado mais perto
                        p.tunel = [lado, 0, self.t + 30]
                    elif self.visivel("ruinas") and random.random() < .1:
                        p.descansa = self.t + random.uniform(8, 20)
                    elif self.frio and self.visivel("fonte") and random.random() < .6:
                        p.alvo = (self.x_enfeite("fonte") + random.uniform(-6, 6), random.uniform(CHAO - 5, CHAO - 2))
            alvo, vel = p.alvo, (.9 if dormindo else (2.4 + p.humor * .03) * (.8 + .4 * self.ritmo))
            if p.jeito == "preguicoso":
                vel *= .7
            if self.momento() == "noitinha" and not dormindo:   # fim do dia: mais agitados
                vel *= 1.25
                p.troca_alvo = min(p.troca_alvo, 6)
        if esp == "medusa":                   # sobe em impulsos
            alvo = (alvo[0], alvo[1] - 2.5 * math.sin(self.t * 1.6 + p.matiz * 9))
        vel *= ESPECIES[esp][3] if not perigo else 1
        vel *= 1 - .3 * p.velhice()           # idosos nadam mais devagar
        dx, dy = alvo[0] - p.x, (alvo[1] - p.y) * 2
        dist = math.hypot(dx, dy) or 1
        vel *= min(1, dist / 3)
        k = min(1, dt * (4 if presa or perigo else 3 if b and p in (b["pega"], b["foge"]) else 1.6))
        if not presa and not corre:           # peixes nao ficam um em cima do outro
            for q in self.peixes:
                if q is not p:
                    self._afastar(p, p.x - q.x, p.y - q.y, meio + q.meio(self.terminal),
                                  1.6 * (p.alto() + q.alto()), 6, dt, 1 if id(p) > id(q) else -1)
            if v and not perigo:              # e desviam de quem esta de passagem
                quadro = VISITANTES[v["tipo"]][5][0]
                self._afastar(p, p.x - v["x"], p.y - v["y"] - len(quadro) / 2,
                              meio + len(quadro[0]) / 2 + 2, p.alto() + len(quadro) / 2 + 1, 14, dt, 1)
        p.vx += (dx / dist * vel - p.vx) * k
        p.vy += (dy / dist * vel * .5 - p.vy) * k
        p.x = limitar(p.x + p.vx * dt, min(meio + .4, LARGURA / 2), max(LARGURA - meio - .4, LARGURA / 2))
        fundo = CHAO - .2 - p.alto(self.terminal)
        if esp == "cascudo" and not presa and not perigo:
            p.vy = max(p.vy, min(3.5, (fundo - p.y) * 4))    # pesado: volta logo para a areia
        p.y = limitar(p.y + p.vy * dt, min(1.6 + self.nivel + .9 * p.alto(self.terminal), fundo), fundo)
        if abs(p.vx) > .5:                    # vira rapido, como um peixe de verdade
            p.virando = math.copysign(1, p.vx)
        if p.olhar and abs(p.vx) < 3:         # encara o que chamou a atencao
            p.virando = math.copysign(1, p.olhar[0] - p.x)
        p.lado += limitar(p.virando - p.lado, -7 * dt, 7 * dt)
        self._rastrear(p)
        p.fase_nado += dt * (2.5 + math.hypot(p.vx, p.vy) * 1.1)
        p.pisca -= dt
        if p.pisca < -.15:
            p.pisca = random.uniform(2, 6)
        if dormindo and random.random() < dt * (.22 if p.sono > 25 else .35):
            self.efeito(p.x + meio * p.lado, p.y - .8, "zZ" if p.sono > 25 else "z", .6, .4, -.7, 2.5)
        if perigo and random.random() < dt * .8:
            self.efeito(p.x, p.y - p.tam, "!", .12, 0, -1.5, .8)
        if (p.saciedade < 20 and not self.comida and not dormindo and p.acordando <= 0
                and random.random() < dt / 40):
            self.emote(p, ":o", .1)
        if com_fome:
            self._comer(p, meio)

    def _rastrear(self, p):
        """Guarda a altura da cabeca no ultimo segundo; o corpo vem atras."""
        p.rt.append(self.t)
        p.ry.append(p.y)
        if p.rt[0] < self.t - 1.0:
            corte = bisect.bisect_left(p.rt, self.t - 1.0)
            del p.rt[:corte], p.ry[:corte]

    def altura_passada(self, p, atraso):
        if not p.rt:
            return p.y
        i = bisect.bisect_left(p.rt, self.t - atraso)
        return p.ry[min(i, len(p.ry) - 1)]

    @staticmethod
    def _afastar(p, ox, oy, lx, ly, forca, dt, empate):
        if abs(ox) < lx and abs(oy) < ly:
            p.vy += math.copysign(forca * (1 - abs(oy) / ly), oy or empate) * dt
            p.vx += math.copysign(forca * .8 * (1 - abs(ox) / lx), ox) * dt

    def _comer(self, p, meio):
        for c in self.comida:
            if abs(c["x"] - p.x) < meio + .5 and abs(c["y"] - p.y) < p.alto(self.terminal) + .35:
                self.comida.remove(c)
                antes = p.fase
                camarao = c.get("camarao", False)
                p.saciedade = min(100, p.saciedade + SACIEDADE_POR_FLOCO * (2 if camarao else 1))
                gosta = p.prefere == ("camarao" if camarao else "flocos")
                p.humor = min(100, p.humor + (10 if camarao else 3) * (2 if gosta else 1))
                p.xp += XP_POR_FLOCO * (6 if camarao else 1)
                if camarao:
                    p.ult_som = -9.0          # o "yum" sempre aparece

                self.contas["flocos"] += 1
                p.mastiga = .9
                if c.get("manual"):                       # comeu o que voce deu
                    self.confiar(p, .4)
                boca = p.x + math.copysign(p.meio(self.terminal), c["x"] - p.x)   # a comida esta do lado da boca
                if camarao or (gosta and random.random() < .25):   # a preferida: :P
                    self.emote(p, ":P", .02, sempre=camarao)
                if not camarao:               # migalhas saindo da boca
                    for _ in range(random.randint(1, 2)):
                        self.efeito(boca + p.lado * .3, p.y - .2, random.choice(".:."), .11,
                                    p.lado * random.uniform(.5, 1.5), random.uniform(-.6, .4), random.uniform(.4, .7))
                for _ in range(random.randint(1, 2)):
                    self.bolhas.append([boca + random.uniform(-.5, .5), p.y - .4, random.random() * 6, .2])
                if p.fase > antes:
                    self.efeito(p.x, p.y - 1.8, tr("%s cresceu!") % p.nome, .15, 0, -.8, 3.0)
                    self.lembrar(p, tr("virou %s") % FASES[p.fase][1])
                    self.ganhar(5)
                    self.festa(p.x, p.y)
                    self.salvar()
                return

    # -- desenho: so chama r.car (um caractere), r.txt (uma linha) e r.relogio
    def desenhar(self, r, relogio=True):
        t = self.t
        luz = self.luz() if self.config["efeitos"]["dia"] else (.72 if self.noite else 1.0)
        natal = self.config["tema"] == "natal"
        self._recortar()
        fx = self.config["efeitos"]
        doce = self.config["agua"] == "doce"
        tom = (.47 if doce else .55) + .42 * self.calor
        sec = getattr(r, "secao", lambda nome: None)
        sec("raios")
        if fx["raios"] and not self.noite and not self.terminal:
            self._raios(r)
        sec("superficie")
        for i in range(math.ceil(LARGURA)):  # superficie: uma camada atras, outra na frente
            o2 = math.sin(i * .31 - t * 1.25) + .6 * math.sin(i * .13 + t * .7)
            y = .5 + self.nivel + round(o2 * 1.5) * .08      # ondas em degraus: mudam menos vezes
            mostra = o2 > .2 and not self.coberto(i + .5, y)
            r.car(i + .5, y, "~" if mostra else "", cor(tom + .03, .6, (.24 + round(o2 * 1.5) / 1.5 * .05) * luz))
            o = math.sin(i * .45 + t * 1.6) + math.sin(i * .21 - t * 1.1)
            y = .85 + self.nivel + round(o * 1.5) * .09
            brilho = math.sin(i * 1.7 + t * .9) * math.sin(i * .53 - t * .7) > .8
            if self.coberto(i + .5, y):
                r.car(i + .5, y, "", "")
            else:
                r.car(i + .5, y, "'" if brilho else "~" if o > -.6 else "-",
                      cor(tom, .5 if brilho else .9, (.88 if brilho else .55 + round(o * 1.5) / 1.5 * .08) * luz))
        sec("particulas")
        if fx["particulas"] and not self.terminal:
            fundo = max(1.0, CHAO - 2.5 - self.nivel)
            for k, (px, py, v, f) in enumerate(self.particulas[:min(60, int(LARGURA * .6))]):
                y = 2 + self.nivel + (py * fundo + t * .12 * v) % fundo
                x = (px * LARGURA + math.sin(t * .35 * v + f) * 1.4) % LARGURA
                if self.coberto(x, y):
                    r.car(x, y, "", "")
                else:
                    r.car(x, y, "." if k % 3 else "·", cor(tom, .4, (.30 + .1 * math.sin(t + f)) * luz), .8)
        sec("plancton")
        for x, y, f in self.plancton:
            b = .5 + .5 * math.sin(t * 3 + f * 5)
            r.car(x, y, "*" if b > .85 else "·", cor(.5, .9, .45 + .35 * b), .9, True)
        sec("chuva")
        fixo = getattr(r, "car_fixo", lambda chave, *a, **k: r.car(*a, **k))
        for g in self.gotas:                  # a gota continua um pouco dentro da agua
            gx, gy = g
            fundo = gy - .8 - self.nivel
            fixo(id(g), gx, round(gy * 2) / 2, "|", cor(.55, .35, (.8 - max(0, round(fundo * 2) / 2) * .3) * luz), .75)
        sec("epoca")
        self._desenhar_epoca(r, luz)
        if natal:
            for k in range(int(LARGURA / 3)):
                y = (t * (.7 + k % 4 * .2) + k * 5.77) % CHAO
                r.car((k * 7.3 + math.sin(t * .6 + k) * 1.5) % LARGURA, y, "*" if k % 3 else ".",
                      cor(.56, .3, .75 * luz), .8)
        linhas = self.linhas_relogio()
        mostra = bool(self.config["relogio"])
        sec("relogio")
        r.rel_a = (2.5 if mostra else 0) + len(linhas)
        if relogio and (mostra or linhas):
            r.relogio(time.strftime("%H:%M") if mostra else "", t, luz, *self.config["pos_relogio"], linhas, self.coberto)
        sec("visita")
        if self.visita:
            self._desenhar_visita(r, luz)
        sec("semente")
        if self.semente_mao:
            sx, sy = self.semente_mao
            r.car(sx, CHAO - .45, ",", cor(.3, .5, .4 * luz), 1.0)      # onde vai brotar
            r.car(sx, sy, "°", cor(.1, .65, .8), 1.15, True)
        sec("ovinhos")
        if self.pascoa_agora():               # meio escondidos atras das algas
            for i, (ox, h) in enumerate(self.lugares_ovinhos()):
                if i not in self.ovinhos["achados"]:
                    for k, ch in enumerate("()"):
                        r.car(ox - .5 + k, CHAO - .45, ch, cor(h, .85, .7 * luz), 1.0, True)
                    r.car(ox, CHAO - .45, "~", cor(h + .5, .8, .7 * luz), .8)
        sec("algas")
        for alga in self.alguns_algas():
            if alga[0] > LARGURA - 1:
                break
            self._desenhar_alga(r, alga, luz)
        sec("anel")
        if self.tem("anel"):
            ax, ay = self.anel()
            for k in range(14):
                a = k * math.pi / 7 + t * .3
                r.car(ax + math.cos(a) * 1.9, ay + math.sin(a) * 1.25, "o", cor(.13, .9, (.55 + .12 * math.sin(a * 2 + t)) * luz))
        sec("figuras")
        for arte, x, y, h in self.figuras:
            self._figura(r, arte, x, y, h, .66 * luz)
        self._enfeites_vivos(r, luz)
        sec("bolo")
        if self.bolo:
            bx = self.bolo["x"]
            for j, linha in enumerate(BOLO):
                for i, ch in enumerate(linha):
                    if ch != " ":
                        h = .95 if j == 1 else .08 if j == 2 else .12
                        r.car(bx - len(linha) / 2 + i + .5, CHAO - 2.5 + j, ch, cor(h, .85, .78 * luz), 1.0, True)
            for i in range(3):                # chamas das velinhas
                ch = "'" if int(self.t * 6 + i) % 2 else "`"
                r.car(bx - 2 + i * 2, CHAO - 3.4, ch, cor(.12, 1, .75), 1.0, True)
        sec("pista")
        if self.tem("pista"):
            x0, x1 = self.linha_corrida()
            y = 1.0 + self.nivel + math.sin(t * 1.3) * .1
            for x in (x0, x1):
                r.car(x, y, "o", cor(.0, .9, .65 * luz), 1.2, True)
                r.car(x, y + 1, "|", cor(.1, .3, .4 * luz))
            c = self.corrida
            if c:                             # a linha de chegada, raia por raia
                for ry in c["raia"].values():
                    r.car(x1, ry, ":", cor(.13, .5, .5 * luz))
        sec("ovo")
        if self.ovo:
            x = 1 + self.ovo["x"] * (LARGURA - 2)
            quase = self.ovo["nasce"] - time.time() < 120
            x += math.sin(t * 12) * .15 if quase else 0
            for i, ch in enumerate("(°)"):
                r.car(x + (i - 1) * .8, CHAO - .45, ch, cor(self.ovo["matiz"], .6, .78 * luz), 1.1, True)
        sec("comida")
        for c in self.comida:
            r.car(c["x"], c["y"], c["c"], cor(c["h"], .95, .62 * min(1, c["vida"] / 4)), 1.15, True)
        for x, y, parada in self.moedas_agua:         # moeda: brilha e gira devagar
            ch = "$" if parada or int(self.t * 3 + x) % 4 else "|"
            r.car(x, y, ch, cor(.13, .95, (.62 + .12 * math.sin(self.t * 5)) * max(.3, 1 - parada / 8)), 1.1, True)
        sec("bolhas")
        for b in self.bolhas:
            r.car(b[0], b[1], "." if b[3] < .5 else "o" if b[3] < .85 else "O",
                  cor(.53, .8, .72 * luz), .8)
        sec("ondas")
        for x, y, idade in self.ondas:
            for k in range(16):
                a = k * math.pi / 8
                oy = y + math.sin(a) * idade * 4.5
                if .7 + self.nivel < oy < CHAO:
                    r.car(x + math.cos(a) * idade * 9, oy, ".", cor(.53, .7, .75 * (1 - idade / 1.2)))
        sec("brilho")
        # o brilho e um peixe maior e bem escuro atras de cada peixe: na agua parece luz,
        # mas sobre o papel de parede vira uma sombra em volta das letras
        if self.config["efeitos"]["brilho"] and not self.terminal and self.config["fundo"] != "transparente":
            for p in self.peixes:             # primeiro o brilho de todos, depois os corpos
                self._desenhar_peixe(r, p, luz, True)
        sec("peixes")
        for p in self.peixes:
            self._desenhar_peixe(r, p, luz)
        sec("placa")
        if self.placa:                        # um peixe carrega o lembrete
            p, txt = self.placa["peixe"], "[ %s ]" % self.placa["texto"]
            y = max(1.6, p.y - p.alto(self.terminal) - 1.3)
            self._centrado(r, p.x, y, txt, cor(.13, .9, .75))
            r.car(p.x, y + .55, "|", cor(.1, .5, .55))
        if not self.online:
            p = self.peixes[0]
            self._centrado(r, p.x, max(1.6, p.y - p.alto(self.terminal) - 1.2), tr("[sem internet]"), cor(.0, .9, .65))
        sec("coroa")
        for p in self.peixes:
            if p.coroa > t:
                self._centrado(r, p.x, max(1.6, p.y - p.alto(self.terminal) - 1.1), "♛", cor(.13, .95, .7))
        sec("sujeira")
        self._desenhar_sujeira(r, luz)
        sec("efeitos")
        for e in self.efeitos:
            x, y, txt, h, _, _, vida, total = e
            c = cor(h, .95, .25 + .45 * min(1, vida / total * 1.6))
            if len(txt) == 1 and y < CHAO:
                fixo(id(e), x, y, txt, c)
        sec("textos")                         # textos que sobem (+1, nomes...): poucos, em ordem
        for x, y, txt, h, _, _, vida, total in self.efeitos:
            if len(txt) > 1:
                self._centrado(r, x, max(1.5, y), txt, cor(h, .95, .25 + .45 * min(1, vida / total * 1.6)))
        sec("chao")
        self._desenhar_chao(r, luz, natal)
        sec("bola")
        if self.tem("bola"):
            b = self.bola
            listra = int(b["giro"] * 1.5) % 2
            r.car(b["x"], b["y"], "O", cor(0.0 if listra else .14, .9, .62 * luz), 1.5, True)
            r.car(b["x"], b["y"], "-" if listra else "|", cor(.55, .2, .95 * luz), .9, True)
        sec("avisos")
        if self.avisos:
            txt, vida = self.avisos[0]
            self._centrado(r, LARGURA / 2, CHAO * .55, txt, cor(.14, .95, .3 + .4 * min(1, vida * 2)))

    def _desenhar_epoca(self, r, luz):
        e, t = self.epoca(), self.t
        if not e:
            return
        n = math.ceil(LARGURA)
        if e == "junina":                     # varal de bandeirinhas
            for i in range(0, n, 2):
                y = 1.7 + self.nivel + .5 * math.sin(i / n * math.pi * 3) ** 2
                r.car(i + .5, y, "v", cor((i * .37) % 1, .9, .6 * luz))
        elif e in ("carnaval", "outono", "ano_novo"):
            pecas = {"carnaval": ("*.~", None), "outono": (",~", (.04, .13)), "ano_novo": ("*", None)}[e]
            quantos = int(LARGURA / (2 if e == "carnaval" else 6))
            for k in range(quantos):
                y = 1.5 + (t * (.5 + k % 3 * .2) + k * 3.3) % max(1, CHAO - 2)
                x = (k * 7.7 + math.sin(t * .8 + k) * 2) % LARGURA
                h = (k * .17) % 1 if not pecas[1] else pecas[1][k % 2]
                if e == "ano_novo" and k % 4:
                    continue
                r.car(x, y, pecas[0][k % len(pecas[0])], cor(h, .9, .62 * luz))
            if e == "ano_novo" and int(t) % 5 == 0 and random.random() < .05:
                self.festa(random.uniform(5, LARGURA - 5), random.uniform(2, CHAO / 2))
        elif e == "halloween":                # morcegos e aboboras
            for k in range(3):
                x = (t * (3 + k) + k * 17) % (LARGURA + 6) - 3
                y = 1.9 + self.nivel + k * .8 + math.sin(t * 4 + k) * .3
                asa = "^" if int(t * 5 + k) % 2 else "v"   # bate as asas
                for dx, ch in ((-.8, asa), (0, "o"), (.8, asa)):
                    r.car(x + dx, y, ch, cor(.8, .2, .45 * luz))
            for k in range(2):
                x = LARGURA * (.2 + .55 * k)
                r.car(x, CHAO - .3, "@", cor(.07, .95, .55 * luz), 1.4, True)
                r.car(x, CHAO - 1.0, "'", cor(.3, .8, .45 * luz))
        elif e == "natal":                    # pisca-pisca na superficie
            for i in range(1, n, 3):
                aceso = (i // 3 + int(t * 2)) % 3
                r.car(i + .5, 1.45 + self.nivel, "o", cor((0.0, .33, .13)[aceso], .9, .6 * luz))

    def _raios(self, r):
        """Faixas de luz descendo na diagonal, bem fracas."""
        t = self.t
        for k in range(max(1, int(LARGURA / 16))):
            x0 = (k * 16.7 + 8 + math.sin(t * .07 + k) * 3) % (LARGURA + 8)
            forca = .5 + .5 * math.sin(t * .4 + k * 2.1)
            altura = int(CHAO * .7)
            for j in range(0, altura, 2):         # tracejado: luz, nao chuva
                x, y = x0 - j * .55, 1.8 + self.nivel + j
                if not 0 < x < LARGURA or self.coberto(x, y):
                    r.car(x, y, "", "")
                else:
                    r.car(x, y, "/", cor(.15, .3, .055 + .065 * forca * (1 - j / altura)), .85)

    def _desenhar_alga(self, r, alga, luz):
        x, alt, f, sorteio, _ = alga
        t, tipo = self.t, self.tipo_alga(sorteio)
        h = self.cor_alga(tipo, sorteio)
        alt = self.altura_alga(alt)
        if tipo == "arbusto":
            alt = max(2, round(alt * .6))
        for j in range(alt):
            # a onda sobe da base para a ponta, e a ponta balanca mais
            o = math.sin(t * 1.3 + f - j * .55) + self.som * 1.6 * math.sin(t * 7 + f + j * .3)
            ax, ay = round((x + o * min(.13 * (j + 1), 1.1)) * 3) / 3, CHAO - .4 - j * .92   # passos de 1/3 de letra
            ponta = j == alt - 1
            # poucos tons por alga: letras da mesma cor viram uma linha so (Tela._juntar)
            luzinha = round(((.30 + .25 * j / alt + (.14 if ponta else 0)) * luz + self._clarao(ax, ay)) * 14) / 14
            c = cor(h, .8 if tipo == "arbusto" else .85, luzinha)
            if tipo == "fita":
                pecas = [(0, ("}" if j % 2 else ")") if o > 0 else ("{" if j % 2 else "("))]
            elif tipo == "folha":
                pecas = [(0, "^" if ponta else "|")]
                if not ponta:
                    pecas.append((-.9, "(") if j % 2 else (.9, ")"))
            else:                             # arbusto ou coral, abrindo em V
                abre = j * .8
                pecas = [(0, "|")] if j == 0 else [(-abre, "\\"), (0, "|" if j < alt - 1 else "Y"), (abre, "/")]
                if ponta and sorteio % 2:
                    pecas += [(-abre - 1, "o"), (abre + 1, "o")]
            for dx, ch in pecas:
                r.car(ax + dx, ay, "" if self.coberto(ax + dx, ay) else ch, c)

    def _desenhar_chao(self, r, luz, natal):
        tipo, doce = self.config["chao"], self.config["agua"] == "doce"
        for i in range(math.ceil(LARGURA)):
            a, b, d = self.detalhes[i]
            y = CHAO + .35 + .16 * math.sin(i * .21) + .1 * math.sin(i * .57 + 1)   # dunas
            if natal:
                ch, c = self.areia[i][0], cor(.56, .2, self.areia[i][1] * .6 * luz + .5)
            elif tipo == "cascalho":
                ch, c = "o°.oO,"[int(a * 6)], cor(.07 + b * .06, .3, (.30 + .25 * b) * luz)
            elif tipo == "pedras":
                ch, c = self.pedras[i], cor(.6, .08, (.32 + .2 * b) * luz)
            else:
                areia = .08 if doce else .115
                ch, c = self.areia[i][0], cor(areia, .55, self.areia[i][1] * luz + .08)
            if ch != " ":
                r.car(i + .5, y, ch, c)
            if d < (.04 if tipo == "pedras" else .08) and not self.coberto(i + .5, CHAO - .2):
                if a < .45:
                    det, c = "o", cor(.6, .1, .55 * luz)              # pedrinha
                elif a < .8:
                    det, c = ("@", cor(.09, .5, .5 * luz)) if doce else ("@", cor(.95, .45, .68 * luz))
                else:
                    det, c = ("~", cor(.1, .4, .4 * luz)) if doce else ("*", cor(.04, .85, .6 * luz))
                r.car(i + .5, CHAO - .2, det, c, 1.0, True)

    @staticmethod
    def _centrado(r, x, y, txt, c):
        r.txt(limitar(x - len(txt) / 2, .5, max(.5, LARGURA - len(txt) - .5)), y, txt, c)

    def x_enfeite(self, k):
        """Centro do enfeite; a posicao e uma fracao, entao acompanha a largura."""
        larg = len(ENFEITES[k][3][0])
        return larg / 2 + self.enfeites[k]["x"] * max(0, LARGURA - larg)

    def _clarao(self, x, y):
        """Luz extra perto da isca do peixe-lanterna."""
        v = self.visita
        if not v or v["tipo"] != "lanterna":
            return 0
        d = math.hypot(x - v["x"] - math.copysign(6, v["v"]), (y - v["y"] - 1.5) * 2)
        return max(0, .3 * (1 - d / 16))

    def _recortar(self):
        """Calcula a silhueta de enfeites e visitantes, para taparem o que esta atras."""
        self.figuras, self.silhuetas, self.cobre = [], [], {}
        for k, e in self.enfeites.items():
            if e["visivel"]:
                arte = (BAU_ABERTO if k == "bau" and self.t % 14 > 10 else
                        OSTRA_ABERTA if k == "ostra" and self.ostra_aberta() else ENFEITES[k][3])
                self.figuras.append((arte, self.x_enfeite(k), CHAO - len(arte) + .3, ENFEITES[k][2]))
        formas = [(f[0], f[1], f[2], False) for f in self.figuras]
        if self.visita:
            v = self.visita
            q = VISITANTES[v["tipo"]][5]
            formas.append((q[int(self.t * 3) % len(q)], v["x"], v["y"], v["v"] < 0))
        for arte, x, y, virada in formas:
            larg = max(map(len, arte))
            linhas = []
            for linha in arte:
                linha = linha.ljust(larg)
                linha = linha[::-1] if virada else linha
                linhas.append((len(linha) - len(linha.lstrip()), len(linha.rstrip())))
            self.silhuetas.append((x - larg / 2, y, larg, linhas))
        # indice por linha da tela: coberto() olha so os trechos daquela altura
        self.cobre = {}                       # {fracao de y0: {linha: [(x de, x ate)]}}
        for x0, y0, larg, linhas in self.silhuetas:
            base = math.floor(y0)
            porlinha = self.cobre.setdefault(y0 - base, {})
            for j, (a, b) in enumerate(linhas):
                porlinha.setdefault(base + j, []).append((x0 + a - .3, x0 + b + .3))

    def coberto(self, x, y):
        for frac, porlinha in self.cobre.items():
            for a, b in porlinha.get(math.floor(y - frac), ()):
                if a <= x <= b:
                    return True
        return False

    def _enfeites_vivos(self, r, luz):
        """Peixes espiando pelas janelas do navio, o reflexo no espelho, a roda e o facho do farol."""
        noite = self.noite or luz < .8
        if self.visivel("ruinas") and noite:  # os olhos da cabeca de pedra brilham fraquinho
            arte = ENFEITES["ruinas"][3]
            x0 = self.x_enfeite("ruinas") - len(arte[0]) / 2
            for i, ch in enumerate(arte[1]):
                if ch == "o":
                    r.car(x0 + i + .5, CHAO - 5 + .3 + 1.5, "o", cor(.5, .8, .5 + .12 * math.sin(self.t * 1.5)), 1.0, True)
        if self.perola and self.ostra_aberta():
            r.car(self.x_enfeite("ostra"), CHAO - 1.2, "o", cor(.6, .1, .95), 1.1, True)
        if self.visivel("sino"):              # o badalo balanca quando o sino toca
            balanco = math.sin(self.t * 9) * 1.2 * limitar(self.badalo - self.t, 0, 1)
            r.car(self.x_enfeite("sino") + balanco, CHAO - .2, "o", cor(.12, .7, .65 * luz), 1.0, True)
        if self.tem("comedouro"):
            x, y = self.x_comedouro(), 1.15 + self.nivel
            for i, ch in enumerate("\\_v_/"):
                r.car(x - 2 + i, y, ch, cor(.1, .5, .62 * luz), 1.0, True)
        for pl in self.plantas:
            self._desenhar_planta(r, pl, luz)
        if self.tem("caracol"):
            x, y, onde, ida = self.caminho_caracol()
            if onde == "chao":
                txt, x0 = ("_@" if ida else "@_"), x - (1.5 if ida else .5)
                for i, ch in enumerate(txt):
                    r.car(x0 + i, y, ch, cor(.1, .55, .6 * luz), 1.0, True)
            else:
                r.car(x, y, "@", cor(.1, .55, .6 * luz), 1.0, True)
        if self.tem("camaraozinho"):
            c = self.camarao
            pulo = abs(math.sin(self.t * 6)) * .5 if abs(c[1] - c[0]) > .5 and c[2] <= 0 else 0
            txt = "~}°>" if c[1] >= c[0] else "<°{~"
            for i, ch in enumerate(txt):
                r.car(c[0] - 1.5 + i, CHAO - .45 - pulo, ch, cor(.02, .75, .65 * luz), .9, True)
        rd = self.roda()
        if rd:
            x, y = rd
            for k in range(4):
                a = self.roda_ang + k * math.pi / 2
                ca, sa = math.cos(a), math.sin(a)
                setor = int((a % math.pi) / (math.pi / 4) + .5) % 4
                r.car(x + ca * 1.6, y + sa * .8, "-\\|/"[setor], cor(.08, .5, .62 * luz), 1.0, True)
                r.car(x + ca * 3.2, y + sa * 1.6, "#", cor(.08, .6, .7 * luz), 1.0, True)
            r.car(x, y, "@", cor(.08, .6, .75 * luz), 1.0, True)
        if self.aceso and self.visivel("farol"):
            r.car(self.x_enfeite("farol"), CHAO - 3.2, "o", cor(.14, 1, .8), 1.1, True)
            for d in range(3, 15, 2):
                for abre in (-.1, 0, .1):
                    x, y = self.facho(d, abre * (1 + d / 8))
                    if 1.3 + self.nivel < y and 0 < x < LARGURA:
                        r.car(x, y, "·" if d > 6 else "*", cor(.14, .75, .78 - d * .022), 1.0, True)
        if self.enfeites.get("navio", {}).get("visivel"):
            arte = ENFEITES["navio"][3]
            x0, y0 = self.x_enfeite("navio") - len(arte[0]) / 2, CHAO - len(arte) + .3
            for i, ch in enumerate(arte[2]):
                if ch == "o":
                    wx, wy = x0 + i + .5, y0 + 2.5
                    q = next((q for q in self.peixes if abs(q.x - wx) < 2.5 and abs(q.y - wy) < 2), None)
                    if q:
                        r.car(wx, wy, "-" if q.dormindo else "°", cor(q.matiz, .8, .7 * luz), 1.0, True)
        if self.enfeites.get("espelho", {}).get("visivel"):
            mx, my = self.x_enfeite("espelho"), CHAO - 2.2
            q = min(self.peixes, key=lambda q: abs(q.x - mx), default=None)
            if q and abs(q.x - mx) < 8 and abs(q.y - my) < 3 and not q.dormindo:
                olha = 1 if q.x > mx else -1  # o reflexo olha de volta para o peixe
                cara = ">°" if olha > 0 else "°<"
                if q.especie == "betta" and self.t < q.briga:
                    cara = ">°" if olha > 0 else "°<"
                for k, ch in enumerate(cara):
                    r.car(mx - .5 + k, my - .4, ch, cor(q.matiz, .45, .5 * luz), .9)

    def _desenhar_planta(self, r, pl, luz):
        """Planta que voce plantou: broto, folhas, botao e flor, ao longo de 4 dias."""
        alt = self.altura_planta(pl)
        if not alt:
            return                            # a semente ainda esta afundando
        x, g, s = self.x_planta(pl), self.crescimento(pl), pl["sorteio"]
        h = (.27, .31, .36, .4)[s % 4]                  # folhas: verdes diferentes
        flor = (.92, .14, .78, .02)[s // 4 % 4]         # rosa, amarela, roxa ou vermelha
        if alt == 1:                          # broto: "," e depois "v"
            r.car(x, CHAO - .45, "," if g < .12 else "v", cor(h, .8, .62 * luz), 1.0, True)
            return
        for j in range(alt):
            o = math.sin(self.t * 1.1 + s - j * .5) * min(.12 * (j + 1), .8)
            ax, ay = x + o, CHAO - .4 - j * .92
            topo = j == alt - 1
            if topo and g >= 1:
                ch, c = "*", cor(flor, .85, .72 * luz)
            elif topo and g >= .7:
                ch, c = "o", cor(flor, .5, .55 * luz)   # botao
            elif topo:
                ch, c = "v", cor(h, .8, .62 * luz)
            else:
                ch, c = "|", cor(h, .7, (.38 + .25 * j / alt) * luz)
            r.car(ax, ay, ch, c, 1.0, True)
            if topo and g >= 1:               # petalas em volta da flor
                for dx, pe in ((-.9, "("), (.9, ")")):
                    r.car(ax + dx, ay, pe, cor(flor, .7, .6 * luz), 1.0, True)
            elif 0 < j < alt - 1:
                r.car(ax + (-.9 if j % 2 else .9), ay, "}" if j % 2 else "{", cor(h, .85, .55 * luz), 1.0, True)

    @staticmethod
    def _figura(r, linhas, x, y, h, luz, virada=False):
        """Desenho de varias linhas, centrado em x e com o topo em y."""
        larg = max(map(len, linhas))
        for j, linha in enumerate(linhas):
            linha = linha.ljust(larg)
            if virada:
                linha = linha[::-1].translate(ESPELHO)
            c = cor(h, .65, luz * (1.1 - .25 * j / len(linhas)))
            for i, ch in enumerate(linha):
                if ch != " " and -1 < x + i - larg / 2 < LARGURA:
                    r.car(x + i - larg / 2 + .5, y + j + .5, ch, c, 1.0, True)

    def _desenhar_visita(self, r, luz):
        v = self.visita
        _, h, _, _, _, quadros = VISITANTES[v["tipo"]]
        self._figura(r, quadros[int(self.t * 3) % len(quadros)], v["x"], v["y"], h, .66 * luz, v["v"] < 0)
        if v["tipo"] == "baleia":             # esguicho
            lado = math.copysign(4, v["v"])
            for k in range(5):
                f = (self.t * 1.4 + k / 5) % 1
                r.car(v["x"] + lado + (k - 2) * f * .9, v["y"] - math.sin(f * 3.14) * 1.8, "'", cor(.53, .8, .75 * luz))

        lado = math.copysign(1, v["v"])
        if v["tipo"] == "lanterna":
            for k in range(12):
                a, d = k * .524 + self.t * .4, 2.2 + k % 2 * 1.6 + .3 * math.sin(self.t * 5)
                r.car(v["x"] + lado * 6 + math.cos(a) * d, v["y"] + 1.5 + math.sin(a) * d * .55, ".",
                      cor(.15, .95, .7 - .12 * (k % 2)))
        elif v["tipo"] == "ovni":             # feixe de luz
            for j in range(int(CHAO * .55)):
                for k in (-1, 0, 1):
                    if (j + k + int(self.t * 6)) % 3 == 0:
                        r.car(v["x"] + k * (1 + j * .35), v["y"] + 3.4 + j, ":", cor(.2, .9, .7 - .4 * j / CHAO))

    def _desenhar_sujeira(self, r, luz):
        n = int(max(0, self.sujeira - 20) / 80 * min(len(self.manchas), LARGURA * 1.5))
        for fx, fy, ch, h in self.manchas[:n]:
            x = fx * LARGURA
            if self.esponja is None or x > self.esponja:
                r.car(x, 1.6 + self.nivel + fy * max(1, CHAO - 2.4 - self.nivel), ch, cor(h, .6, .34 * luz))
        if self.esponja is not None:
            y = CHAO / 2 + math.sin(self.t * 9) * CHAO * .3
            self._figura(r, [".---.", "|:.:|", "`---'"], self.esponja, y - 1.5, .13, .7)

    def _de_ponta(self, r, p, luz):
        linha = p.linhas(self.terminal)[0]
        n = len(linha)
        passo = .55 * (1.0 if self.terminal else p.tam)
        for i, ch in enumerate(linha):        # rabo em cima, cabeca embaixo
            if ch == " ":
                continue
            ch = ("-" if p.dormindo else "°") if ch == "°" else ch.translate(DE_PONTA)
            c = cor(.55, .4, .97) if ch in "°-" else cor(p.matiz + .13 * (1 - i / n), .5, .58 * luz)
            r.car(p.x + math.sin(self.t * 1.3 + i * .4) * .08, p.y + (i - (n - 1) / 2) * passo, ch, c, p.tam, True)

    def _desenhar_peixe(self, r, p, luz, halo=False):
        arte = p.linhas(self.terminal)
        n, alt = len(arte[0]), len(arte)
        medusa = p.especie == "medusa"
        virado = p.lado < 0 and not medusa
        if p.especie == "nautilo":            # nada de re: a concha vai na frente
            virado = p.lado > 0
        if p.especie == "celacanto" and self.t < p.de_ponta:
            return None if halo else self._de_ponta(r, p, luz)
        if self.no_tunel(p):                  # dentro do tunel: so o olho aparece no escuro
            if not halo and not p.dormindo:
                r.car(p.x + p.lado * p.meio(self.terminal) * .5, p.y, "°", cor(p.matiz, .7, .7 * luz), 1.0, True)
            return None
        giro = 1 if medusa else max(.35, abs(p.lado))
        passo = (1.0 if self.terminal else p.tam) * giro
        desce = 1.0 if self.terminal else p.tam * .95
        sat = (.35 + .65 * min(1, p.saciedade / 35)) * (1 - .4 * p.velhice())   # fome e idade desbotam
        # espreguicando ao acordar: o corpo treme rapido por um instante
        tremor = .12 * math.sin(self.t * 48) if p.acordando > 1.0 else 0.0
        olho = ("-" if p.dormindo or p.pisca < 0 else self.olho_acordando(p) if p.acordando > 0
                else "°" if p.saciedade > 15 else ".")
        if self.terminal:
            passo, virado = 1.0, (p.vx < 0 if abs(p.vx) > .5 else virado) and not medusa
        sentido = -1 if virado else 1
        rapidez = min(1.0, math.hypot(p.vx, p.vy) / 8)
        amp = 0 if self.terminal or alt > 1 else .2 * p.tam * (.6 + .6 * rapidez)
        segue = alt == 1 and not self.terminal         # o corpo acompanha a curva da cabeca
        matiz, faixa = (p.matiz + self.t * .12, .6) if p.lendario else (p.matiz, .13)
        # boca: o primeiro > < ou ) depois do olho; ao mastigar ela abre e fecha
        boca = None
        if p.mastiga > 0 and not medusa and int(p.mastiga * 9) % 2 == 0:
            for j, linha in enumerate(arte):
                k = linha.find("°")
                if k >= 0:
                    i = next((i for i in range(k + 1, len(linha)) if linha[i] in "<>)"), None)
                    boca = (j, i) if i is not None else None
                    break
        if medusa and self.noite:
            luz = 1.05 + .15 * math.sin(self.t * 2)     # brilha no escuro
        for j, linha in enumerate(arte):
            for i, ch in enumerate(linha):              # i = 0 e o rabo
                if ch == " " or (p.em_casa and p.especie == "moreia" and i < n - 4):
                    continue                            # a moreia na toca: so a cabeca aparece
                rabo = 1 - i / (n - 1) if alt == 1 else j / alt
                onda = math.sin(p.fase_nado * 1.6 + rabo * 3.2) * amp * (.15 + rabo)
                if segue:
                    onda += limitar(self.altura_passada(p, rabo * n * .045) - p.y, -1.5, 1.5)
                balanco = math.sin(self.t * 2.2 + j) * .12 * j if alt > 2 and not p.inflado else 0
                if (j, i) == boca:
                    ch = "="
                if ch == "°":
                    ch, c = olho, cor(.55, .4, .97)
                elif p.especie == "palhaco" and ch == "|":
                    c = cor(.55, .25, .9 * luz)         # listras brancas
                else:
                    h0, s0, l0 = (matiz + rabo * faixa, 1.0, .6) if p.lendario else p.cor_de(rabo)
                    # o brilho corre pelo corpo em 5 tons: cada troca de cor e uma chamada ao Tk
                    brilho = round(2 * math.sin(self.t * 3 - i * .8)) / 2
                    c = cor(h0, sat * s0, (l0 + .08 * brilho) * luz)
                x = p.x + (i - (n - 1) / 2) * passo * sentido + balanco + tremor
                y = p.y + onda + self.som * .9 * math.sin(self.t * 7 + p.matiz * 6) + (j - (alt - 1) / 2) * desce
                ch = ch.translate(ESPELHO) if virado else ch
                if halo:
                    r.car(x, y, ch, cor(p.cor_de(rabo)[0] if not p.lendario else matiz + rabo * faixa, .85,
                                        .17 * min(luz, 1)), p.tam * 1.45)
                    continue
                r.car(x, y, ch, c, p.tam, True)
                if p.fase >= 3 and not self.terminal and alt == 1 and i == n // 2 and p.especie != "cascudo":
                    h2, s2, l2 = p.cor_de(.5)
                    c2 = cor(h2 + .06, sat * s2, (l2 - .05) * luz)
                    r.car(x, y - .55 * p.tam, "\\" if virado else "/", c2, p.tam * .6, True)
                    r.car(x, y + .6 * p.tam, "/" if virado else "\\", c2, p.tam * .5, True)
        if p.lendario and not halo and int(self.t * 2 + p.matiz * 9) % 3 == 0:
            r.car(p.x + math.sin(self.t * 3) * p.meio(self.terminal), p.y - p.alto() - .4, "*", cor(.14, .9, .75))


# celacanto de cabeca para baixo: o corpo vira uma coluna
DE_PONTA = str.maketrans({">": "v", "=": "|", "{": "~", "}": "~", ":": ":"})


# 3x5 pontinhos para cada digito
DIGITOS = {
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111",
    "3": "111001111001111", "4": "101101111001001", "5": "111100111001111",
    "6": "111100111101111", "7": "111001001001001", "8": "111101111101111",
    "9": "111101111001111"}


# ------------------------------------------------- modo area de trabalho (Tk)
CHAVE = "#02060c"                     # cor que o Windows torna transparente
PAINEL = "#0b1a2b"


# ordem de baixo para cima das secoes do desenho
# camadas cheias de letras paradas ou quase: viram linhas inteiras (ver Tela._juntar)
LOTES = {"superficie", "algas", "chao", "epoca", "figuras", "sujeira"}

CAMADAS = ["raios", "superficie", "particulas", "chuva", "epoca", "relogio", "visita", "algas", "anel",
           "figuras", "ovo", "comida", "bolhas", "ondas", "brilho", "peixes", "placa", "sujeira",
           "efeitos", "textos", "chao", "bola", "avisos"]


class Tela:
    """Desenha no Canvas reaproveitando os mesmos itens a cada quadro.

    Cada parte do cenario tem sua propria secao de itens. Assim, quando uma
    bolha some, so os itens das bolhas mudam: o resto da tela fica quieto e o
    Tk nao precisa redesenhar o que nao mudou (isso pesava muito no Windows).
    """

    def __init__(self, cv, familia, px, tag="cena"):
        self.cv, self.familia, self.tag = cv, familia, tag
        self.px, self.rel_a = px, 2.5         # rel_a = altura do relogio, em linhas
        self.cw, self.ch = self.px * .56, self.px * 1.08
        try:                                  # a largura real da letra: as linhas juntadas precisam dela
            import tkinter.font as tkfont
            f = tkfont.Font(root=cv, family=familia, size=-max(6, round(px)))
            self.cw = f.measure("0" * 64) / 64 or self.cw
        except Exception:
            pass
        self.secoes, self.cresceu, self.marcos = {}, False, None
        self.lotes, self.buf = set(), []      # camadas desenhadas como linhas inteiras
        self.secao("")

    def apagar(self):
        for sec in self.secoes.values():
            for item in sec[0]:
                self.cv.delete(item)
        for m in (self.marcos or {}).values():
            self.cv.delete(m)
        self.secoes, self.marcos = {}, None
        self.secao("")

    def preparar(self):
        """Um marco vazio por camada, na ordem de CAMADAS. Item novo entra logo
        abaixo do marco da sua camada: sem reordenar a tela inteira (isso travava)."""
        self.marcos = {nome: self.cv.create_text(0, 0, text="", tags=(self.tag,)) for nome in CAMADAS}

    def _marco(self, nome):
        m = self.marcos.get(nome)
        if m is None:                         # secao fora de CAMADAS: fica no fundo
            m = self.marcos[nome] = self.cv.create_text(0, 0, text="", tags=(self.tag,))
            self.cv.tag_lower(m, self.marcos[CAMADAS[0]])
        return m

    def _novo(self, item):
        if self.marcos is None:
            self.cresceu = True
        else:
            self.cv.tag_lower(item, self._marco(self.nome))

    def secao(self, nome):
        if self.buf:
            self._juntar()
        if nome not in self.secoes:
            # itens, estado de cada item, quantos usados, e para coisas que nascem e morrem
            # (gotas, respingos, bolhas): o lugar fixo de cada uma, os lugares livres e as vistas agora
            self.secoes[nome] = [[], [], 0, {}, [], set()]
        self.s, self.nome = self.secoes[nome], nome

    def total(self):
        return sum(len(v[0]) for v in self.secoes.values())

    def _por(self, x, y, txt, c, px, negrito, anc, i=None):
        itens, estado = self.s[0], self.s[1]
        if i is None:
            i = self.s[2]
            self.s[2] += 1
        if not txt:                           # vazio: guarda o lugar sem mexer no Tk
            if i == len(itens):
                itens.append(self.cv.create_text(0, 0, text="", tags=(self.tag, self.tag + ":" + self.nome)))
                estado.append((0, 0, "", "", None, "center"))
                self._novo(itens[-1])
            elif estado[i][2]:
                self.cv.itemconfigure(itens[i], text="")
                estado[i] = estado[i][:2] + ("",) + estado[i][3:]
            return
        fonte = (self.familia, -max(6, round(px)), "bold" if negrito else "normal")
        x, y = round(x), round(y)
        novo = (x, y, txt, c, fonte, anc)
        if i == len(itens):
            itens.append(self.cv.create_text(x, y, text=txt, fill=c, font=fonte, anchor=anc,
                                             tags=(self.tag, self.tag + ":" + self.nome)))
            estado.append(novo)
            self._novo(itens[-1])
            return
        velho, item = estado[i], itens[i]
        if novo == velho:
            return
        if velho[:2] != novo[:2]:
            self.cv.coords(item, x, y)
        if velho[2:] != novo[2:]:                 # so o que mudou: a fonte custa caro no Windows
            mudou = {k: v for k, a, v in zip(("text", "fill", "font", "anchor"), velho[2:], novo[2:]) if a != v}
            self.cv.itemconfigure(item, **mudou)
        estado[i] = novo

    def car(self, x, y, ch, c, tam=1.0, negrito=False):
        if self.nome in self.lotes:
            if ch:
                self.buf.append((x * self.cw, y * self.ch, ch, c, tam, negrito))
            return
        self._por(x * self.cw, y * self.ch, ch, c, self.px * tam, negrito, "center")

    def _juntar(self):
        """Junta as letras soltas da camada em linhas: uma linha por altura e cor.

        No Windows o Tk repinta cada item da janela a cada quadro (as ondas e a
        chuva mexem na largura toda), e o custo e por item, nao por letra:
        mil letras soltas custam ~11 ms; duzentas linhas de cem letras, ~4 ms."""
        buf, self.buf = self.buf, []
        cw, grupos = self.cw, {}
        for x, y, ch, c, tam, negrito in buf:
            if tam != 1.0:                    # tamanho diferente nao alinha na linha: fica
                c = c, tam                    # numa linha propria
            col = math.floor(x / cw + .5)
            fase = round(x - col * cw)        # deslocamento em pixels dentro da coluna
            g = grupos.setdefault((round(y), c, negrito, fase), {})
            g[col] = ch
        # cada linha (altura, cor) fica sempre no mesmo item; linha que sumiu cede o item
        # para uma nova no mesmo quadro, sem apagar e reescrever
        mapa, livres, vistas = self.s[3], self.s[4], self.s[5]
        for chave in [k for k in mapa if k not in grupos and k not in vistas]:
            livres.append(mapa.pop(chave))
        for chave, letras in grupos.items():
            y, c, negrito, fase = chave
            tam = 1.0
            if isinstance(c, tuple):
                c, tam = c
            ini, fim = min(letras), max(letras)
            if tam != 1.0:
                for k, ch in letras.items():
                    self._por(k * cw + fase, y, ch, c, self.px * tam, negrito, "center", self._lugar(chave + (k,)))
                continue
            linha = [" "] * (fim - ini + 1)   # preenche so as colunas com letra (o resto e espaco)
            for k, ch in letras.items():
                linha[k - ini] = ch
            texto = "".join(linha)
            self._por(ini * cw + fase - cw / 2, y, texto, c, self.px, negrito, "w", self._lugar(chave))
        itens, estado = self.s[0], self.s[1]
        for i in livres:                      # sobrou item sem linha: some
            if estado[i][2]:
                self.cv.itemconfigure(itens[i], text="")
                estado[i] = estado[i][:2] + ("",) + estado[i][3:]

    def car_fixo(self, chave, x, y, ch, c, tam=1.0, negrito=False):
        """Como car, mas cada chave (uma gota, um respingo) fica sempre no mesmo item.
        Na lista, quando a primeira gota morre todas as outras mudariam de item,
        e cada uma custaria uma chamada ao Tk por quadro."""
        self._por(x * self.cw, y * self.ch, ch, c, self.px * tam, negrito, "center", self._lugar(chave))

    def _lugar(self, chave):
        mapa, livres = self.s[3], self.s[4]
        i = mapa.get(chave)
        if i is None:
            i = mapa[chave] = livres.pop() if livres else len(self.s[0])
        self.s[5].add(chave)
        return i

    def txt(self, x, y, s, c):
        self._por(x * self.cw, y * self.ch, s, c, self.px, True, "w")

    REL_L = 19                            # largura do relogio, em caracteres

    def canto_relogio(self, fx, fy):
        """Onde comeca o relogio; por ser fracao, acompanha o tamanho do aquario."""
        return (1 + fx * max(0, LARGURA - 2 - self.REL_L),
                2.5 + fy * max(0, CHAO - 3.2 - self.rel_a))

    def relogio(self, hhmm, t, luz, fx, fy, linhas=(), coberto=lambda x, y: False):
        x0, y0 = self.canto_relogio(fx, fy)
        for i, l in enumerate(linhas):        # foco e clima, embaixo da hora
            self.txt(x0 + 9.5 - len(l) / 2, y0 + (3.4 if hhmm else .3) + i, l, cor(.5 + i * .08, .6, .72 * luz))
        for k, d in enumerate(hhmm):
            if d == ":":
                for y in (.6, 1.8):
                    self.car(x0 + 9.5, y0 + y, "" if coberto(x0 + 9.5, y0 + y) else "•", cor(.55, .3, .8 * luz))
                continue
            px = x0 + (0, 4.6, 0, 11.4, 16)[k]
            for i, b in enumerate(DIGITOS[d]):
                if b == "1":
                    cx = px + i % 3 * 1.2
                    if coberto(cx, y0 + i // 3 * .62):
                        self.car(cx, 0, "", "")   # escondido: guarda o lugar
                        continue
                    self.car(cx, y0 + i // 3 * .62, "•",
                             cor((cx - x0) / 35 + .27 - t * .02, .75, .68 * luz))

    def fim(self):
        if self.buf:
            self._juntar()
        for itens, estado, n, mapa, livres, vistas in self.secoes.values():
            if mapa:                          # secao de lugares fixos: libera quem nao apareceu
                for chave in [k for k in mapa if k not in vistas]:
                    i = mapa.pop(chave)
                    livres.append(i)
                    if estado[i][2]:
                        self.cv.itemconfigure(itens[i], text="")
                        estado[i] = estado[i][:2] + ("",) + estado[i][3:]
                vistas.clear()
                continue
            for i in range(n, len(itens)):
                if estado[i][2]:
                    self.cv.itemconfigure(itens[i], text="")
                    estado[i] = estado[i][:2] + ("",) + estado[i][3:]
        for v in self.secoes.values():
            v[2] = 0
        if self.cresceu:                      # itens novos nascem por cima: reordena as camadas
            self.cresceu = False
            for nome in sorted(self.secoes, key=lambda k: CAMADAS.index(k) if k in CAMADAS else -1):
                self.cv.tag_raise(self.tag + ":" + nome)
        self.secao("")


class Win32:
    """As poucas chamadas do Windows usadas para por a janela no fundo."""
    TOPO, SEM_TOPO, FUNDO = -1, -2, 1
    DESKTOP = ("Progman", "WorkerW")
    NEUTRAS = ("Shell_TrayWnd", "Shell_SecondaryTrayWnd", "TkTopLevel", "#32768")

    def __init__(self, id_tk):
        import ctypes
        from ctypes import wintypes as w
        self.buf = ctypes.create_unicode_buffer(64)
        self.u = u = ctypes.WinDLL("user32")
        for nome, ret, args in (
                ("GetForegroundWindow", w.HWND, []),
                ("GetWindowThreadProcessId", w.DWORD, [w.HWND, ctypes.POINTER(w.DWORD)]),
                ("GetTopWindow", w.HWND, [w.HWND]),
                ("GetWindow", w.HWND, [w.HWND, w.UINT]),
                ("GetAncestor", w.HWND, [w.HWND, w.UINT]),
                ("IsWindowVisible", w.BOOL, [w.HWND]),
                ("FindWindowExW", w.HWND, [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR]),
                ("GetClassNameW", ctypes.c_int, [w.HWND, w.LPWSTR, ctypes.c_int]),
                ("GetWindowRect", w.BOOL, [w.HWND, ctypes.POINTER(w.RECT)]),
                ("SetWindowPos", w.BOOL, [w.HWND, w.HWND] + [ctypes.c_int] * 4 + [w.UINT])):
            f = getattr(u, nome)
            f.restype, f.argtypes = ret, args
        self.id_tk = id_tk

    def eu(self):
        return self.u.GetAncestor(self.id_tk, 2)        # janela externa do Tk

    def classe(self, h):
        return self.buf.value if h and self.u.GetClassNameW(h, self.buf, 64) else ""

    def classe_ativa(self):
        return self.classe(self.u.GetForegroundWindow())

    def ativa_cobre_tudo(self):
        """A janela em primeiro plano cobre o aquario inteiro (janela maximizada, jogo)?"""
        import ctypes
        from ctypes import wintypes as w
        a, b = w.RECT(), w.RECT()
        if not (self.u.GetWindowRect(self.u.GetForegroundWindow(), ctypes.byref(a))
                and self.u.GetWindowRect(self.eu(), ctypes.byref(b))):
            return False
        folga = 12                            # janelas maximizadas passam alguns pixels da tela
        return (a.left <= b.left + folga and a.top <= b.top + folga
                and a.right >= b.right - folga and a.bottom >= b.bottom - folga)

    def ativa_e_nossa(self):
        """A janela em primeiro plano e deste programa (menu, caixa de dialogo...)?"""
        import ctypes
        pid = ctypes.c_ulong(0)
        self.u.GetWindowThreadProcessId(self.u.GetForegroundWindow(), ctypes.byref(pid))
        return pid.value == os.getpid()

    def desktop_acima(self):
        """A area de trabalho (a que tem os icones) esta na frente do aquario?"""
        u, eu, h = self.u, self.eu(), self.u.GetTopWindow(None)
        for _ in range(3000):
            if not h or h == eu:
                return False
            if (self.classe(h) in self.DESKTOP and u.IsWindowVisible(h)
                    and u.FindWindowExW(h, None, "SHELLDLL_DefView", None)):
                return True
            h = u.GetWindow(h, 2)
        return False

    def mover(self, camada):
        # 0x13 = sem mudar tamanho, sem mudar posicao, sem roubar o foco
        self.u.SetWindowPos(self.eu(), camada, 0, 0, 0, 0, 0x13)


class Maquina:
    """Sinais do Windows aos quais o aquario reage.

    Le apenas niveis: ha quanto tempo houve atividade, quanto a CPU e a memoria
    estao ocupadas, se o Windows diz que ha internet e o volume que esta saindo.
    Nao le teclas, nao grava audio e nao acessa a rede.
    """

    def __init__(self):
        import ctypes
        from ctypes import wintypes as w
        self.c = ctypes
        self.u, self.k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
        self.ole = ctypes.WinDLL("ole32")
        self.u.GetAsyncKeyState.argtypes, self.u.GetAsyncKeyState.restype = [ctypes.c_int], ctypes.c_short
        self.k.GetTickCount.restype = w.DWORD

        class Entrada(ctypes.Structure):
            _fields_ = [("tam", w.UINT), ("quando", w.DWORD)]

        class Memoria(ctypes.Structure):
            _fields_ = [("tam", w.DWORD), ("uso", w.DWORD)] + [("r%d" % i, ctypes.c_ulonglong) for i in range(7)]
        self.entrada, self.memoria = Entrada(), Memoria()
        self.entrada.tam, self.memoria.tam = ctypes.sizeof(Entrada), ctypes.sizeof(Memoria)
        self.tempos, self.apertado = None, True
        self.rede = self.medidor = None
        self.prox_rede = self.prox_medidor = 0.0
        self.quedas = 0
        self.ole.CoInitialize(None)

    # -- mouse e teclado
    def clicou(self):
        """Verdadeiro no instante em que um botao do mouse desce."""
        agora = any(self.u.GetAsyncKeyState(b) & 0x8000 for b in (1, 2))
        antes, self.apertado = self.apertado, agora
        return agora and not antes

    def ocioso(self):
        if not self.u.GetLastInputInfo(self.c.byref(self.entrada)):
            return 0.0
        return ((self.k.GetTickCount() - self.entrada.quando) & 0xFFFFFFFF) / 1000

    # -- desempenho
    def cpu(self):
        t = [self.c.c_ulonglong() for _ in range(3)]      # parado, nucleo, usuario
        if not self.k.GetSystemTimes(*map(self.c.byref, t)):
            return None
        novo = [x.value for x in t]
        velho, self.tempos = self.tempos, novo
        if not velho:
            return None
        parado, nucleo, usuario = (a - b for a, b in zip(novo, velho))
        total = nucleo + usuario                          # o nucleo ja inclui o tempo parado
        return limitar(1 - parado / total, 0, 1) if total > 0 else None

    def mem(self):
        ok = self.k.GlobalMemoryStatusEx(self.c.byref(self.memoria))
        return self.memoria.uso / 100 if ok else None

    # -- objetos COM, usados para internet e volume
    def _guid(self, texto):
        b = self.c.create_string_buffer(16)
        self.ole.CLSIDFromString(self.c.c_wchar_p(texto), b)
        return b

    def _chamar(self, obj, indice, *args):
        """Chama o metodo numero 'indice' da tabela do objeto."""
        c = self.c
        tabela = c.cast(obj, c.POINTER(c.POINTER(c.c_void_p))).contents
        f = c.WINFUNCTYPE(c.c_long, c.c_void_p, *[t for t, _ in args])(tabela[indice])
        return f(obj, *[v for _, v in args])

    def _criar(self, classe, interface):
        c, obj = self.c, self.c.c_void_p()
        r = self.ole.CoCreateInstance(self._guid(classe), None, c.c_ulong(23), self._guid(interface), c.byref(obj))
        return obj if r >= 0 and obj.value else None

    def _soltar(self, obj):
        if obj and obj.value:
            self._chamar(obj, 2)

    def online(self):
        """O que o proprio Windows sabe sobre a internet; nao gera trafego.
        So acusa queda depois de duas leituras seguidas."""
        agora = time.time()
        if agora < self.prox_rede:
            return self.quedas < 2
        self.prox_rede = agora + 8
        if not self.rede:
            self.rede = self._criar("{DCB00C01-570F-4A9B-8D69-199FDBA5723B}",
                                    "{DCB00000-570F-4A9B-8D69-199FDBA5723B}")
        v = self.c.c_short(-1)
        if not self.rede or self._chamar(self.rede, 11, (self.c.c_void_p, self.c.addressof(v))) < 0:
            self.quedas = 0                   # sem como saber, nao alarma
        else:
            self.quedas = 0 if v.value else self.quedas + 1
        return self.quedas < 2

    def som(self):
        """Volume de pico que esta saindo agora, de 0 a 1."""
        c, agora = self.c, time.time()
        if agora >= self.prox_medidor:        # refaz, pois a saida de som pode mudar
            self.prox_medidor = agora + 60
            self._soltar(self.medidor)
            self.medidor = self._abrir_medidor()
        if not self.medidor:
            return 0.0
        v = c.c_float(0)
        ok = self._chamar(self.medidor, 3, (c.c_void_p, c.addressof(v))) >= 0
        return limitar(v.value, 0, 1) if ok else 0.0

    def _abrir_medidor(self):
        c = self.c
        lista = self._criar("{BCDE0395-E52F-467C-8E3D-C4579291692E}", "{A95664D2-9614-4F35-A746-DE8DB63617E6}")
        if not lista:
            return None
        saida, medidor = c.c_void_p(), c.c_void_p()
        self._chamar(lista, 4, (c.c_int, 0), (c.c_int, 1), (c.c_void_p, c.addressof(saida)))
        if saida.value:
            iid = self._guid("{C02216F6-8C67-4B5B-9D00-D008E73E0064}")
            self._chamar(saida, 3, (c.c_void_p, c.addressof(iid)), (c.c_ulong, 23), (c.c_void_p, None),
                         (c.c_void_p, c.addressof(medidor)))
        self._soltar(saida)
        self._soltar(lista)
        return medidor if medidor.value else None


class MenuAquario:
    """Estrutura de um menu (rotulos, acoes e submenus), desenhada por Janela.desenhar_menu.

    O menu nativo do Windows fecha a cada clique; este fica aberto para
    marcar varias opcoes seguidas e so fecha com Esc, clicando fora ou
    numa opcao que abre outra janela.
    """

    def __init__(self, fecha=False):
        self.itens, self.fecha = [], fecha

    def add_command(self, label, command=None, state="normal", fecha=False):
        self.itens.append(("acao", label, command or (lambda: None), state, fecha or self.fecha))

    def add_cascade(self, label, menu, state="normal"):
        self.itens.append(("grupo", label, menu, state, False))

    def add_separator(self):
        self.itens.append(("linha", "", None, "disabled", False))

    @property
    def e(self):                              # (rotulo, acao ou submenu), usado nos testes
        return [(x[1], x[2]) for x in self.itens if x[0] != "linha"]


class Janela:
    BOTOES = []                           # montados em aplicar_idioma: (x, texto, acao)
    SETAS = ({"n": "size_ns", "s": "size_ns", "e": "size_we", "w": "size_we", "nw": "size_nw_se",
              "se": "size_nw_se", "ne": "size_ne_sw", "sw": "size_ne_sw"} if WINDOWS else
             {"n": "top_side", "s": "bottom_side", "e": "right_side", "w": "left_side",
              "nw": "top_left_corner", "se": "bottom_right_corner",
              "ne": "top_right_corner", "sw": "bottom_left_corner"})

    def __init__(self):
        import tkinter as tk
        from tkinter import font as tkfont
        self.tk = tk
        if WINDOWS:
            import ctypes
            try:                              # texto nitido em telas com zoom
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except (AttributeError, OSError):
                pass
        if not Janela.BOTOES:
            aplicar_idioma(IDIOMA)
        self.aq = Aquario()
        self.raiz = raiz = tk.Tk()
        raiz.withdraw()
        self.nitidas = False
        if self.aq.config["letras_nitidas"]:
            try:
                self.nitidas = letras_sem_suavizacao()
            except (OSError, ValueError, AttributeError):
                anotar_erro()
        raiz.title(tr("Aquário ASCII"))
        raiz.overrideredirect(True)
        familias = set(tkfont.families(raiz))
        self.familia = next((f for f in ("Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono")
                             if f in familias), "Courier")
        self.dpi = limitar(raiz.winfo_fpixels("1i") / 96, 1, 3)
        self.chave = CHAVE
        self.cv = tk.Canvas(raiz, highlightthickness=0, bd=0, bg=CHAVE)
        self.cv.pack(fill="both", expand=True)
        self.cv.bind("<ButtonPress-1>", self.apertou)
        self.cv.bind("<B1-Motion>", self.arrastou)
        self.cv.bind("<ButtonRelease-1>", self.soltou)
        self.cv.bind("<Control-MouseWheel>", self.ajustar_tamanho_painel)
        self.cv.bind("<Button-3>", lambda e: self.fechar_menu() if getattr(self, "menu_janela", None) else self.menu(e))
        self.cv.bind("<Motion>", self.seta)
        raiz.report_callback_exception = lambda tipo, erro, *r: (
            None if "application has been destroyed" in str(erro) else anotar_erro())   # fechando: ignora
        raiz.protocol("WM_DELETE_WINDOW", self.sair)
        self.acertar_autostart()
        self.arrasto, self.foco, self.oculto = None, self.aq.peixes[0], False
        self.mouse_dentro, self.novo_ret, self.seta_atual = False, None, ""
        self.movendo = None                   # "relogio" ou o enfeite que segue o mouse
        self.maquina, self.prox_leitura = None, 0.0
        self.atualizador = Atualizador()
        self.escondido, self.fotografando, self.gif, self.baixando = False, False, None, None
        self.janela_familia, self.placa_avisada = None, None
        self.icone = arquivo_icone()
        if self.icone:
            try:
                raiz.iconbitmap(default=str(self.icone))
            except tk.TclError:
                pass
        self.bandeja = None
        if WINDOWS:
            try:
                self.bandeja = Bandeja(self.icone, lambda: raiz.after(0, self.mostrar_esconder),
                                       lambda: raiz.after(0, self.menu_no_cursor),
                                       lambda i: raiz.after(0, self.atalho, i))
                self.bandeja.ligar_atalhos(self.aq.config["atalhos"])
            except (OSError, AttributeError, ValueError):
                anotar_erro()
                self.bandeja = None
        self.fps, self.custo, self.fps_real = self.aq.config["fps"], 0.0, 0.0
        self.atras = False
        self.vista, self.pagina, self.zonas = "aquario", 0, []   # painel: o que mostra e onde clicar
        self.marcas = []
        import gc
        gc.callbacks.append(self._coleta)
        if WINDOWS:                           # relogio do Windows com precisao de 1 ms
            try:
                import ctypes
                ctypes.WinDLL("winmm").timeBeginPeriod(1)
            except (OSError, AttributeError):
                pass
        if WINDOWS:
            try:
                self.maquina = Maquina()
            except (OSError, AttributeError):
                anotar_erro()
        self.montar()
        self.ajustar_chave()                  # ainda escondida: a captura pega so o papel de parede
        papel_de_parede_mudou()
        raiz.deiconify()
        self.camada()
        self.ultimo = self.prox_quadro = time.perf_counter()
        self.lento = self.rapido = 0.0
        self.quadro()

    # -- montagem
    def montar(self):
        cfg = self.aq.config
        self.cv.delete("all")
        self.mouse_dentro = None              # o painel recem-criado comeca escondido
        # a cena acompanha o zoom; botoes e painel tem sempre o mesmo tamanho
        self.tela = Tela(self.cv, self.familia, 15 * cfg["escala"] * self.dpi)
        self.tela.lotes = LOTES
        self.ui = Tela(self.cv, self.familia, 13 * self.dpi, "ui")
        self.barra, self.ordem = round(24 * self.dpi), None
        transparente = cfg["fundo"] == "transparente"
        if transparente:
            try:
                self.raiz.attributes("-transparentcolor", self.chave)
                self.cv.configure(bg=self.chave)
            except self.tk.TclError:          # so existe no Windows
                transparente = False
        elif WINDOWS:
            self.raiz.attributes("-transparentcolor", "")
        self.transparente = transparente
        try:
            self.raiz.attributes("-alpha", 1.0 if transparente else .93)
        except self.tk.TclError:
            pass
        ret = self.cv.create_rectangle
        _, _, cima, baixo, areia = TEMAS[cfg["tema"]]
        if cfg["agua"] == "doce":             # agua de rio: puxa para o verde
            def mistura(c, alvo):
                return tuple(round(a * .5 + b * .5) for a, b in zip(c, alvo))
            cima, baixo = mistura(cima, (8, 46, 34)), mistura(baixo, (4, 22, 14))
            areia = "#%02x%02x%02x" % mistura(tuple(int(areia[i:i + 2], 16) for i in (1, 3, 5)), (30, 22, 12))
        self.agua = [] if transparente else [
            ret(0, 0, 1, 1, width=0, fill="#%02x%02x%02x" % tuple(
                round(a + (b - a) * i / 23) for a, b in zip(cima, baixo)))
            for i in range(24)]
        self.chao = ret(0, 0, 1, 1, width=0, fill=areia)
        # placa atras do relogio enquanto ele e posicionado (o clique precisa de fundo)
        self.placa = ret(0, 0, 1, 1, width=0, fill="#17344d", state="hidden")
        self.tela.preparar()                  # cena acima do fundo...
        self.painel = ret(0, 0, 1, 1, width=0, fill=PAINEL, state="hidden", tags="ui")
        # moldura: 4 lados e 4 cantos, so aparece com o mouse em cima
        self.moldura = [ret(0, 0, 1, 1, width=0, fill="#2c5f86" if i < 4 else "#6fc3ef",
                            state="hidden", tags="ui") for i in range(8)]
        self.ui.preparar()                    # ...e textos do painel acima de tudo
        self.pui = None                       # textos do painel: tamanho proprio (Ajustes > Painel)
        if cfg["tam"]:
            w, h = (v * self.dpi for v in cfg["tam"])
        else:
            w = LARGURA_INICIAL * self.tela.cw
            h = (CHAO_INICIAL + .9) * self.tela.ch + self.barra
        a, b, c, d = self.todos_monitores()
        mw, mh = self.minimo()
        self.w, self.h = round(limitar(w, mw, max(mw, c - a))), round(limitar(h, mh, max(mh, d - b)))
        self.dimensionar(*self.posicao(), self.w, self.h)

    def minimo(self):
        """Menor tamanho em que cabem os botoes e um peixe adulto."""
        return (round(max(290 * self.dpi, 20 * self.tela.cw)),
                round(max(150 * self.dpi, 7.9 * self.tela.ch + self.barra)))

    def dimensionar(self, x, y, w, h):
        """Aplica posicao e tamanho (em pixels) sem recriar o desenho."""
        global LARGURA, CHAO
        self.w, self.h = w, h
        cw, ch, cv = self.tela.cw, self.tela.ch, self.cv
        LARGURA = min(w / cw, MAX_COLUNAS)
        CHAO = (h - self.barra) / ch - .9
        for i, item in enumerate(self.agua):
            cv.coords(item, 0, h * i / 24, w, h * (i + 1) / 24 + 1)
        cv.coords(self.chao, 0, CHAO * ch, w, h)
        self.py = 1.4 * ch
        self.criar_pui()
        self.pcol = min(w / self.pui.cw, 54)
        self.ajustar_painel()
        g, k = round(4 * self.dpi), round(12 * self.dpi)
        for item, r in zip(self.moldura, (
                (0, 0, w, g), (0, h - g, w, h), (0, 0, g, h), (w - g, 0, w, h),
                (0, 0, k, k), (w - k, 0, w, k), (0, h - k, k, h), (w - k, h - k, w, h))):
            cv.coords(item, *r)
        self.raiz.geometry("%dx%d+%d+%d" % (w, h, x, y))

    PAINEL_COLS = 48                          # largura que o painel pede, em letras

    def criar_pui(self):
        """Tela do painel no tamanho escolhido, encolhendo se nao couber no aquario."""
        base = 13 * self.dpi * self.aq.config["painel_tam"]
        livre = self.h - self.barra - self.py
        cabe_alto = livre / ((6 * 1.2 + .6) * 1.08)          # 6 linhas, a vista mais alta
        cabe_largo = self.w / (self.PAINEL_COLS * .62)
        px = round(max(8 * self.dpi, min(base, cabe_alto, cabe_largo)), 1)
        if self.pui and self.pui.px == px:
            return
        if self.pui:
            self.pui.apagar()
        self.pui = Tela(self.cv, self.familia, px, "ui")
        self.pui.preparar()

    def peixe_do_mouse(self):
        """Peixe sob o mouse (o painel mostra os dados dele enquanto o mouse estiver em cima)."""
        h = getattr(self, "hover", None)
        return h[0] if h and isinstance(h[0], Peixe) and h[0] in self.aq.peixes else None

    def planta_do_mouse(self):
        h = getattr(self, "hover", None)
        return h[0] if h and isinstance(h[0], dict) and h[0] in self.aq.plantas else None

    def contar_linhas(self):
        vista = getattr(self, "vista", "aquario")
        if self.peixe_do_mouse() or (vista == "peixe" and self.foco in self.aq.peixes):
            return 4
        if self.planta_do_mouse():
            return 3
        if vista == "lista":
            return 1 + self.linhas_lista()[0]
        return 3 + bool(self.aq.config["cidade"]) + (self.aq.cpu is not None)

    def linhas_lista(self):
        """(linhas por pagina, colunas, peixes por pagina) da lista de peixes."""
        livre = (self.h - self.barra - self.py) / (1.2 * self.pui.ch) - 1.6
        estreita = 15 if len(self.aq.peixes) > 12 else 23      # com muitos peixes, colunas mais estreitas
        colunas = max(1, min(3, int((self.pcol - 1) // estreita)))
        linhas = max(1, min(math.ceil(len(self.aq.peixes) / colunas), int(livre)))
        return linhas, colunas, linhas * colunas

    def ajustar_painel(self):
        self.plinhas = self.contar_linhas()
        self.pfim = self.py + (.3 + 1.2 * self.plinhas) * self.pui.ch
        self.cv.coords(self.painel, 0, self.py, self.pcol * self.pui.cw, self.pfim)

    def area(self):
        """Area util do monitor principal (sem a barra de tarefas)."""
        if WINDOWS:
            import ctypes
            from ctypes import wintypes
            r = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(r), 0):
                return r.left, r.top, r.right, r.bottom
        return 0, 0, self.raiz.winfo_screenwidth(), self.raiz.winfo_screenheight()

    def todos_monitores(self):
        if WINDOWS:
            import ctypes
            m = ctypes.windll.user32.GetSystemMetrics
            return m(76), m(77), m(76) + m(78), m(77) + m(79)
        return self.area()

    def posicao(self):
        pos = self.aq.config["pos"]
        if pos:
            a, b, c, d = self.todos_monitores()
            return limitar(pos[0], a, max(a, c - self.w)), limitar(pos[1], b, max(b, d - self.h))
        return self.canto("direita", "baixo")

    def canto(self, lado, altura):
        a, b, c, d = self.area()
        return (c - self.w - 8 if lado == "direita" else a + 8,
                d - self.h if altura == "baixo" else b + 8)

    def ir_para(self, lado, altura):
        x, y = self.canto(lado, altura)
        self.aq.config["pos"] = [x, y]
        self.raiz.geometry("+%d+%d" % (x, y))
        self.aq.salvar()

    def camada(self):
        topo = bool(self.aq.config["topo"])
        self.erguido = False
        self.raiz.attributes("-topmost", topo)
        if not topo:
            self.so_area_de_trabalho()

    def so_area_de_trabalho(self):
        """Mantem o aquario atras de todos os programas, mas a vista no Win+D.

        No Win+D o Windows ergue a propria area de trabalho e cobre quem estava
        no fundo; so nesse caso o aquario sobe junto, ate um programa abrir.
        """
        if not WINDOWS:
            return self.raiz.lower()
        if not hasattr(self, "win"):
            self.win = Win32(self.raiz.winfo_id())
        if self.win.ativa_e_nossa():
            self.atras = False
            return    # menu ou janela do aquario aberto: empurrar para o fundo levaria o menu junto
        classe = self.win.classe_ativa()
        # programa na frente cobrindo o aquario todo: ninguem ve, entao nao desenha
        atras = bool(classe) and classe not in Win32.DESKTOP + Win32.NEUTRAS and self.win.ativa_cobre_tudo()
        if atras != self.atras:
            self.atras = atras
            if not atras:
                self.ultimo = self.prox_quadro = time.perf_counter()
        if classe in Win32.DESKTOP:
            if self.erguido or self.win.desktop_acima():
                self.erguido = True
                return self.win.mover(Win32.TOPO)
        elif self.erguido and (not classe or classe in Win32.NEUTRAS):
            return                            # barra de tarefas ou o proprio aquario
        if self.erguido:
            self.erguido = False
            self.win.mover(Win32.SEM_TOPO)
        self.win.mover(Win32.FUNDO)

    # -- mouse
    def celula(self, e):
        return e.x / self.tela.cw, e.y / self.tela.ch

    def borda(self, e):
        """Qual borda ou canto esta sob o mouse: "", "n", "se", "w"..."""
        if self.aq.config["travado"]:
            return ""
        g, k = 5 * self.dpi, 12 * self.dpi
        x, y, w, h = e.x, e.y, self.w, self.h
        if min(x, w - 1 - x) < k and min(y, h - 1 - y) < k:
            return ("n" if y < k else "s") + ("w" if x < k else "e")
        return "n" if y < g else "s" if y >= h - g else "w" if x < g else "e" if x >= w - g else ""

    def seta(self, e):
        b = self.SETAS.get(self.borda(e), "")
        if b != self.seta_atual:
            self.seta_atual = b
            self.cv.configure(cursor=b)

    def mover_relogio(self):
        self.aq.config["relogio"] = True
        self.movendo = "relogio"

    def seguir_mouse(self, x, y):
        """O relogio ou o enfeite acompanha o mouse (em caracteres) ate o clique."""
        t, aq = self.tela, self.aq
        if self.movendo == "relogio":
            fx = (x - t.REL_L / 2 - 1) / max(.1, LARGURA - 2 - t.REL_L)
            fy = (y - t.rel_a / 2 - 2.5) / max(.1, CHAO - 3.2 - t.rel_a)
            aq.config["pos_relogio"] = [round(limitar(fx, 0, 1), 3), round(limitar(fy, 0, 1), 3)]
            a, b = t.canto_relogio(*aq.config["pos_relogio"])
            ret = a - 1, b - .7, a + t.REL_L, b + t.rel_a + .7
        elif self.movendo == "semente":
            aq.semente_mao = (x, y)           # a semente aparece na ponta do mouse
            ret = x - 1, CHAO - 3, x + 1, CHAO
        else:
            larg = len(ENFEITES[self.movendo][3][0])
            aq.enfeites[self.movendo]["x"] = round(
                limitar((x - larg / 2) / max(.1, LARGURA - larg), 0, 1), 3)
            c = aq.x_enfeite(self.movendo)    # a placa vai do topo ao chao: facil de clicar
            ret = c - larg / 2, 0, c + larg / 2, CHAO
        self.cv.coords(self.placa, ret[0] * t.cw, ret[1] * t.ch, ret[2] * t.cw, ret[3] * t.ch)

    def relogio_coberto(self):
        """O painel de status esta na frente do relogio?"""
        x, y = self.tela.canto_relogio(*self.aq.config["pos_relogio"])
        return ((y - .5) * self.tela.ch < self.pfim
                and (x - .5) * self.tela.cw < self.pcol * self.pui.cw)

    def apertou(self, e):
        if getattr(self, "menu_janela", None):   # clique fora do menu so o fecha
            self.arrasto = None
            return self.fechar_menu()
        if self.movendo:                      # este clique larga o que estava no mouse
            if self.movendo == "semente":
                self.aq.plantar(*self.celula(e))
                self.aq.semente_mao = None
            self.movendo = None
            self.aq.salvar()
            return
        x, y = self.celula(e)
        borda = self.borda(e)
        no_painel = self.no_painel(e)
        peixe = None if borda or no_painel or y >= CHAO else self.aq.perto(x, y)
        self.arrasto = [e.x_root, e.y_root, self.raiz.winfo_x(), self.raiz.winfo_y(), False,
                        borda, self.w, self.h, peixe]

    def esticar(self, dx, dy):
        """Novo retangulo: o lado oposto ao que o mouse puxa fica parado."""
        _, _, x, y, _, b, w, h, _ = self.arrasto
        e, t, d, f = self.todos_monitores()
        mw, mh = self.minimo()
        nw = limitar(w + (dx if "e" in b else -dx if "w" in b else 0), mw, max(mw, d - e))
        nh = limitar(h + (dy if "s" in b else -dy if "n" in b else 0), mh, max(mh, f - t))
        self.novo_ret = (x + w - nw if "w" in b else x, y + h - nh if "n" in b else y, nw, nh)

    def aplicar_ret(self):
        if self.novo_ret:
            self.dimensionar(*self.novo_ret)
            self.novo_ret = None

    def guardar_tamanho(self):
        self.aq.config["tam"] = [round(self.w / self.dpi), round(self.h / self.dpi)]

    def arrastou(self, e):
        a = self.arrasto
        if a and a[8]:                        # leva o peixe junto com o mouse
            p = a[8]
            if a[4] or abs(e.x_root - a[0]) + abs(e.y_root - a[1]) > 4:
                if not a[4]:                  # acabou de ser pego: um sustinho
                    self.aq.acordar(p, por=90)
                    self.aq.confiar(p, -1.5)
                    self.aq.emote(p, "o_O", .12, sempre=True)
                a[4], p.preso = True, True
                x, y = self.celula(e)
                meio = p.meio()
                x = limitar(x, meio + .4, max(meio + .5, LARGURA - meio - .4))
                y = limitar(y, 1.6 + p.alto(), max(1.7 + p.alto(), CHAO - .2 - p.alto()))
                if abs(x - p.x) > .05:
                    p.virando = math.copysign(1, x - p.x)
                p.vx, p.vy = (x - p.x) * 20, (y - p.y) * 20
                p.x, p.y = x, y
            return
        if a and not self.aq.config["travado"] and (a[4] or abs(e.x_root - a[0]) + abs(e.y_root - a[1]) > 6):
            a[4] = True
            if a[5]:                          # aplicado uma vez por quadro
                return self.esticar(e.x_root - a[0], e.y_root - a[1])
            self.raiz.geometry("+%d+%d" % (a[2] + e.x_root - a[0], a[3] + e.y_root - a[1]))

    def soltou(self, e):
        a = self.arrasto
        if not a:
            return
        if a[8] and a[4]:                     # soltou o peixe que estava levando
            p = a[8]
            p.preso, self.arrasto = False, None
            p.vx, p.vy = limitar(p.vx, -12, 12), limitar(p.vy, -6, 6)
            p.humor = min(100, p.humor + 1)
            self.aq.emote(p, "\\o/", .55, sempre=True)
            self.aq.marcar_feito("passeio")
            return
        if a[5] and a[4]:
            self.esticar(e.x_root - a[0], e.y_root - a[1])
            self.aq.config["pos"] = list(self.novo_ret[:2])
            self.aplicar_ret()
            self.guardar_tamanho()
            self.aq.salvar()
        self.arrasto = None
        if a[5]:
            return
        if a[4]:
            self.aq.config["pos"] = [a[2] + e.x_root - a[0], a[3] + e.y_root - a[1]]
            self.aq.salvar()
            return
        if self.no_painel(e):                 # botoes e nomes do painel
            return self.clicar_painel(e)
        x, y = self.celula(e)
        if y >= CHAO:
            ux = e.x / self.ui.cw
            for bx, nome, acao in self.BOTOES:
                if e.y >= self.h - self.barra and bx - .4 <= ux <= bx + len(nome) + .4:
                    return self.botao(acao, e)
            return
        if self.aq.pegar_moeda(x, y) or self.aq.pegar_perola(x, y) or self.aq.pegar_ovinho(x, y):
            return
        pl = self.aq.placa
        if pl and abs(x - pl["peixe"].x) < len(pl["texto"]) / 2 + 3 and abs(y - pl["peixe"].y) < pl["peixe"].alto() + 2.5:
            self.aq.placa = None              # leu o lembrete: o peixe guarda a placa
            return
        v, p = self.aq.garrafa(), self.aq.perto(x, y)
        if v and abs(x - v["x"]) < 8 and abs(y - v["y"] - 1.5) < 2.5:
            self.aq.abrir_garrafa()
        elif p:
            ult = getattr(self, "ult_clique", (None, 0.0))
            self.ult_clique = (p, time.time())
            if ult[0] is p and time.time() - ult[1] < .45:     # clique duplo: salto
                self.aq.truque(p, "salto")
                return
            self.foco = p
            self.aq.carinho(p)
        else:
            self.aq.alimentar(x)

    def botao(self, nome, e):
        if nome == "alimentar":
            self.aq.alimentar()
        elif nome == "carinho":               # na vista do peixe, nele; senao, no mais carente
            self.aq.carinho(self.foco if getattr(self, "vista", "") == "peixe" else None)
        elif nome == "menu":
            self.menu(e)
        else:
            self.aq.redimensionar(self.foco, .1 if nome == "+" else -.1)

    # -- menu
    def cancelar_semente(self):
        """Desistiu de plantar: a semente volta a ser moeda."""
        if self.movendo == "semente":
            self.movendo = None
            self.aq.semente_mao = None
            self.aq.moedas += PRECO_SEMENTE
            self.aq.avisar(tr("Semente devolvida: +$%d") % PRECO_SEMENTE)
            self.aq.salvar()
            return True
        return False

    def menu(self, e, caminho=None):
        """Monta o menu. Com caminho (indices dos submenus abertos), redesenha no lugar."""
        aq, cfg = self.aq, self.aq.config
        p = self.foco
        if caminho is None and self.cancelar_semente():     # botao direito com a semente: desiste
            return
        planta = None
        if e is not None and caminho is None:
            try:
                planta = aq.planta_em(*self.celula(e))
            except (AttributeError, TypeError):
                planta = None
        self.planta_menu = planta if caminho is None else getattr(self, "planta_menu", None)

        def liga(chave, a=True, b=False):
            return lambda: self.mudar(chave, b if cfg[chave] == a else a)

        def grupo(pai=None, titulo=None, estado="normal", fecha=False):
            g = MenuAquario(fecha)
            if titulo:
                pai.add_cascade(label="    " + tr(titulo), menu=g, state=estado)
            return g

        # letra de largura fixa: as marcas ficam alinhadas em coluna
        def item(menu, texto, acao, estado="normal", fecha=False):
            menu.add_command(label="    " + tr(texto), command=acao, state=estado, fecha=fecha)

        def caixa(menu, texto, ligado, acao, estado="normal"):
            menu.add_command(label=("[x] " if ligado else "[ ] ") + tr(texto), command=acao or (lambda: None),
                             state=estado)

        def escolha(menu, texto, atual, acao):
            menu.add_command(label=("(o) " if atual else "( ) ") + tr(texto), command=acao)

        def preco(menu, texto, valor, acao, pode=True):
            menu.add_command(label="    %s ($%d)" % (tr(texto), valor), command=acao,
                             state="normal" if pode and aq.moedas >= valor else "disabled")

        solto = "disabled" if cfg["travado"] else "normal"
        m = grupo()
        m.add_command(label="><> %s, %s" % (p.nome, FASES[p.fase][1]), state="disabled")
        m.add_separator()

        # -- o dia a dia: so aparece o que da para fazer agora
        if self.escondido:
            item(m, "Mostrar o aquário", self.mostrar_esconder, fecha=True)
        item(m, "Alimentar", aq.alimentar)
        item(m, "Fazer carinho", lambda: aq.carinho(p))
        preco(m, "Dar um camarão", PRECO_CAMARAO, aq.dar_camarao)
        if aq.garrafa():
            item(m, "Abrir a garrafa!", aq.abrir_garrafa)
        if aq.sujeira >= 5:
            item(m, tr("Limpar a água (%d%% suja)") % aq.sujeira, aq.limpar)
        if aq.mato >= 5:
            item(m, tr("Podar as algas (%d%% altas)") % aq.mato, aq.podar)
        if self.planta_menu in aq.plantas:    # clicou com o botao direito em cima de uma planta
            item(m, "Arrancar esta planta", lambda pl=self.planta_menu: aq.arrancar_planta(pl), fecha=True)
        nova = self.atualizador.disponivel
        if nova:
            item(m, tr("Instalar a versão %s") % nome_versao(nova[1]), self.instalar, fecha=True)
        m.add_separator()

        # -- peixes: cuidar dos que voce ja tem
        g = grupo(m, "Peixes")
        for q in aq.peixes:
            escolha(g, descrever(q, jeito=True), q is p,
                    lambda q=q: setattr(self, "foco", q))
        if aq.ovo:
            falta = max(1, math.ceil((aq.ovo["nasce"] - time.time()) / 60))
            item(g, tr("Ovo: nasce em %d min") % falta, None, "disabled")
        g.add_separator()
        horas = aq.horarios_comida()
        item(g, tr("Esperam comida às %s") % ", ".join("%d:%02d" % divmod(m, 60) for m in horas) if horas
             else tr("Ainda aprendendo seus horários de comida"), None, "disabled")
        amigo, terr = aq.melhor_amigo(p), aq.territorio_de(p)
        item(g, tr("Melhor amigo: %s") % amigo.nome if amigo else tr("%s ainda não tem amigos") % p.nome,
             None, "disabled")
        if terr:
            item(g, tr("Cuida de: %s") % ENFEITES[terr][0].lower(), None, "disabled")
        item(g, tr("Confiança em você: %s") % tr("alta (manso)" if p.confianca >= 65 else
                                                 "baixa (arisco)" if p.confianca < 30 else "média"),
             None, "disabled")
        for k, (nome_t, _, como) in TRUQUES.items():
            n = p.truques.get(k, 0)
            item(g, tr("Truque, %s: %s") % (tr(nome_t), tr("aprendido") if n >= VEZES_TRUQUE else
                                             "%d/%d (%s)" % (n, VEZES_TRUQUE, tr(como) if p.confianca >= 65
                                                              else tr("precisa ser manso"))), None, "disabled")
        item(g, tr("Cartão de %s...") % p.nome, lambda: self.cartao(p), fecha=True)
        item(g, tr("Renomear %s...") % p.nome, lambda: self.renomear(p))
        item(g, tr("Aumentar %s") % p.nome, lambda: aq.redimensionar(p, .1))
        item(g, tr("Diminuir %s") % p.nome, lambda: aq.redimensionar(p, -.1))
        item(g, tr("Soltar %s no mar...") % p.nome, lambda: self.soltar_no_mar(p),
             "normal" if len(aq.peixes) > 1 else "disabled")
        item(g, tr("Enviar %s a um amigo...") % p.nome, lambda: self.enviar_peixe(p))
        item(g, "Receber peixe de um amigo...", self.receber_peixe, "normal" if aq.vagas() > 0 else "disabled")
        g.add_separator()
        caixa(g, "Nadar em cardume", cfg["cardume"], liga("cardume"))

        # -- corrida: so com a pista
        if aq.tem("pista"):
            g = grupo(m, "Corrida")
            livres = aq.corredores()
            if aq.corrida:
                item(g, "Corrida em andamento", None, "disabled")
            elif aq.noite:
                item(g, "Os peixes estão dormindo", None, "disabled")
            else:
                for q in livres:
                    preco(g, tr("Apostar em %s") % q.nome, APOSTA, lambda q=q: aq.iniciar_corrida(q.id),
                          len(livres) >= 2)
                item(g, "Só assistir", aq.iniciar_corrida, "normal" if len(livres) >= 2 else "disabled")
                g.add_separator()
                item(g, "Se o seu peixe ganhar, a aposta dobra", None, "disabled")

        # -- loja: tudo o que custa moedas
        g = grupo(m, tr("Loja   $%d") % aq.moedas)
        c = grupo(g, tr("Peixe novo (%d de %d)") % (len(aq.peixes), MAX_PEIXES), "normal" if aq.vagas() > 0 else "disabled")
        for k, (nome, valor, _, _, _, faz) in ESPECIES.items():
            sub = grupo(c, "%s, %s   $%d" % (tr(nome), tr(faz), valor),
                        "normal" if aq.moedas >= valor else "disabled")
            preco(sub, "Surpresa", valor, lambda k=k: self.novo(k))
            preco(sub, "Escolher...", valor, lambda k=k: self.escolher_peixe(k))
        preco(g, "Formar casal", PRECO_CASAL, aq.formar_casal, bool(aq.casal()))
        preco(g, "Isca para visitantes", PRECO_ISCA, aq.jogar_isca, not aq.visita and aq.prox_visita > 6)
        preco(g, tr("Semente de planta (%d de %d)") % (len(aq.plantas), MAX_PLANTAS), PRECO_SEMENTE,
              self.comprar_semente, len(aq.plantas) < MAX_PLANTAS)
        g.add_separator()
        for titulo, catalogo, tem, comprar in (
                ("Brinquedos", {k: v[:2] for k, v in BRINQUEDOS.items()}, aq.brinquedos, aq.comprar_brinquedo),
                ("Enfeites", {k: v[:2] for k, v in ENFEITES.items()}, aq.enfeites, self.por_enfeite),   # sai na ponta do mouse
                ("Temas", {k: v[:2] for k, v in TEMAS.items() if v[1]}, aq.temas, self.por_tema)):
            c = grupo(g, titulo)
            for k, (nome, valor) in catalogo.items():
                if k in tem:
                    item(c, nome + tr(", já é seu"), None, "disabled")
                elif k == "roda" and "pedra" not in aq.enfeites:
                    item(c, nome + tr(", precisa da pedra de bolhas"), None, "disabled")
                else:
                    preco(c, nome, valor, lambda k=k, f=comprar: f(k))

        # -- aquario: tudo o que muda o visual
        g = grupo(m, "Aquário")
        c = grupo(g, "Tema")
        for k, (nome, *_) in TEMAS.items():
            if k in aq.temas:
                escolha(c, nome, cfg["tema"] == k, lambda k=k: self.por_tema(k))
        if len(aq.temas) < len(TEMAS):
            item(c, "Mais temas na Loja", None, "disabled")
        c = grupo(g, "Enfeites e brinquedos")
        for k, v in aq.enfeites.items():
            caixa(c, ENFEITES[k][0], v["visivel"], lambda k=k: self.mostrar_enfeite(k))
        for k, v in aq.brinquedos.items():
            caixa(c, BRINQUEDOS[k][0], v["visivel"], lambda k=k: self.mostrar_brinquedo(k))
        visiveis = [k for k, v in aq.enfeites.items() if v["visivel"]]
        if visiveis:
            c.add_separator()
            for k in visiveis:
                item(c, tr("Mover %s com o mouse") % ENFEITES[k][0].lower(), lambda k=k: setattr(self, "movendo", k))
        if aq.plantas:
            item(c, "Arrancar a planta mais nova", aq.arrancar_planta)
            item(c, "Para arrancar outra: botão direito em cima dela", None, "disabled")
        if not aq.enfeites and not aq.brinquedos:
            item(c, "Compre na Loja", None, "disabled")
        g.add_separator()
        for k, nome in AGUAS.items():
            escolha(g, nome, cfg["agua"] == k, lambda k=k: self.mudar("agua", k))
        c = grupo(g, "Chão")
        for k, nome in CHAOS.items():
            escolha(c, nome, cfg["chao"] == k, lambda k=k: self.mudar("chao", k))
        c = grupo(g, "Algas")
        for k, (nome, _) in DENSIDADES.items():
            escolha(c, nome, cfg["algas"] == k, lambda k=k: self.mudar("algas", k))
        c.add_separator()
        for k, nome in TIPOS_ALGA.items():
            caixa(c, nome, k in cfg["tipos_alga"], lambda k=k: self.alternar_tipo_alga(k))
        c = grupo(g, "Efeitos")
        caixa(c, "Fundo transparente", cfg["fundo"] == "transparente", liga("fundo", "transparente", "agua"))
        caixa(c, "Letras nítidas, sem contorno (reinicia)", cfg["letras_nitidas"], self.alternar_nitidas,
              "normal" if WINDOWS else "disabled")
        caixa(c, "Contorno no tom do papel de parede", cfg["borda_auto"], liga("borda_auto"),
              "normal" if cfg["fundo"] == "transparente" and WINDOWS and not self.nitidas else "disabled")
        c.add_separator()
        for k, nome in EFEITOS.items():
            caixa(c, nome, cfg["efeitos"][k], lambda k=k: self.mudar(
                "efeitos", dict(cfg["efeitos"], **{k: not cfg["efeitos"][k]})))
        g.add_separator()
        c = grupo(g, "Relógio e clima")
        caixa(c, "Mostrar relógio", cfg["relogio"], liga("relogio"))
        item(c, "Mover com o mouse (clique para soltar)", self.mover_relogio)
        d = grupo(c, "Posições prontas")
        for ny, fy in (("Em cima", 0.0), ("No meio", .5), ("Embaixo", 1.0)):
            if fy:
                d.add_separator()
            for nx, fx in (("à esquerda", 0.0), ("no centro", .5), ("à direita", 1.0)):
                escolha(d, tr(ny) + ", " + tr(nx), cfg["pos_relogio"] == [fx, fy],
                        lambda v=(fx, fy): self.mudar("pos_relogio", list(v)))
        c.add_separator()
        cidade = cfg["cidade"]
        item(c, tr("Cidade do clima: %s...") % (cidade["nome"] if cidade else tr("escolher")), self.escolher_cidade)
        if cidade:
            item(c, "Desligar o clima", lambda: self.mudar("cidade", None))

        # -- foco e conquistas
        g = grupo(m, tr("Foco") + ("   " + aq.linhas_relogio()[0].split()[-1] if aq.sessao else ""))
        if aq.sessao:
            item(g, tr("Cancelar %s") % tr(aq.sessao["tipo"]), lambda: setattr(aq, "sessao", None))
            g.add_separator()
        for minutos in (15, 25, 50):
            item(g, tr("Focar %d min (ganha $%d)") % (minutos, minutos), lambda n=minutos: aq.iniciar_foco(n))
        d = aq.diario
        feitas = sum(mi[2] for mi in d["missoes"])
        g = grupo(m, tr("Missões do dia   %d de %d") % (feitas, len(d["missoes"])))
        for k, _, feita in d["missoes"]:
            texto, valor = MISSOES[k]
            item(g, ("[x] " if feita else "[ ] ") + tr(texto) + "   $%d" % valor, None, "disabled")
        g.add_separator()
        item(g, tr("Todas: +%d de bônus") % BONUS_MISSOES + (tr(" (ganho)") if d["bonus"] else ""), None, "disabled")
        item(g, tr("Dias seguidos: %d") % d["seq"], None, "disabled")
        item(g, tr("Gorjeta de hoje: %d de %d") % (d["gorjeta"], TETO_GORJETA), None, "disabled")

        g = grupo(m, "Coleção")
        vistas = aq.especies_vistas()
        c = grupo(g, tr("Espécies   %d de %d") % (len(vistas), len(ESPECIES)))
        for k, (nome, *_, faz) in ESPECIES.items():
            caixa(c, nome + ", " + faz if k in vistas else "???", k in vistas, None)
        c = grupo(g, tr("Visitantes   %d de %d") % (len(aq.vistos), len(VISITANTES)))
        dicas = {"lanterna": "só à noite", "treno": "só em dezembro", "fantasma": "só em outubro",
                 "ovni": "muito raro", "submarino": "raro", "monstro": "raro"}
        for k, v in VISITANTES.items():
            caixa(c, v[0] if k in aq.vistos else "???" + (", " + tr(dicas[k]) if k in dicas else ""), k in aq.vistos, None)
        c = grupo(g, tr("Tesouros   %d de %d") % (len(aq.tesouros), len(TESOUROS)))
        for k, (nome, valor, desenho) in TESOUROS.items():
            n = aq.tesouros.get(k, 0)
            caixa(c, (desenho + "  " + tr(nome) + ("  x%d" % n if n > 1 else "")) if n
                  else tr("???: vem da ostra" if k == "perola" else "???: aparece ao limpar o aquário"), bool(n), None)
        c = grupo(g, tr("Conquistas   %d de %d") % (len(aq.conquistas), len(CONQUISTAS)))
        for k, (nome, desc, secreta, _) in CONQUISTAS.items():
            tem = k in aq.conquistas
            caixa(c, tr("???: conquista secreta") if secreta and not tem else nome + ": " + desc, tem, None)
        item(g, "Árvore da família...", self.ver_familia)
        item(g, "Resumo do aquário", aq.mostrar_resumo)
        fotos = self.album()
        item(g, tr("Álbum (%d)...") % len(fotos), self.ver_album, "normal" if fotos else "disabled", fecha=True)
        g.add_separator()
        pode = "normal" if WINDOWS else "disabled"
        item(g, "Tirar uma foto", self.tirar_foto, pode, fecha=True)    # o menu nao pode sair na foto
        item(g, "Gravar um GIF de 3 s", self.gravar_gif, pode if self.gif is None else "disabled", fecha=True)
        m.add_separator()

        # -- ajustes: o que se configura uma vez
        g = grupo(m, "Ajustes")
        c = grupo(g, "Janela")
        for nome, v in (("Sempre por cima das janelas", True), ("Só na área de trabalho", False)):
            escolha(c, nome, bool(cfg["topo"]) == v, lambda v=v: self.mudar("topo", v))
        c.add_separator()
        caixa(c, "Travar posição e tamanho", cfg["travado"], liga("travado"))
        d = grupo(c, "Canto da tela", solto)
        for nome, l, a in (("Superior esquerdo", "esquerda", "cima"), ("Superior direito", "direita", "cima"),
                           ("Inferior esquerdo", "esquerda", "baixo"), ("Inferior direito", "direita", "baixo")):
            item(d, nome, lambda l=l, a=a: self.ir_para(l, a))
        item(c, "Voltar ao tamanho padrão", self.tamanho_padrao, solto)
        if WINDOWS:
            c.add_separator()
            caixa(c, "Iniciar com o Windows", self.autostart(), self.alternar_autostart)
        if self.bandeja:
            item(c, "Esconder (volta pelo ícone perto do relógio)", self.mostrar_esconder, fecha=True)
        c = grupo(g, "Zoom do desenho")
        for nome, v in (("Pequeno", .8), ("Médio", 1.0), ("Grande", 1.4), ("Enorme", 1.9)):
            escolha(c, nome, cfg["escala"] == v, lambda v=v: self.mudar("escala", v))
        c = grupo(g, "Tamanho do painel")
        for nome, v in (("Pequeno", .85), ("Médio", 1.0), ("Grande", 1.2), ("Muito grande", 1.4)):
            escolha(c, nome, abs(cfg["painel_tam"] - v) < .01, lambda v=v: self.mudar("painel_tam", v))
        item(c, "Dica: Ctrl + roda do mouse sobre o painel", None, "disabled")
        c = grupo(g, "Fluidez")
        for v, nome in ((30, "Leve, 30 fps"), (60, "Suave, 60 fps (PC folgado)")):
            reduzido = tr(" (PC ocupado, usando 30)") if v == 60 and cfg["fps"] == 60 and self.fps == 30 else ""
            escolha(c, tr(nome) + reduzido, cfg["fps"] == v, lambda v=v: self.mudar("fps", v))
        c = grupo(g, "Lembretes")
        prontos = [x[0] for x in LEMBRETES_PRONTOS]
        for i, (texto, quando, ligado) in enumerate(cfg["lembretes"]):
            caixa(c, "%s, %s" % (texto, self.quando_texto(quando)), ligado, lambda i=i: self.alternar_lembrete(i))
        c.add_separator()
        item(c, "Novo lembrete...", self.novo_lembrete, "normal" if len(cfg["lembretes"]) < 12 else "disabled")
        meus = [(i, x) for i, x in enumerate(cfg["lembretes"]) if x[0] not in prontos]
        if meus:
            d = grupo(c, "Apagar")
            for i, x in meus:
                item(d, x[0], lambda i=i: self.apagar_lembrete(i))
        c = grupo(g, "Comida automática")
        for h in sorted({"08:00", "12:00", "18:00", "22:00"} | set(cfg["comida_auto"])):
            caixa(c, h, h in cfg["comida_auto"], lambda h=h: self.alternar_refeicao(h))
        c.add_separator()
        item(c, "Outro horário...", self.outro_horario)
        if self.maquina:
            c = grupo(g, "Reações ao PC")
            for k, (nome, _) in REACOES.items():
                caixa(c, nome, cfg["reacoes"][k], lambda k=k: self.mudar(
                    "reacoes", dict(cfg["reacoes"], **{k: not cfg["reacoes"][k]})))
        if self.bandeja:
            c = grupo(g, "Atalhos de teclado")
            caixa(c, "Ligados", cfg["atalhos"], self.alternar_atalhos)
            c.add_separator()
            for i, nome in ((1, "Ctrl+Alt+A  alimentar"), (2, "Ctrl+Alt+H  esconder e mostrar"),
                            (3, "Ctrl+Alt+M  abrir o menu")):
                ocupado = cfg["atalhos"] and not self.bandeja.atalhos_ok.get(i)
                item(c, tr(nome) + (tr("  (em uso por outro programa)") if ocupado else ""), None, "disabled")
        c = grupo(g, "Idioma / Language", fecha=True)
        atual_idioma = cfg["idioma"] or IDIOMA
        for k, nome in (("pt", "Português"), ("en", "English")):
            escolha(c, nome, atual_idioma == k, lambda k=k: self.trocar_idioma(k))
        g.add_separator()
        c = grupo(g, "Atualização")
        c.add_command(label="    %s %s" % (tr("Aquário ASCII"), VERSAO), state="disabled")
        item(c, "Sobre o Aquário ASCII...", self.sobre, fecha=True)
        if nova:
            item(c, tr("Instalar a versão %s") % nome_versao(nova[1]), self.instalar, fecha=True)
        item(c, "Procurando..." if self.atualizador.ocupado else "Procurar agora",
             lambda: self.atualizador.procurar(True), "disabled" if self.atualizador.ocupado else "normal")
        caixa(c, "Procurar sozinho uma vez por dia", cfg["atualizar_auto"], liga("atualizar_auto"))
        caixa(c, "Instalar sozinho, sempre que abrir", cfg["instalar_sozinho"], liga("instalar_sozinho"))
        anterior = arquivo_anterior()
        if anterior.exists():
            c.add_separator()
            item(c, "Voltar para a versão anterior...", lambda: self.voltar_versao(anterior))

        m.add_separator()
        item(m, "Salvar e sair", self.sair, fecha=True)
        x, y = (e.x_root, e.y_root) if e else self.menu_xy
        self.desenhar_menu(m, x, y, caminho)

    # -- o menu desenhado: colunas lado a lado, uma por nivel aberto
    def desenhar_menu(self, m, x, y, caminho=None):
        """Cada nivel e uma janelinha propria: a de cima nunca sai do lugar."""
        if caminho is None or not getattr(self, "menu_janela", None):
            self.fechar_menu()
            self.menu_janelas, self.menu_xy, self.menu_viu_foco = [], (x, y), False
            if WINDOWS and not getattr(self, "menu_vigiando", False):
                self.menu_vigiando = True
                self.raiz.after(200, self.vigiar_menu)
        self.menu_raiz, self.menu_colunas, self.menu_caminho = m, [], []
        self.menu_coluna(m, 0)
        for i in caminho or []:
            if not self.menu_abrir(len(self.menu_colunas) - 1, i):
                break
        self.menu_fechar_janelas(len(self.menu_colunas))
        self.menu_janela = self.menu_janelas[0]
        self.menu_janela.focus_force()

    def menu_coluna(self, menu, nivel):
        tk, fonte = self.tk, (self.familia, 10)
        if nivel < len(self.menu_janelas):        # reaproveita a janela: sem piscar
            j = self.menu_janelas[nivel]
            for w in j.winfo_children():
                w.destroy()
        else:
            j = tk.Toplevel(self.raiz)
            j.withdraw()                          # so aparece depois de ter lugar certo
            j.overrideredirect(True)
            j.attributes("-topmost", True)
            j.configure(bg="#2b6a96")
            j.bind("<Escape>", lambda e: self.fechar_menu())
            j.bind("<FocusOut>", lambda e: None if WINDOWS else self.raiz.after(150, self.menu_sem_foco))
            self.menu_janelas.append(j)
        col = tk.Frame(j, bg=PAINEL, padx=2, pady=3)
        col.pack(padx=1, pady=1)
        largura = max([len(x[1]) for x in menu.itens] + [10]) + 3
        linhas, alturas = [], []
        for i, (tipo, texto, alvo, estado, _) in enumerate(menu.itens):
            if tipo == "linha":
                tk.Frame(col, bg="#25435e", height=1).pack(fill="x", padx=6, pady=3)
                linhas.append(None)
                alturas.append(7)
                continue
            if tipo == "grupo":
                texto = texto.ljust(largura - 2) + "›"
            ativo = estado != "disabled"
            w = tk.Label(col, text=texto.ljust(largura), anchor="w", font=fonte, bd=0, padx=8, pady=2,
                         bg=PAINEL, fg="#cfe6f7" if ativo else "#5f7f9a", cursor="hand2" if ativo else "")
            w.pack(fill="x")
            linhas.append(w)
            alturas.append(w.winfo_reqheight())
            if ativo:
                w.bind("<Enter>", lambda e, n=nivel, i=i: self.menu_passou(n, i))
                w.bind("<Leave>", lambda e, n=nivel, i=i: self.menu_pintar(n, i))
                w.bind("<ButtonRelease-1>", lambda e, n=nivel, i=i: self.menu_clicou(n, i))
        j.update_idletasks()
        w, h = j.winfo_reqwidth(), j.winfo_reqheight()
        sw, sh = j.winfo_screenwidth(), j.winfo_screenheight()
        if nivel == 0:
            x, y = self.menu_xy
            x = max(0, min(x, sw - w - 2))
        else:                                     # ao lado da opcao que abriu este submenu
            px, py, pw, _ = self.menu_colunas[nivel - 1][3]
            i = self.menu_caminho[nivel - 1]
            y = py + 4 + sum(self.menu_colunas[nivel - 1][4][:i]) - 4
            x = px + pw - 2 if px + pw - 2 + w <= sw else max(0, px - w + 2)
        y = max(0, min(y, sh - h - 2))
        if nivel == 0:
            self.menu_xy = (x, y)                 # dai em diante, o menu principal fica parado
        j.geometry("%dx%d+%d+%d" % (w, h, x, y))
        if j.winfo_ismapped():                    # o aquario pode ter subido por cima ao mudar de camada
            j.attributes("-topmost", True)
            j.lift()
        else:
            j.deiconify()
            j.update_idletasks()
            j.geometry("+%d+%d" % (x, y))         # o Windows as vezes ignora a posicao na primeira vez
            self.raiz.after(30, lambda: j.winfo_exists() and (j.winfo_rootx(), j.winfo_rooty()) != (x, y)
                            and j.geometry("+%d+%d" % (x, y)))
        self.menu_colunas.append((menu, col, linhas, (x, y, w, h), alturas))

    def menu_fechar_janelas(self, n):
        for j in self.menu_janelas[n:]:
            j.destroy()
        del self.menu_janelas[n:]

    def menu_pintar(self, nivel, i, luz=False):
        if nivel >= len(self.menu_colunas):
            return
        w = self.menu_colunas[nivel][2][i]
        aberto = nivel < len(self.menu_caminho) and self.menu_caminho[nivel] == i
        if w and w.winfo_exists():
            w.configure(bg="#1f5a82" if luz else "#173c58" if aberto else PAINEL,
                        fg="#ffffff" if luz or aberto else "#cfe6f7")

    def menu_passou(self, nivel, i):
        self.menu_pintar(nivel, i, True)
        if self.menu_colunas[nivel][0].itens[i][0] == "grupo":   # submenu abre so de passar o mouse
            espera = getattr(self, "menu_espera", None)
            if espera:
                self.raiz.after_cancel(espera)
            self.menu_espera = self.raiz.after(180, lambda: self.menu_abrir_se_ainda(nivel, i))

    def menu_abrir_se_ainda(self, nivel, i):
        self.menu_espera = None
        if not getattr(self, "menu_janela", None) or nivel >= len(self.menu_colunas):
            return
        x, y = self.raiz.winfo_pointerx(), self.raiz.winfo_pointery()
        w = self.menu_colunas[nivel][2][i]
        if w and w.winfo_exists() and w.winfo_containing(x, y) is w:
            self.menu_abrir(nivel, i)

    def menu_abrir(self, nivel, i):
        """Abre o submenu i da coluna nivel, fechando as colunas mais fundas."""
        menu = self.menu_colunas[nivel][0]
        if i >= len(menu.itens) or menu.itens[i][0] != "grupo" or menu.itens[i][3] == "disabled":
            return False
        if self.menu_caminho[nivel:nivel + 1] == [i] and len(self.menu_colunas) > nivel + 1:
            return True
        del self.menu_colunas[nivel + 1:]
        antigos = self.menu_caminho[nivel:]
        self.menu_caminho[nivel:] = [i]
        for k in antigos[:1]:
            self.menu_pintar(nivel, k)
        self.menu_coluna(menu.itens[i][2], nivel + 1)
        self.menu_fechar_janelas(nivel + 2)
        self.menu_pintar(nivel, i)
        return True

    def menu_clicou(self, nivel, i):
        tipo, texto, alvo, estado, fecha = self.menu_colunas[nivel][0].itens[i]
        if tipo == "grupo":
            return self.menu_abrir(nivel, i)
        if fecha or texto.rstrip().endswith("...") or "mouse" in texto:
            self.fechar_menu()            # caixas de dialogo e o mouse precisam da tela livre
            return alvo()
        caminho = self.menu_caminho[:nivel]
        try:
            alvo()
        finally:
            if self.movendo:              # comprou um enfeite: ele sai na ponta do mouse
                self.fechar_menu()
            elif getattr(self, "menu_janela", None):
                self.menu(None, caminho)  # redesenha com as marcas novas, no mesmo lugar

    def menu_posicionar(self):
        pass                              # cada coluna ja se posiciona ao abrir

    def menu_sem_foco(self):
        if not getattr(self, "menu_janela", None):
            return
        f = self.raiz.focus_get()
        if f is None or not any(str(f).startswith(str(j)) for j in self.menu_janelas):
            self.fechar_menu()

    def vigiar_menu(self):
        """No Windows: o menu fecha quando outro programa (ou a area de trabalho) vem para frente."""
        if not getattr(self, "menu_janela", None):
            self.menu_vigiando = False
            return
        self.raiz.after(200, self.vigiar_menu)
        if not hasattr(self, "win"):
            self.win = Win32(self.raiz.winfo_id())
        if self.win.ativa_e_nossa():
            self.menu_viu_foco = True
        elif self.menu_viu_foco:
            self.fechar_menu()

    def fechar_menu(self):
        self.menu_janela = None
        self.menu_fechar_janelas(0) if hasattr(self, "menu_janelas") else None

    def tamanho_padrao(self):
        self.aq.config.update(tam=None, escala=1.0)
        self.montar()
        self.camada()
        self.aq.salvar()

    def trocar_idioma(self, k):
        from tkinter import messagebox
        if k == (self.aq.config["idioma"] or IDIOMA):
            return
        self.mudar("idioma", k)
        if messagebox.askyesno("Aquário ASCII", "Reabrir agora para trocar o idioma?\n\n"
                               "Restart now to change the language?", parent=self.raiz):
            self.reiniciar()

    def mostrar_brinquedo(self, k):
        b = self.aq.brinquedos[k]
        b["visivel"] = not b["visivel"]
        self.aq.salvar()

    def alternar_tipo_alga(self, k):
        tipos = set(self.aq.config["tipos_alga"]) ^ {k}
        if tipos:                             # pelo menos um tipo fica
            self.mudar("tipos_alga", [t for t in TIPOS_ALGA if t in tipos])

    # -- contorno das letras no tom do papel de parede
    def ajustar_chave(self):
        cfg = self.aq.config
        nova = CHAVE
        if WINDOWS and getattr(self, "transparente", False) and cfg["borda_auto"] and not self.nitidas:
            try:
                tam, x, y = self.raiz.geometry().split("+")[:3]
                w, h = (int(v) for v in tam.split("x"))
                nova = tom_medio(capturar_tela(int(x), int(y), w, h))
            except (OSError, ValueError, AttributeError):
                anotar_erro()
        if nova != self.chave:
            self.chave = nova
            self.cv.configure(bg=nova)
            if getattr(self, "transparente", False):
                self.raiz.attributes("-transparentcolor", nova)

    def alternar_nitidas(self):
        self.aq.config["letras_nitidas"] = not self.aq.config["letras_nitidas"]
        self.fechar_menu()
        self.reiniciar()                      # a fonte so muda num processo novo

    def reamostrar_fundo(self):
        """Some por um instante para fotografar o que esta atras."""
        if (not WINDOWS or not self.transparente or not self.aq.config["borda_auto"] or self.nitidas or self.oculto
                or getattr(self, "menu_janela", None) or self.movendo):
            return
        self.raiz.withdraw()

        def volta():
            self.ajustar_chave()
            self.raiz.deiconify()
            self.camada()
        self.raiz.after(150, volta)

    def mudar(self, chave, valor):
        if chave == "escala":                 # o zoom muda o desenho, nao a janela
            self.guardar_tamanho()
        self.aq.config[chave] = valor
        if chave == "pos_relogio":            # escolher uma posicao implica querer ve-lo
            self.aq.config["relogio"] = True
        if chave == "fps":
            self.fps, self.custo = valor, 0.0
        if chave in ("escala", "fundo", "agua", "painel_tam"):
            self.montar()
        if chave in ("fundo", "borda_auto"):
            self.reamostrar_fundo() if self.aq.config["borda_auto"] else self.ajustar_chave()
        self.camada()
        self.aq.salvar()

    def novo(self, especie):
        self.foco = self.aq.comprar_peixe(especie) or self.foco

    # -- criar o peixe na compra: cor, corpo e nome, com previa ao vivo
    PALETA = [i / 12 for i in range(12)]

    @staticmethod
    def album():
        """Fotos e GIFs tirados pelo aquario, do mais novo para o mais velho."""
        try:
            pasta = pasta_imagens()
            return sorted((f for f in pasta.glob("aquario *") if f.suffix.lower() in (".png", ".gif")),
                          key=lambda f: f.name, reverse=True)[:60]
        except OSError:
            return []

    def ver_album(self, i=0):
        """Galeria das fotos e GIFs, com a data, navegando com as setas."""
        tk = self.tk
        fotos = self.album()
        if not fotos:
            return
        if getattr(self, "janela_album", None):
            try:
                self.janela_album.destroy()
            except tk.TclError:
                pass
        j = tk.Toplevel(self.raiz)
        j.overrideredirect(True)
        j.attributes("-topmost", True)
        j.configure(bg="#2b6a96")
        fonte, fonte_b = (self.familia, 11), (self.familia, 11, "bold")
        caixa = tk.Frame(j, bg=PAINEL, padx=14, pady=10)
        caixa.pack(padx=1, pady=1)
        titulo = tk.Label(caixa, font=fonte_b, bg=PAINEL, fg="#f0b84a")
        titulo.pack(anchor="w")
        quadro = tk.Label(caixa, bg="#0b1d2e", bd=0)
        quadro.pack(pady=(8, 8))
        estado = {"i": i, "quadros": [], "k": 0, "anima": None}

        def carregar():
            f = fotos[estado["i"]]
            if estado["anima"]:
                j.after_cancel(estado["anima"])
                estado["anima"] = None
            quadros = []
            try:
                if f.suffix.lower() == ".gif":
                    while len(quadros) < 40:
                        try:
                            quadros.append(tk.PhotoImage(file=str(f), format="gif -index %d" % len(quadros)))
                        except tk.TclError:
                            break
                else:
                    quadros = [tk.PhotoImage(file=str(f))]
            except tk.TclError:
                quadros = []
            reduz = max(1, math.ceil(max((q.width() for q in quadros), default=1) / 640),
                        math.ceil(max((q.height() for q in quadros), default=1) / 360))
            estado["quadros"] = [q.subsample(reduz) if reduz > 1 else q for q in quadros]
            estado["k"] = 0
            data = f.stem.replace("aquario ", "")
            try:
                data = (time.strftime("%d/%m/%Y %H:%M", time.strptime(data[:19], "%Y-%m-%d %H-%M-%S"))
                        + data[19:])
            except ValueError:
                pass
            titulo.configure(text="%s   %s   %d/%d" % (tr("GIF") if f.suffix.lower() == ".gif" else tr("Foto"), data,
                                                       estado["i"] + 1, len(fotos)))
            if estado["quadros"]:
                quadro.configure(image=estado["quadros"][0], text="")
            else:
                quadro.configure(image="", text=tr("não consegui abrir"), fg="#7f9bb8", font=fonte)
            if len(estado["quadros"]) > 1:
                animar()

        def animar():
            estado["k"] = (estado["k"] + 1) % len(estado["quadros"])
            quadro.configure(image=estado["quadros"][estado["k"]])
            estado["anima"] = j.after(83, animar)

        def passar(d):
            estado["i"] = (estado["i"] + d) % len(fotos)
            carregar()

        def fechar(e=None):
            j.destroy()
        rodape = tk.Frame(caixa, bg=PAINEL)
        rodape.pack(anchor="e")
        for texto, acao, fundo in (("◄", lambda e: passar(1), "#25435e"), ("►", lambda e: passar(-1), "#25435e"),
                                   (tr("Mostrar na pasta"), lambda e: self.mostrar_arquivo(fotos[estado["i"]]), "#1f5a82"),
                                   ("x", fechar, "#25435e")):
            b = tk.Label(rodape, text=" %s " % texto, font=fonte_b, bg=fundo, fg="#ffffff", cursor="hand2", pady=3)
            b.pack(side="left", padx=(6, 0))
            b.bind("<Button-1>", acao)
        j.bind("<Escape>", fechar)
        j.bind("<Left>", lambda e: passar(1))
        j.bind("<Right>", lambda e: passar(-1))
        carregar()
        j.update_idletasks()
        w, h = j.winfo_reqwidth(), j.winfo_reqheight()
        x, y = getattr(self, "menu_xy", (self.raiz.winfo_rootx() + 40, self.raiz.winfo_rooty() + 20))
        x = max(0, min(x, j.winfo_screenwidth() - w - 2))
        y = max(0, min(y - h // 2, j.winfo_screenheight() - h - 2))
        j.geometry("+%d+%d" % (x, y))
        j.focus_force()
        self.janela_album = j
        return j

    def cartao(self, p):
        """Cartao do peixe: desenho, idade, amigo, confianca, comida, truques e momentos marcantes."""
        tk, aq = self.tk, self.aq
        j = tk.Toplevel(self.raiz)
        j.overrideredirect(True)
        j.attributes("-topmost", True)
        j.configure(bg="#2b6a96")
        fonte, fonte_b = (self.familia, 11), (self.familia, 11, "bold")
        caixa = tk.Frame(j, bg=PAINEL, padx=14, pady=10)
        caixa.pack(padx=1, pady=1)
        L, A = 560, 330
        tela = tk.Canvas(caixa, width=L, height=A, bg="#0b1d2e", highlightthickness=0, bd=0)
        tela.pack()
        tela.create_rectangle(3, 3, L - 3, A - 3, outline=cor(p.matiz, .6, .45), width=2)
        arte = arte_peixe(p.especie, p.corpo, max(2, p.fase), False, 0)
        n, alt = len(arte[0]), len(arte)
        for jj, linha in enumerate(arte):
            for i, ch in enumerate(linha):
                if ch != " ":
                    rabo = 1 - i / max(1, n - 1)
                    c = cor(.55, .4, .97) if ch == "°" else cor(p.matiz + rabo * .13, 1, .6)
                    tela.create_text(110 + (i - (n - 1) / 2) * 15, 85 + (jj - (alt - 1) / 2) * 22, text=ch, fill=c,
                                     font=(self.familia, 16, "bold"))
        tela.create_text(215, 30, text=p.nome, anchor="w", fill="#f0b84a", font=(self.familia, 16, "bold"))
        especie = ESPECIES[p.especie][0] + (tr(", lendário") if p.lendario else "")
        tela.create_text(215, 56, text="%s, %s, %s" % (tr(especie), FASES[p.fase][1], JEITOS[p.jeito]),
                         anchor="w", fill="#e8eef5", font=fonte)
        dias = int((time.time() - p.nasceu) // 86400)
        amigo = aq.melhor_amigo(p)
        feitos = [tr(TRUQUES[k][0]) for k, v in p.truques.items() if v >= VEZES_TRUQUE]
        dados = [(tr("Idade"), tr("%d dias (%s)") % (dias, time.strftime("%d/%m/%Y", time.localtime(p.nasceu)))),
                 (tr("Melhor Amigo"), amigo.nome if amigo else "—"),
                 (tr("Confiança"), "%d%%" % p.confianca),
                 (tr("Comida Preferida"), tr("camarão") if p.prefere == "camarao" else tr("flocos")),
                 (tr("Truques"), ", ".join(feitos) if feitos else "—")]
        for i, (rot, val) in enumerate(dados):
            tela.create_text(215, 86 + i * 21, text=rot, anchor="w", fill="#7f9bb8", font=fonte)
            tela.create_text(375, 86 + i * 21, text=val, anchor="w", fill="#e8eef5", font=fonte)
        tela.create_text(20, 200, text=tr("Momentos Marcantes"), anchor="w", fill="#f0b84a", font=fonte_b)
        momentos = p.momentos[-5:] or [[p.nasceu, tr("chegou ao aquário")]]
        for i, (quando, texto) in enumerate(momentos):
            tela.create_text(20, 224 + i * 19, text="%s  %s" % (time.strftime("%d/%m/%Y", time.localtime(quando)), texto),
                             anchor="w", fill="#c9d6e3", font=fonte)
        tela.create_text(L - 12, A - 12, text="%s %s" % (tr("Aquário ASCII"), VERSAO), anchor="se",
                         fill="#4f6b88", font=(self.familia, 9))
        rodape = tk.Frame(caixa, bg=PAINEL)
        rodape.pack(anchor="e", pady=(10, 0))

        def fechar(e=None):
            j.destroy()

        def salvar(e=None):
            try:
                j.update()
                x, y = tela.winfo_rootx(), tela.winfo_rooty()
                destino = pasta_imagens() / (time.strftime("aquario %Y-%m-%d %H-%M-%S") + " " + tr("cartao") + " "
                                             + "".join(ch for ch in p.nome if ch.isalnum() or ch in " -_") + ".png")
                destino.write_bytes(fazer_png(L, A, capturar_tela(x, y, L, A)))
                aq.contas["cartoes"] += 1
                aq.avisar(tr("Cartão salvo em Imagens"))
                fechar()
                self.mostrar_arquivo(destino)
            except (OSError, ValueError):
                anotar_erro()
                aq.avisar(tr("Não consegui salvar o cartão"))

        def copiar(e=None):
            self.raiz.clipboard_clear()
            self.raiz.clipboard_append(codigo_peixe(p))
            aq.avisar(tr("Código de %s copiado") % p.nome)
        botoes = [(tr("Copiar código"), copiar, "#25435e"), ("x", fechar, "#25435e")]
        if WINDOWS:
            botoes.insert(0, (tr("Salvar imagem"), salvar, "#1f5a82"))
        for texto, acao, fundo in botoes:
            b = tk.Label(rodape, text=" %s " % texto, font=fonte_b, bg=fundo, fg="#ffffff", cursor="hand2", pady=3)
            b.pack(side="left", padx=(6, 0))
            b.bind("<Button-1>", acao)
        j.bind("<Escape>", fechar)
        j.update_idletasks()
        w, h = j.winfo_reqwidth(), j.winfo_reqheight()
        x, y = getattr(self, "menu_xy", (self.raiz.winfo_rootx() + 40, self.raiz.winfo_rooty() + 20))
        x = max(0, min(x, j.winfo_screenwidth() - w - 2))
        y = max(0, min(y - h // 2, j.winfo_screenheight() - h - 2))
        j.geometry("+%d+%d" % (x, y))
        j.focus_force()
        self.janela_cartao = j
        return j

    def sobre(self):
        """Janelinha com autor, versao, licenca e o link do repositorio oficial."""
        tk = self.tk
        j = tk.Toplevel(self.raiz)
        j.overrideredirect(True)
        j.attributes("-topmost", True)
        j.configure(bg="#2b6a96")
        fonte, fonte_b = (self.familia, 11), (self.familia, 11, "bold")
        caixa = tk.Frame(j, bg=PAINEL, padx=16, pady=12)
        caixa.pack(padx=1, pady=1)
        tk.Label(caixa, text="><(((°>   %s %s" % (tr("Aquário ASCII"), VERSAO), font=fonte_b, bg=PAINEL,
                 fg="#f0b84a").pack(anchor="w")
        for texto, c in ((tr("Criado por %s") % AUTOR, "#e8eef5"),
                         (tr("Licença %s") % LICENCA, "#e8eef5"),
                         (tr("Uso pessoal, educacional e sem fins lucrativos: livre."), "#7f9bb8"),
                         (tr("Uso comercial: só com autorização do autor."), "#7f9bb8"),
                         (tr("Ao copiar ou modificar, mantenha o crédito."), "#7f9bb8")):
            tk.Label(caixa, text=texto, font=fonte, bg=PAINEL, fg=c, justify="left").pack(anchor="w", pady=(6 if c != "#7f9bb8" else 0, 0))
        if not getattr(sys, "frozen", False):
            tk.Label(caixa, text="Python %d.%d, Tk %s" % (sys.version_info[0], sys.version_info[1], tk.TkVersion),
                     font=fonte, bg=PAINEL, fg="#7f9bb8").pack(anchor="w", pady=(6, 0))
            if WINDOWS and tk.TkVersion >= 9:
                tk.Label(caixa, text=tr("O Tk 9 deixa o aquário mais lento no Windows.\n"
                                        "Instale o Python 3.13 e abra por \"Abrir o Aquario.cmd\"."),
                         font=fonte, bg=PAINEL, fg="#f0b84a", justify="left").pack(anchor="w")
        url = "https://github.com/" + REPOSITORIO
        link = tk.Label(caixa, text="github.com/" + REPOSITORIO, font=fonte, bg=PAINEL, fg="#5fb4ff", cursor="hand2")
        link.pack(anchor="w", pady=(8, 0))
        rodape = tk.Frame(caixa, bg=PAINEL)
        rodape.pack(anchor="e", pady=(10, 0))

        def fechar(e=None):
            j.destroy()

        def abrir(e=None):
            import webbrowser
            webbrowser.open(url)
            fechar()
        link.bind("<Button-1>", abrir)
        for texto, acao, fundo in ((tr("Abrir no GitHub"), abrir, "#1f5a82"), ("x", fechar, "#25435e")):
            b = tk.Label(rodape, text=" %s " % texto, font=fonte_b, bg=fundo, fg="#ffffff", cursor="hand2", pady=3)
            b.pack(side="left", padx=(6, 0))
            b.bind("<Button-1>", acao)
        j.bind("<Escape>", fechar)
        j.update_idletasks()
        w, h = j.winfo_reqwidth(), j.winfo_reqheight()
        x, y = getattr(self, "menu_xy", (self.raiz.winfo_rootx() + 40, self.raiz.winfo_rooty() + 20))
        x = max(0, min(x, j.winfo_screenwidth() - w - 2))
        y = max(0, min(y - h // 2, j.winfo_screenheight() - h - 2))
        j.geometry("%dx%d+%d+%d" % (w, h, x, y))
        j.focus_force()
        self.janela_sobre = j
        return j

    def escolher_peixe(self, especie):
        tk, aq = self.tk, self.aq
        nome_esp, valor = ESPECIES[especie][:2]
        j = tk.Toplevel(self.raiz)
        j.overrideredirect(True)
        j.attributes("-topmost", True)
        j.configure(bg="#2b6a96")
        fonte, fonte_b = (self.familia, 11), (self.familia, 11, "bold")
        caixa = tk.Frame(j, bg=PAINEL, padx=14, pady=10)
        caixa.pack(padx=1, pady=1)
        estado = {"matiz": random.choice(self.PALETA), "corpo": random.choice(CORPOS), "quadro": 0,
                  "tom": "vivo", "matiz2": None, "pinta": "corpo"}
        amostra = Peixe({"matiz": estado["matiz"]})          # so para calcular as cores da previa
        tk.Label(caixa, text=tr("Novo %s") % tr(nome_esp).lower(), font=fonte_b, bg=PAINEL,
                 fg="#f0b84a").pack(anchor="w")
        tela = tk.Canvas(caixa, width=320, height=90, bg="#0b1d2e", highlightthickness=0, bd=0)
        tela.pack(pady=(8, 10))

        def previa():
            if not j.winfo_exists():
                return
            tela.delete("all")
            arte = arte_peixe(especie, estado["corpo"], 3, False, estado["quadro"])
            n, alt = len(arte[0]), len(arte)
            cw = 12
            for jj, linha in enumerate(arte):
                for i, ch in enumerate(linha):
                    if ch == " ":
                        continue
                    rabo = 1 - i / max(1, n - 1) if alt == 1 else jj / alt
                    amostra.matiz, amostra.matiz2 = estado["matiz"], estado["matiz2"]
                    amostra.tom = estado["tom_real"] or (estado["tom"] if estado["tom"] in TONS else "vivo")
                    c = cor(.55, .4, .97) if ch == "°" else cor(*amostra.cor_de(rabo))
                    y = 45 + (jj - (alt - 1) / 2) * 18 + 3 * math.sin(estado["quadro"] * 1.3 + i * .5)
                    tela.create_text(160 + (i - (n - 1) / 2) * cw, y, text=ch, fill=c, font=fonte_b)
            estado["quadro"] = (estado["quadro"] + 1) % 2
            j.after(260, previa)

        def linha(rotulo):
            f = tk.Frame(caixa, bg=PAINEL)
            f.pack(anchor="w", pady=3)
            tk.Label(f, text=tr(rotulo).ljust(7), font=fonte, bg=PAINEL, fg="#7f9bb8").pack(side="left")
            return f

        def abas(rotulo, opcoes, chave, ao_mudar=None):
            """Fileira de botoes em que so um fica marcado."""
            f = linha(rotulo)
            botoes = {}
            for k, texto in opcoes:
                b = tk.Label(f, text=" %s " % tr(texto), font=fonte_b, bg="#173c58", fg="#cfe6f7", cursor="hand2")
                b.pack(side="left", padx=2)
                botoes[k] = b

                def marca(e, k=k):
                    estado[chave] = k
                    for kk, bb in botoes.items():
                        bb.configure(bg="#1f5a82" if kk == k else "#173c58")
                    if ao_mudar:
                        ao_mudar()
                b.bind("<Button-1>", marca)
            botoes[estado[chave]].configure(bg="#1f5a82")
            return botoes

        quadrados = tk.Frame(caixa, bg=PAINEL)

        def montar_cores():
            for w in quadrados.winfo_children():
                w.destroy()
            if estado["tom"] == "especial":
                cores = [(k, cor(*CORES_ESPECIAIS[k][1:])) for k in CORES_ESPECIAIS]
                fileiras = [cores]
            else:
                _, sat, luz_ = TONS[estado["tom"]]
                cores = [(i / 24, cor(i / 24, sat, luz_)) for i in range(24)]
                fileiras = [cores[:12], cores[12:]]
            for n_f, fileira in enumerate(fileiras):
                f = tk.Frame(quadrados, bg=PAINEL)
                f.pack(anchor="w", pady=1)
                tk.Label(f, text="".ljust(7), font=fonte, bg=PAINEL).pack(side="left")
                for k, c in fileira:
                    q = tk.Label(f, text="  ", font=fonte_b, bg=c, cursor="hand2", padx=2)
                    q.pack(side="left", padx=1)
                    q.bind("<Button-1>", lambda e, k=k: escolher_cor(k))
                    if isinstance(k, str):
                        tk.Label(f, text=tr(CORES_ESPECIAIS[k][0]), font=fonte, bg=PAINEL,
                                 fg="#7f9bb8").pack(side="left", padx=(2, 8))
                if n_f == len(fileiras) - 1:
                    q = tk.Label(f, text="?", font=fonte_b, bg="#25435e", fg="#ffffff", cursor="hand2", padx=4)
                    q.pack(side="left", padx=(6, 1))
                    q.bind("<Button-1>", lambda e: escolher_cor(None))

        def escolher_cor(k):
            if isinstance(k, str):            # cor especial: uma cor so, sem degrade
                estado["tom_real"], estado["matiz"] = k, CORES_ESPECIAIS[k][1]
                return
            h = random.random() if k is None else k
            estado["tom_real"] = None
            if estado["pinta"] == "cauda":
                estado["matiz2"] = h
            else:
                estado["matiz"] = h

        estado["tom_real"] = None

        def mudou_tom():
            estado["tom_real"] = None
            montar_cores()
        abas("Tom", [("vivo", "Vivo"), ("pastel", "Pastel"), ("escuro", "Escuro"), ("neon", "Neon"),
                     ("especial", "Especiais")], "tom", mudou_tom)
        tk.Label(caixa, text=tr("Cor").ljust(7), font=fonte, bg=PAINEL, fg="#7f9bb8").pack(anchor="w")
        quadrados.pack(anchor="w")
        montar_cores()

        def mudou_pinta():
            if estado["pinta"] == "igual":
                estado["matiz2"], estado["pinta"] = None, "corpo"
                for kk, bb in pinta.items():
                    bb.configure(bg="#1f5a82" if kk == "corpo" else "#173c58")
        pinta = abas("Pintar", [("corpo", "Corpo"), ("cauda", "Cauda"), ("igual", "Cauda Igual")], "pinta",
                     mudou_pinta)
        if especie == "comum":                # so o peixinho tem formatos de corpo
            f = linha("Corpo")
            botoes = {}
            for k in CORPOS:
                b = tk.Label(f, text=" %s " % k, font=fonte_b, bg="#173c58", fg="#cfe6f7", cursor="hand2")
                b.pack(side="left", padx=2)
                botoes[k] = b

                def escolhe(e, k=k):
                    estado["corpo"] = k
                    for kk, bb in botoes.items():
                        bb.configure(bg="#1f5a82" if kk == k else "#173c58")
                b.bind("<Button-1>", escolhe)
            botoes[estado["corpo"]].configure(bg="#1f5a82")
        f = linha("Nome")
        nome = tk.Entry(f, font=fonte, bg="#0b1d2e", fg="#ffffff", insertbackground="#ffffff",
                        relief="flat", width=16)
        nome.insert(0, aq._nome_livre())
        nome.pack(side="left", ipady=2)
        rodape = tk.Frame(caixa, bg=PAINEL)
        rodape.pack(anchor="e", pady=(10, 0))

        def fechar(e=None):
            j.destroy()

        def comprar(e=None):
            tom = estado["tom_real"] or (estado["tom"] if estado["tom"] in TONS else "vivo")
            p = aq.comprar_peixe(especie, estado["matiz"], estado["corpo"] if especie == "comum" else None, nome.get(),
                                 tom, None if tom in CORES_ESPECIAIS else estado["matiz2"])
            if p:
                self.foco = p
            fechar()
        for texto, acao, fundo in ((tr("Comprar $%d") % valor, comprar, "#1f5a82"), ("x", fechar, "#25435e")):
            b = tk.Label(rodape, text=" %s " % texto, font=fonte_b, bg=fundo, fg="#ffffff", cursor="hand2", pady=3)
            b.pack(side="left", padx=(6, 0))
            b.bind("<Button-1>", acao)
        j.bind("<Escape>", fechar)
        j.bind("<Return>", comprar)
        j.update_idletasks()
        w, h = j.winfo_reqwidth(), j.winfo_reqheight()
        x, y = getattr(self, "menu_xy", (self.raiz.winfo_rootx() + 40, self.raiz.winfo_rooty() + 20))
        x = max(0, min(x, j.winfo_screenwidth() - w - 2))
        y = max(0, min(y - h // 2, j.winfo_screenheight() - h - 2))
        j.geometry("%dx%d+%d+%d" % (w, h, x, y))
        self.janela_compra = j
        previa()
        nome.focus_force()
        return j

    def soltar_no_mar(self, p):
        from tkinter import messagebox
        if messagebox.askyesno(tr("Soltar no mar"), tr("Soltar %s no mar? Não dá para desfazer.") % p.nome,
                               parent=self.raiz):
            self.aq.soltar(p)
            self.foco = self.aq.peixes[0]

    def por_tema(self, k):
        if self.aq.comprar_tema(k):
            self.montar()

    def comprar_semente(self):
        if self.aq.comprar_semente():
            self.fechar_menu()
            self.movendo = "semente"          # a semente sai na ponta do mouse: clique para plantar

    def por_enfeite(self, k):
        if self.aq.comprar_enfeite(k):
            self.movendo = k                  # ja sai da loja na ponta do mouse

    def mostrar_enfeite(self, k):
        e = self.aq.enfeites[k]
        e["visivel"] = not e["visivel"]
        self.aq.salvar()

    def perguntar(self, titulo, texto, inicial=""):
        from tkinter import simpledialog
        r = simpledialog.askstring(titulo, texto, initialvalue=inicial, parent=self.raiz)
        return (r or "").strip()

    def escolher_cidade(self):
        atual = self.aq.config["cidade"]
        n = self.perguntar(tr("Clima"), tr("Cidade (ex.: Curitiba, PR).\nO nome é enviado ao Open-Meteo para buscar o clima."),
                           atual["nome"] if atual else "")
        if n:
            self.aq.avisar(tr("Procurando...") if self.aq.clima.procurar(n[:60]) else tr("Ocupado, tente de novo"))

    def alternar_refeicao(self, h):
        self.mudar("comida_auto", sorted(set(self.aq.config["comida_auto"]) ^ {h})[:12])

    def outro_horario(self):
        n = self.perguntar(tr("Comida automática"), tr("Horário (ex.: 15:30):"))
        if n:
            h = ler_horario(n)
            if h:
                self.mudar("comida_auto", sorted(set(self.aq.config["comida_auto"]) | {h})[:12])
            else:
                self.aq.avisar(tr("Horário inválido"))

    def renomear(self, p):
        n = self.perguntar(tr("Renomear"), tr("Novo nome:"), p.nome)
        if n:
            p.nome = n[:14]
            self.aq.salvar()

    # -- iniciar com o Windows (chave Run do usuario, nao precisa de admin)
    RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def acertar_autostart(self):
        """Aberto com o Tk rapido, mas o Windows ainda inicia este mesmo arquivo com o Python lento: troca."""
        if not WINDOWS or getattr(sys, "frozen", False) or self.tk.TkVersion >= 9:
            return
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN, 0,
                                winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as k:
                novo = autostart_rapido(winreg.QueryValueEx(k, "AquarioASCII")[0], sys.executable, programa())
                if novo:
                    winreg.SetValueEx(k, "AquarioASCII", 0, winreg.REG_SZ, novo)
        except OSError:
            pass                              # nao inicia com o Windows: nada a fazer

    def autostart(self):
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN) as k:
                winreg.QueryValueEx(k, "AquarioASCII")
            return True
        except OSError:
            return False

    def alternar_autostart(self):
        import winreg
        from tkinter import messagebox
        try:
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, self.RUN, 0, winreg.KEY_SET_VALUE) as k:
                if self.autostart():
                    winreg.DeleteValue(k, "AquarioASCII")
                    return
                if getattr(sys, "frozen", False):
                    cmd = '"%s"' % sys.executable
                else:
                    exe = Path(sys.executable).with_name("pythonw.exe")
                    cmd = '"%s" "%s"' % (exe if exe.exists() else sys.executable,
                                         programa())
                winreg.SetValueEx(k, "AquarioASCII", 0, winreg.REG_SZ, cmd)
        except OSError as erro:
            anotar_erro()
            messagebox.showerror(tr("Aquário ASCII"), tr("Não consegui alterar: %s") % erro, parent=self.raiz)

    def tela_cheia(self):
        """Verdadeiro quando ha jogo, video ou apresentacao em tela cheia."""
        if not WINDOWS:
            return False
        import ctypes
        e = ctypes.c_int(0)
        ok = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(e)) == 0
        return ok and e.value in (2, 3, 4)

    # -- diagnostico de travadas: quadros lentos vao para lentidao.log
    def marcar(self, nome):
        self.marcas.append((nome, time.perf_counter()))

    def _coleta(self, fase, info):
        if fase == "start":
            self.gc_ini = time.perf_counter()
        elif getattr(self, "gc_ini", None):
            self.marcas.append(("gc%d(%.0fms)" % (info.get("generation", 0), (time.perf_counter() - self.gc_ini) * 1000),
                                time.perf_counter()))
            self.gc_ini = None

    def anotar_lentidao(self, ini, dt):
        fim = time.perf_counter()
        custo = fim - ini
        r = self.resumo = getattr(self, "resumo", None) or [fim, 0, 0.0, 0.0, 0]
        r[1], r[2], r[3] = r[1] + 1, r[2] + custo, max(r[3], custo)
        r[4] += dt > .1
        if fim - r[0] > 300:                  # a cada 5 min, um resumo do ritmo normal
            self.resumo = None
            self.gravar_lentidao("%s  resumo de 5 min: quadro medio %.1f ms, pior %.0f ms, %d pausas acima de 100 ms\n"
                                 % (time.strftime("%H:%M:%S"), r[2] / r[1] * 1000, r[3] * 1000, r[4]))
        if self.aq.t < 10 or (custo < .05 and dt < .2):
            return
        partes, antes = [], ini
        for nome, t in self.marcas:
            if t - antes > .005 or nome.startswith("gc"):
                partes.append("%s %.0f" % (nome, (t - antes) * 1000))
            antes = t
        self.gravar_lentidao("%s  intervalo %.0f ms  quadro %.0f ms  itens %d  %s\n" % (
            time.strftime("%H:%M:%S"), dt * 1000, custo * 1000, self.tela.total(), ", ".join(partes)))

    @staticmethod
    def gravar_lentidao(linha):
        try:
            log = PASTA / "lentidao.log"
            if log.exists() and log.stat().st_size > 100_000:
                log.replace(PASTA / "lentidao.old.log")
            with open(log, "a", encoding="utf-8") as f:
                f.write(linha)
        except OSError:
            pass

    # -- laco principal
    def quadro(self):
        ini = time.perf_counter()
        dt, self.ultimo = ini - self.ultimo, ini
        self.marcas = []
        if 0 < dt < 1:
            self.fps_real += (1 / dt - self.fps_real) * .05
        self.lento += dt
        if self.lento > 2:
            self.lento = 0
            if ler_pedido():
                self.aq.alimentar()
            self.cuidar_atualizacao()
            self.visibilidade()
            self.conferir_download()
            if papel_de_parede_mudou():
                self.reamostrar_fundo()
            self.marcar("a cada 2s")
        self.rapido += dt
        if self.rapido > .25 and not self.aq.config["topo"] and not self.oculto:
            self.rapido = 0.0
            self.so_area_de_trabalho()
            self.marcar("fundo da tela")
        if self.oculto:                       # escondido: quase nao gasta CPU
            self.aq.passo(.1)
            self.tocar_sino()
            self.prox_quadro = time.perf_counter() + 1
            self.raiz.after(1000, self.quadro)
            return
        if self.atras and not self.aq.config["topo"]:   # coberto por outro programa
            self.aq.passo(min(dt, .5))
            self.tocar_sino()
            self.prox_quadro = time.perf_counter() + .25
            self.raiz.after(250, self.quadro)
            return
        self.aplicar_ret()
        mx = self.raiz.winfo_pointerx() - self.raiz.winfo_rootx()
        my = self.raiz.winfo_pointery() - self.raiz.winfo_rooty()
        dentro = bool(self.arrasto) or (0 <= mx < self.w and 0 <= my < self.h)
        x, y = mx / self.tela.cw, my / self.tela.ch
        self.marcar("janela e mouse")
        self.observar(mx, my)
        g = self.aq.garrafa()
        if self.movendo:
            self.seguir_mouse(x, y)
        elif g:                               # fundo para a garrafa poder ser clicada
            self.cv.coords(self.placa, (g["x"] - 6.5) * self.tela.cw, (g["y"] - .1) * self.tela.ch,
                           (g["x"] + 6.5) * self.tela.cw, (g["y"] + 3.2) * self.tela.ch)
        livre = dentro and not self.arrasto and my > self.pfim and y < CHAO
        self.aq.cursor = (x, y) if livre else None
        sob = self.aq.perto(x, y, .6) if livre and not self.movendo else None
        if not sob and livre and not self.movendo:
            sob = self.aq.planta_em(x, y)     # ou da planta
        if sob:                               # mouse em cima de um peixe: o painel mostra ele
            self.hover = (sob, time.time())
        elif getattr(self, "hover", None) and (time.time() - self.hover[1] > .7 or not dentro):
            self.hover = None
        painel = dentro and not self.movendo and not self.fotografando
        visivel = painel, painel and not self.aq.config["travado"], bool(self.movendo or self.aq.garrafa())
        if visivel != self.mouse_dentro:
            self.mouse_dentro = visivel
            for itens, v in zip(([self.painel], self.moldura, [self.placa]), visivel):
                for item in itens:
                    self.cv.itemconfigure(item, state="normal" if v else "hidden")
        if self.foco not in self.aq.peixes and self.aq.peixes:   # soltou no mar, foi embora...
            self.foco = self.aq.peixes[0]
        self.aq.passo(dt)
        self.tocar_sino()
        self.marcar("simulacao")
        if self.plinhas != self.contar_linhas():
            self.ajustar_painel()
        self.aq.desenhar(self.tela, relogio=not (painel and self.relogio_coberto()))
        self.marcar("desenho")
        if painel:
            self.info()
            self.marcar("painel")
        self.tela.fim()
        self.ui.fim()
        self.pui.fim()
        self.marcar("fim do desenho")
        itens = self.tela.total(), self.ui.total() + self.pui.total()
        if painel and itens != self.ordem and self.ui.marcos is None:
            self.ordem = itens                # so sem marcos: com eles a ordem ja nasce certa
            self.cv.tag_raise("ui")
        self.agendar(ini)
        self.anotar_lentidao(ini, dt)

    def agendar(self, ini):
        """Marca o proximo quadro num horario fixo, para o ritmo nao oscilar."""
        agora = time.perf_counter()
        self.custo += ((agora - ini) - self.custo) * .05
        if self.aq.t > 5 and self.aq.config["fps"] == 60:   # a abertura e sempre mais pesada
            if self.fps == 60 and self.custo > .013:  # PC ocupado: cai para 30 sozinho...
                self.fps = 30
            elif self.fps == 30 and self.custo < .006:   # ...e volta quando alivia
                self.fps = 60
        self.prox_quadro += 1 / self.fps
        if self.prox_quadro < agora - .1:             # atrasou muito: recomeca a contagem
            self.prox_quadro = agora
        self.raiz.after(max(1, round((self.prox_quadro - agora) * 1000)), self.quadro)

    def observar(self, mx, my):
        """Passa ao aquario os sinais do computador que estiverem ligados."""
        m, liga = self.maquina, self.aq.config["reacoes"]
        if not m:
            return
        try:
            clicou = m.clicou()
            self.marcar("cliques")
            perto = 140 * self.dpi
            if (clicou and liga["cliques"] and not self.arrasto and not self.movendo
                    and -perto < mx < self.w + perto and -perto < my < self.h + perto
                    and not (0 <= mx < self.w and CHAO * self.tela.ch <= my < self.h)):
                self.aq.susto(limitar(mx / self.tela.cw, 0, LARGURA), limitar(my / self.tela.ch, 1, CHAO))
            if liga["som"]:
                pico = m.som()                # sobe na hora e desce devagar
                self.aq.som = max(pico, self.aq.som * .88)
            else:
                self.aq.som = 0.0
            self.marcar("som")
            if time.time() >= self.prox_leitura:
                self.prox_leitura = time.time() + 2
                d = liga["desempenho"]
                self.aq.sentir(m.cpu() if d else None, m.mem() if d else None,
                               m.ocioso() if liga["atividade"] else 0.0,
                               m.online() if liga["internet"] else True)
                self.marcar("cpu, memoria e rede")
        except (OSError, ValueError, TypeError, AttributeError):
            anotar_erro()                     # desiste das reacoes, nao do aquario
            self.maquina = None
            self.aq.sentir()
            self.aq.som = 0.0

    def cuidar_atualizacao(self):
        """Chamado a cada 2 s: dispara a busca diaria e trata a resposta."""
        at, cfg = self.atualizador, self.aq.config
        dia = time.time() - cfg["ult_verificacao"] > 86400
        ao_abrir = cfg["instalar_sozinho"] and not getattr(self, "procurou_ao_abrir", False) and self.aq.t > 5
        if ((ao_abrir or (cfg["atualizar_auto"] and dia and self.aq.t > 30))
                and not at.ocupado and not at.resposta):
            self.procurou_ao_abrir = True
            cfg["ult_verificacao"] = int(time.time())
            at.procurar(False)
        resposta, at.resposta = at.resposta, None
        if not resposta:
            return
        if resposta[0] == "nova":
            texto = tr("Versão %s disponível") % nome_versao(resposta[1])
            if cfg["instalar_sozinho"] and not at.manual:   # sem perguntar: baixa, troca e reabre
                self.aq.avisar(tr("Atualizando para a versão %s...") % nome_versao(resposta[1]))
                self.instalar()
            elif at.manual:
                self.perguntar_instalar(resposta)
            else:
                self.aq.avisar(texto + tr(", veja no menu"))
        elif at.manual:
            from tkinter import messagebox
            if resposta[0] == "em_dia":
                messagebox.showinfo(tr("Atualização"), tr("Você já está na versão mais nova (%s).") % VERSAO,
                                    parent=self.raiz)
            else:
                messagebox.showwarning(tr("Atualização"), tr("Não consegui procurar: %s.") % resposta[1],
                                       parent=self.raiz)

    def perguntar_instalar(self, nova):
        from tkinter import messagebox
        texto = tr("Versão %s disponível (você tem a %s).") % (nome_versao(nova[1]), VERSAO)
        if nova[3]:
            texto += "\n\n" + tr("Novidade: ") + nova[3]
        texto += "\n\n" + tr("Instalar agora? O aquário fecha e abre de novo, e seus peixes continuam.")
        if messagebox.askyesno(tr("Atualização"), texto, parent=self.raiz):
            self.instalar()

    def instalar(self):
        from tkinter import messagebox
        nova = self.atualizador.disponivel
        if getattr(sys, "frozen", False):     # baixa o .exe novo sem travar a animacao
            if not self.baixando:
                import threading
                self.baixando = {"pronto": None}
                self.aq.avisar(tr("Baixando a versão %s...") % nome_versao(nova[1]))

                def baixar():
                    try:
                        self.baixando["pronto"] = Atualizador._baixar_binario(nova[2])
                    except Exception as e:
                        self.baixando["pronto"] = e
                threading.Thread(target=baixar, daemon=True).start()
            return
        try:
            instalar_codigo(nova[2], programa())
        except (OSError, ValueError, SyntaxError) as e:
            anotar_erro()
            messagebox.showerror(tr("Atualização"), tr("Não consegui instalar: %s") % e, parent=self.raiz)
            return
        self.reiniciar()

    def conferir_download(self):
        b = self.baixando
        if not b or b["pronto"] is None:
            return
        from tkinter import messagebox
        self.baixando = None
        try:
            if isinstance(b["pronto"], Exception):
                raise b["pronto"]
            trocar_exe(b["pronto"])
        except Exception as e:
            anotar_erro()
            return messagebox.showerror(tr("Atualização"), tr("Não consegui instalar: %s") % e, parent=self.raiz)
        self.reiniciar()

    def voltar_versao(self, anterior):
        from tkinter import messagebox
        if not messagebox.askyesno(tr("Versão anterior"), tr("Voltar para a versão que estava antes da última "
                                   "atualização? O aquário fecha e abre de novo."), parent=self.raiz):
            return
        try:
            if getattr(sys, "frozen", False):
                trocar_exe(anterior.read_bytes())
            else:
                instalar_codigo(anterior.read_text(encoding="utf-8"), programa())
        except (OSError, ValueError, SyntaxError) as e:
            messagebox.showerror(tr("Versão anterior"), tr("Não consegui voltar: %s") % e, parent=self.raiz)
            return
        self.reiniciar()

    def reiniciar(self):
        self.aq.salvar()
        reabrir()
        self.sair()

    def tocar_sino(self):
        if self.aq.sino:
            self.aq.sino = False
            self.raiz.bell()
        placa = self.aq.placa
        if placa and placa is not self.placa_avisada and self.oculto and self.bandeja:
            self.bandeja.notificar(tr("Aquário ASCII"), placa["texto"])   # escondido: avisa pelo Windows
        self.placa_avisada = placa

    # -- bandeja e atalhos
    def visibilidade(self):
        ocultar = self.escondido or (bool(self.aq.config["topo"]) and self.tela_cheia())
        if ocultar != self.oculto:
            self.oculto = ocultar
            self.raiz.withdraw() if ocultar else self.raiz.deiconify()
            if not ocultar:
                self.camada()
                self.ultimo = self.prox_quadro = time.perf_counter()

    def mostrar_esconder(self):
        self.escondido = not self.escondido
        self.visibilidade()

    def menu_no_cursor(self):
        x, y = self.raiz.winfo_pointerx(), self.raiz.winfo_pointery()
        self.menu(type("Clique", (), {"x": 0, "y": 0, "x_root": x, "y_root": y})())

    def atalho(self, i):
        if i == 1:
            self.aq.alimentar()
        elif i == 2:
            self.mostrar_esconder()
        elif i == 3:
            self.menu_no_cursor()

    def alternar_atalhos(self):
        self.mudar("atalhos", not self.aq.config["atalhos"])
        if self.bandeja:
            self.bandeja.ligar_atalhos(self.aq.config["atalhos"])

    # -- foto e GIF
    def retangulo(self):
        return self.raiz.winfo_rootx(), self.raiz.winfo_rooty(), self.w, self.h

    def tirar_foto(self):
        self.fotografando = True              # esconde painel e moldura no proximo quadro
        self.raiz.after(350, self._foto)

    def _foto(self):
        try:
            x, y, w, h = self.retangulo()
            destino = pasta_imagens() / time.strftime("aquario %Y-%m-%d %H-%M-%S.png")
            destino.write_bytes(fazer_png(w, h, capturar_tela(x, y, w, h)))
            self.aq.contas["fotos"] += 1
            self.aq.avisar(tr("Foto salva em Imagens"))
            self.mostrar_arquivo(destino)
        except (OSError, ValueError) as e:
            anotar_erro()
            self.aq.avisar(tr("Não consegui tirar a foto"))
        finally:
            self.fotografando = False

    def gravar_gif(self):
        if self.gif is None:
            self.fotografando, self.gif = True, []
            self.aq.avisar(tr("Gravando 3 segundos..."))
            self.raiz.after(350, self._quadro_gif)

    def _quadro_gif(self):
        try:
            x, y, w, h = self.retangulo()
            self.gif.append(capturar_tela(x, y, w, h))
        except OSError:
            anotar_erro()
            self.gif, self.fotografando = None, False
            return self.aq.avisar(tr("Não consegui gravar"))
        if len(self.gif) < 36:                # 36 quadros a cada 83 ms = 3 s a 12 fps
            return self.raiz.after(83, self._quadro_gif)
        quadros, self.gif, self.fotografando = self.gif, None, False
        self.aq.avisar(tr("Montando o GIF..."))
        import threading

        def montar():
            try:
                destino = pasta_imagens() / time.strftime("aquario %Y-%m-%d %H-%M-%S.gif")
                destino.write_bytes(fazer_gif(w, h, quadros, 8))
                self.raiz.after(0, lambda: (self.aq.avisar(tr("GIF salvo em Imagens")), self.mostrar_arquivo(destino)))
            except Exception:
                anotar_erro()
        threading.Thread(target=montar, daemon=True).start()

    @staticmethod
    def mostrar_arquivo(caminho):
        if WINDOWS:
            import subprocess
            subprocess.Popen(["explorer", "/select,", str(caminho)])

    # -- colecao e amigos
    def enviar_peixe(self, p):
        from tkinter import messagebox
        codigo = codigo_peixe(p)
        self.raiz.clipboard_clear()
        self.raiz.clipboard_append(codigo)
        messagebox.showinfo(tr("Enviar peixe"), tr("O código de %s foi copiado. Mande para seu amigo colar em "
                            "Peixes > Receber peixe de um amigo.\n\nQuem recebe ganha uma cópia, como "
                            "alevino. %s continua com você.\n\n%s") % (p.nome, p.nome, codigo), parent=self.raiz)

    def receber_peixe(self):
        from tkinter import messagebox
        texto = self.perguntar(tr("Receber peixe"), tr("Cole o código que seu amigo mandou:"))
        if texto:
            r = self.aq.receber_peixe(texto)
            if isinstance(r, str):
                messagebox.showwarning(tr("Receber peixe"), r, parent=self.raiz)
            else:
                self.foco = r

    def ver_familia(self):
        tk = self.tk
        if self.janela_familia and self.janela_familia.winfo_exists():
            return self.janela_familia.lift()
        j = self.janela_familia = tk.Toplevel(self.raiz)
        j.title(tr("Árvore da família"))
        j.configure(bg=PAINEL)
        texto = tk.Text(j, bg=PAINEL, fg="#cfe6f7", font=(self.familia, 10), bd=0, padx=14, pady=12,
                        width=60, height=22, highlightthickness=0)
        texto.pack(fill="both", expand=True)
        h = self.aq.historico
        geracoes = {}
        for i, v in h.items():
            geracoes.setdefault(v["geracao"], []).append((i, v))
        for g in sorted(geracoes):
            texto.insert("end", tr("Geração %d") % g + "\n", "titulo")
            for i, v in geracoes[g]:
                pais = tr(" e ").join(h[x]["nome"] for x in v["pais"] if x in h)
                origem = {"inicio": tr("o primeiro"), "loja": tr("veio da loja"), "amigo": tr("presente de um amigo"),
                          "ovo": tr("filho de %s") % pais if pais else tr("nasceu de um ovo")}[v["origem"]]
                texto.insert("end", "  ><> ", "peixe%s" % i)
                texto.tag_configure("peixe%s" % i, foreground=cor(v["matiz"], .9, .65))
                texto.insert("end", "%s, %s%s\n" % (v["nome"], ESPECIES[v["especie"]][0].lower(),
                                                    tr(" lendário") if v["lendario"] else ""))
                texto.insert("end", "      %s%s\n" % (origem, tr(", voltou para o mar") if v["saiu"] else ""), "nota")
            texto.insert("end", "\n")
        texto.tag_configure("titulo", foreground="#ffe2a8", font=(self.familia, 10, "bold"))
        texto.tag_configure("nota", foreground="#7f9bb8")
        texto.configure(state="disabled")

    # -- lembretes
    @staticmethod
    def quando_texto(quando):
        if isinstance(quando, str):
            return tr("todo dia às %s") % quando
        return tr("a cada %d h") % (quando // 60) if quando % 60 == 0 else tr("a cada %d min") % quando

    def alternar_lembrete(self, i):
        lista = [list(x) for x in self.aq.config["lembretes"]]
        lista[i][2] = not lista[i][2]
        self.mudar("lembretes", lista)

    def novo_lembrete(self):
        from tkinter import messagebox
        texto = self.perguntar(tr("Novo lembrete"), tr("O que o peixe deve lembrar?"))[:40]
        if not texto:
            return
        q = self.perguntar(tr("Novo lembrete"), tr("Quando? Digite os minutos (ex.: 90)\nou um horário de todo dia (ex.: 14:30)."))
        quando = int(q) if q.isdigit() and 5 <= int(q) <= 1440 else ler_horario(q) if ":" in q or "h" in q else None
        if not quando:
            return messagebox.showwarning(tr("Novo lembrete"), tr("Não entendi o horário."), parent=self.raiz)
        self.mudar("lembretes", (self.aq.config["lembretes"] + [[texto, quando, True]])[:12])

    def apagar_lembrete(self, i):
        lista = list(self.aq.config["lembretes"])
        del lista[i]
        self.mudar("lembretes", lista)

    # -- o painel: resumo do aquario, lista de peixes ou um peixe so
    APAGADO, BOTAO = "#7f9bb8", "#9fd2f3"

    def no_painel(self, e):
        return (self.mouse_dentro and self.mouse_dentro[0] and self.py <= e.y <= self.pfim
                and e.x <= self.pcol * self.pui.cw)

    def clicar_painel(self, e):
        ux, uy = e.x / self.pui.cw, e.y / self.pui.ch
        for x0, x1, y, acao in self.zonas:
            if x0 - .4 <= ux <= x1 + .4 and abs(uy - y) < .62:
                acao()
                return self.ajustar_painel()

    def ir_vista(self, vista, peixe=None):
        self.vista = vista
        if peixe is not None:
            self.foco = peixe
        self.ajustar_painel()

    def passar_peixe(self, passo):
        ps = self.aq.peixes
        if ps:
            i = ps.index(self.foco) if self.foco in ps else 0
            self.foco = ps[(i + passo) % len(ps)]

    def botao_painel(self, x, y, texto, acao):
        """Texto clicavel no painel (x em letras, y na linha)."""
        self.pui.txt(x, y, texto, self.BOTAO)
        self.zonas.append((x, x + len(texto), y, acao))

    def medidor(self, x, y, rotulo, v, matiz, largura, pct=True, lr=None):
        """Indicador fino: uma linha colorida ate o valor e o resto apagado."""
        t, baixo = self.pui, v < 25 and matiz is not None
        lr = len(rotulo) + 1 if lr is None else lr
        if rotulo:
            t.txt(x, y, rotulo, self.APAGADO)
        cheio = round(limitar(v, 0, 100) / 100 * largura)
        c = "#ff8f6b" if baixo else cor(matiz if matiz is not None else .35, .75, .64)
        if cheio:
            t.txt(x + lr, y, "─" * cheio, c)
        if cheio < largura:
            t.txt(x + lr + cheio, y, "─" * (largura - cheio), "#35506b")
        if pct:
            t.txt(x + lr + largura + 1, y, "%d%%" % limitar(v, 0, 100), "#ff8f6b" if baixo else "#cfe6f7")

    def info(self):
        self.zonas = []
        vista = getattr(self, "vista", "aquario")
        if vista == "peixe" and self.foco not in self.aq.peixes:
            vista = self.vista = "aquario"
        y0 = self.py / self.pui.ch
        sob = self.peixe_do_mouse()
        if sob:
            self.info_peixe(y0, sob)
        elif self.planta_do_mouse():
            self.info_planta(y0, self.planta_do_mouse())
        else:
            {"aquario": self.info_aquario, "lista": self.info_lista, "peixe": self.info_peixe}[vista](y0)
        t = self.pui
        if not self.aq.salvou:
            t.txt(1.5, y0 + 1.2 * self.plinhas + 1.1, tr("! não consegui gravar o save"), "#ff6b6b")
        for x, nome, _ in self.BOTOES:
            self.ui.txt(x, (self.h - self.barra * .55) / self.ui.ch, nome, "#ffe2a8")

    def info_aquario(self, y0):
        t, aq, col = self.pui, self.aq, self.pcol
        n = len(aq.peixes)
        y = y0 + .75
        t.txt(1.5, y, tr("Aquário"), "#f0b84a")
        resto = tr(" · %d Peixes · ") % n if n != 1 else tr(" · 1 Peixe · ")
        t.txt(1.5 + len(tr("Aquário")), y, resto, "#cfe6f7")
        t.txt(1.5 + len(tr("Aquário") + resto), y, "$%d" % aq.moedas, cor(.13, .9, .65))
        rotulo = tr("[Peixes ▼]")
        self.botao_painel(col - 1.5 - len(rotulo), y, rotulo, lambda: self.ir_vista("lista"))
        media = sum(p.saciedade for p in aq.peixes) / n if n else 0
        meia = (col - 3) / 2
        largura = int(max(4, min(12, meia - len(tr("Comida")) - 7)))
        self.medidor(1.5, y + 1.2, tr("Água"), 100 - aq.sujeira, .53, largura, lr=len(tr("Comida")) + 1)
        self.medidor(1.5 + meia, y + 1.2, tr("Comida"), media, .1, largura)
        y -= 1.2                              # o resto sobe uma linha
        # o que esta acontecendo: proxima comida, quem dorme, quem tem fome
        partes = []
        horas = aq.horarios_comida()
        if horas:
            h = time.localtime()
            agora = h.tm_hour * 60 + h.tm_min
            m = min(horas, key=lambda m: (m - agora) % 1440)
            partes.append((tr("Próxima Comida "), self.APAGADO))
            partes.append(("%d:%02d" % divmod(m, 60), "#cfe6f7"))
        dormem = sum(p.dormindo for p in aq.peixes)
        fome = sum(p.saciedade < 20 for p in aq.peixes)
        if dormem:
            partes += [(" · " if partes else "", self.APAGADO), (tr("%d Dormindo") % dormem, "#cfe6f7")]
        if fome:
            partes += [(" · " if partes else "", self.APAGADO), (tr("%d Com Fome") % fome, "#ff8f6b")]
        if not partes:
            partes = [(tr("Todos Bem") if n else tr("Nenhum Peixe Ainda"), self.APAGADO)]
        x = 1.5
        for texto, c in partes:
            if x + len(texto) > col - 1:
                break
            t.txt(x, y + 3.6, texto, c)
            x += len(texto)
        linha = 4.8
        if aq.config["cidade"]:
            c, nome = aq.clima.atual(), aq.config["cidade"]["nome"]
            txt = tr("%s %d°C, umidade %d%%, vento %d km/h") % ((nome,) + c) if c else nome + tr(": buscando o clima...")
            if len(txt) > col - 3:
                txt = txt.replace(tr("umidade"), tr("um.")).replace(" km/h", "")[:int(col) - 3]
            t.txt(1.5, y + linha, txt, "#a9c8e2")
            linha += 1.2
        if aq.cpu is not None:
            t.txt(1.5, y + linha, tr("CPU %d%%  ·  Memória %d%%  ·  %d FPS")
                  % (aq.cpu * 100, (aq.mem or 0) * 100, round(self.fps_real)), cor(.45 - .42 * aq.calor, .7, .66))

    def sinal(self, p):
        """O que o peixe esta fazendo, em uma carinha."""
        if p.dormindo:
            return "zZ"
        if p.saciedade < 20:
            return ":o"
        if p.persegue:
            return ">:("
        if p.com:
            return "♥"
        return ""

    def info_lista(self, y0):
        t, aq, col = self.pui, self.aq, self.pcol
        linhas, colunas, por_pagina = self.linhas_lista()
        paginas = max(1, math.ceil(len(aq.peixes) / por_pagina))
        self.pagina = min(getattr(self, "pagina", 0), paginas - 1)
        y = y0 + .75
        titulo = tr("Peixes (%d)") % len(aq.peixes)
        t.txt(1.5, y, titulo, "#f0b84a")
        if paginas > 1:
            x = 3 + len(titulo)
            self.botao_painel(x, y, "◄", lambda: setattr(self, "pagina", (self.pagina - 1) % paginas))
            t.txt(x + 2, y, "%d/%d" % (self.pagina + 1, paginas), self.APAGADO)
            self.botao_painel(x + 3 + len("%d/%d" % (self.pagina + 1, paginas)), y, "►",
                              lambda: setattr(self, "pagina", (self.pagina + 1) % paginas))
        rotulo = tr("[▲ Fechar]")
        self.botao_painel(col - 1.5 - len(rotulo), y, rotulo, lambda: self.ir_vista("aquario"))
        espaco = (col - 2) / colunas
        largura = 8 if espaco >= 23 else 5 if espaco >= 18 else 3
        for k, p in enumerate(aq.peixes[self.pagina * por_pagina:(self.pagina + 1) * por_pagina]):
            x, yy = 1.5 + (k % colunas) * ((col - 2) / colunas), y + 1.2 * (1 + k // colunas)
            nome = p.nome[:7]
            self.botao_painel(x, yy, nome, lambda p=p: self.ir_vista("peixe", p))
            if p is self.foco:
                t.txt(x - 1, yy, "›", "#f0b84a")
            bem = (p.saciedade + p.humor) / 2
            self.medidor(x + 7, yy, "", bem, .38, largura, pct=False, lr=1)
            t.txt(x + 9 + largura, yy, self.sinal(p), self.APAGADO)

    def info_planta(self, y0, pl):
        t, aq, col = self.pui, self.aq, self.pcol
        g = aq.crescimento(pl)
        y = y0 + .75
        etapa = (tr("Broto") if g < .3 else tr("Crescendo") if g < .7 else tr("Com Botão") if g < 1
                 else tr("Florida"))
        t.txt(1.5, y, tr("Planta"), "#7fd98a")
        t.txt(1.5 + len(tr("Planta")), y, " · " + etapa, self.APAGADO)
        dias = min(4, int(max(0, time.time() - pl["plantou"]) // 86400))
        larg = int(max(4, min(14, col - 30)))
        self.medidor(1.5, y + 1.2, tr("Crescimento"), g * 100, .33, larg)
        t.txt(1.5 + len(tr("Crescimento")) + 1 + larg + 6, y + 1.2,
              tr("Florida") if g >= 1 else tr("Dia %d de 4") % (dias + 1), self.APAGADO)
        t.txt(1.5, y + 2.4, tr("Botão direito em cima dela: arrancar"), self.APAGADO)

    def info_peixe(self, y0, p=None):
        t, aq, col = self.pui, self.aq, self.pcol
        sob_mouse = p is not None
        p = p or self.foco
        y = y0 + .75
        if sob_mouse:                         # so passando o mouse: sem botoes
            x = 1.5
        else:
            self.botao_painel(1.5, y, "◄", lambda: self.passar_peixe(-1))
            x = 3.5
        voltar = tr("[◄ Voltar]")
        espaco = int(col - x - 4 - (0 if sob_mouse else len(voltar) + 3))
        t.txt(x, y, p.nome, cor(p.matiz, .9, .72))
        resto = " · " + " ".join(w[:1].upper() + w[1:] for w in
                                 ("%s %s, %s" % (tr(ESPECIES[p.especie][0]), FASES[p.fase][1], JEITOS[p.jeito])).split(" "))
        resto = resto[:max(0, espaco - len(p.nome))]
        t.txt(x + len(p.nome), y, resto, self.APAGADO)
        if not sob_mouse:
            self.botao_painel(x + len(p.nome) + len(resto) + 1, y, "►", lambda: self.passar_peixe(1))
            self.botao_painel(col - 1.5 - len(voltar), y, voltar, lambda: self.ir_vista("lista"))
        meia = (col - 3) / 2
        lr = max(len(tr(r)) for r in ("Comida", "Confiança")) + 1
        lr2 = max(len(tr(r)) for r in ("Humor", "Crescimento")) + 1
        larg = int(max(4, min(12, meia - lr - 6)))
        larg2 = int(max(4, min(12, meia - lr2 - 6)))
        self.medidor(1.5, y + 1.2, tr("Comida"), p.saciedade, .1, larg, lr=lr)
        self.medidor(1.5 + meia, y + 1.2, tr("Humor"), p.humor, .9, larg2, lr=lr2)
        self.medidor(1.5, y + 2.4, tr("Confiança"), p.confianca, .55, larg, lr=lr)
        self.medidor(1.5 + meia, y + 2.4, tr("Crescimento"), p.progresso(), .35, larg2, lr=lr2)
        dias = int((time.time() - p.nasceu) // 86400)
        amigo, terr = aq.melhor_amigo(p), aq.territorio_de(p)
        partes = [(tr("%d Dia") if dias == 1 else tr("%d Dias")) % dias + (tr(" (Idoso)") if p.velhice() > 0 else ""),
                  tr("Amigo: %s") % (amigo.nome if amigo else "—"),
                  tr("Prefere %s") % tr("Camarão" if p.prefere == "camarao" else "Flocos")]
        if terr:
            partes.append(tr("Cuida de %s") % ENFEITES[terr][0])
        linha = ""
        for parte in partes:
            if len(linha) + len(parte) + 3 > col - 3:
                break
            linha += (" · " if linha else "") + parte
        t.txt(1.5, y + 3.6, linha, self.APAGADO)

    def ajustar_tamanho_painel(self, e):
        """Ctrl + roda do mouse sobre o painel muda o tamanho dele."""
        if not self.no_painel(e):
            return
        opcoes = [.85, 1.0, 1.2, 1.4]
        atual = min(opcoes, key=lambda v: abs(v - self.aq.config["painel_tam"]))
        i = limitar(opcoes.index(atual) + (1 if e.delta > 0 else -1), 0, len(opcoes) - 1)
        self.mudar("painel_tam", opcoes[int(i)])

    def sair(self):
        if self.movendo == "semente":         # fechou sem plantar: devolve a moeda
            self.aq.moedas += PRECO_SEMENTE
        self.aq.salvar()
        if self.bandeja:
            self.bandeja.fechar()
        if WINDOWS:
            try:
                import ctypes
                ctypes.WinDLL("winmm").timeEndPeriod(1)
            except (OSError, AttributeError):
                pass
        self.raiz.destroy()


# ------------------------------------------------------------ modo terminal
class Grade:
    def __init__(self):
        self.limpar()

    def limpar(self):
        self.g = [[(" ", None)] * LARGURA for _ in range(ALTURA)]

    def car(self, x, y, ch, c, tam=1.0, negrito=False):
        i, j = math.floor(x), math.floor(y)
        if 0 <= i < LARGURA and 0 <= j < ALTURA:
            self.g[j][i] = (ch, c)

    def txt(self, x, y, s, c):
        for k, ch in enumerate(s):
            self.car(int(x) + k, y, ch, c)

    def relogio(self, hhmm, t, luz, fx, fy, linhas=(), coberto=lambda x, y: False):
        x0, y0 = 1 + round(fx * (LARGURA - 11)), 2 + round(fy * (CHAO - 4))
        for k, ch in enumerate(hhmm):
            self.car(x0 + k * 2, y0 + .5, ch, cor(k / 6 - t * .02, .75, .68 * luz))
        for i, l in enumerate(linhas):
            self.txt(limitar(x0 + 4 - len(l) // 2, 0, LARGURA - len(l)), y0 + 1.5 + i, l, cor(.5 + i * .08, .6, .72 * luz))

    def ansi(self):
        saida, atual = ["\x1b[H"], None
        for linha in self.g:
            for ch, c in linha:
                if c != atual and ch != " ":
                    atual = c
                    saida.append("\x1b[38;2;%d;%d;%dm" % tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)))
                saida.append(ch)
            saida.append("\x1b[K\r\n")
        return "".join(saida)


def rodar_terminal():
    if not (sys.stdout and sys.stdout.isatty()):
        sys.exit(tr("Abra pelo terminal: python aquario.pyw --terminal"))
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if WINDOWS:
        import msvcrt
        os.system("")                         # liga as cores ANSI no console
        antigo = None

        def tecla():
            return msvcrt.getwch() if msvcrt.kbhit() else ""
    else:
        import select
        import termios
        import tty
        antigo = termios.tcgetattr(sys.stdin)
        tty.setcbreak(sys.stdin)

        def tecla():
            return sys.stdin.read(1) if select.select([sys.stdin], [], [], 0)[0] else ""
    aq, g, foco = Aquario(terminal=True), Grade(), 0
    sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    ultimo, lento = time.perf_counter(), 0.0
    try:
        while True:
            ini = time.perf_counter()
            dt, ultimo = ini - ultimo, ini
            p = aq.peixes[foco % len(aq.peixes)]
            k = tecla().lower()
            if k == "q":
                break
            elif k == "a":
                aq.alimentar()
            elif k == "c":
                aq.carinho(p)
            elif k in ("+", "="):
                aq.redimensionar(p, .2)
            elif k == "-":
                aq.redimensionar(p, -.2)
            elif k == "n":
                aq.comprar_peixe()
            elif k == "l":
                aq.limpar()
            elif k == "p":
                aq.podar()
            elif k == "g":
                aq.abrir_garrafa()
            elif k == "k":
                aq.dar_camarao()
            elif k == "i":
                aq.jogar_isca()
            elif k == "f":
                if aq.sessao:
                    aq.sessao = None
                else:
                    aq.iniciar_foco(25)
            elif k == "\t":
                foco += 1
            elif k == "r":
                aq.config["relogio"] = not aq.config["relogio"]
            lento += dt
            if lento > 2:
                lento = 0
                if ler_pedido():
                    aq.alimentar()
            aq.passo(dt)
            if aq.sino:
                aq.sino = False
                sys.stdout.write("\a")
            g.limpar()
            aq.desenhar(g)
            sys.stdout.write(
                g.ansi() + tr("\x1b[0m %s, %s  comida %s  humor %s  $%d\x1b[K\r\n")
                % (p.nome, FASES[p.fase][1], barra(p.saciedade, 6), barra(p.humor, 6), aq.moedas)
                + tr(" a alimentar  c carinho  l limpar  p podar\x1b[K\r\n"
                     " f foco 25 min  n novo peixe ($30)  i isca ($10)  g garrafa  k camarão ($5)\x1b[K\r\n"
                     " +/- tamanho  tab troca peixe  r relógio  q sair\x1b[K"))
            sys.stdout.flush()
            time.sleep(max(.002, 1 / FPS - (time.perf_counter() - ini)))
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
        if antigo:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, antigo)
        aq.salvar()



# ----------------------------------------------------------------- ingles
USO_EN = """
ASCII Aquarium - a desktop pet made of characters.
Only needs Python's standard library (3.8 or newer).

  Double-click aquario.pyw             sits in a corner of the screen, no window
  python aquario.pyw --terminal        runs inside the terminal
  python aquario.pyw alimentar         drops food into the open aquarium
  python aquario.pyw status            shows how the fish are doing
  python aquario.pyw atualizar         downloads the newest version from GitHub

The save file lives in  <your user folder>/.aquario-ascii/save.json
"""

EN.update({
    # nomes de peixes
    "Bolha": "Bubble", "Escama": "Scale", "Netuno": "Neptune", "Marola": "Ripple", "Pipoca": "Popcorn",
    "Anzol": "Hook", "Maré": "Tide", "Faísca": "Spark", "Lua": "Moon",
    # fases e jeitos
    "alevino": "fry", "filhote": "baby", "jovem": "young", "adulto": "adult", "grande": "big", "gigante": "giant",
    "curioso": "curious", "tímido": "shy", "guloso": "greedy", "brincalhão": "playful", "preguiçoso": "lazy",
    # especies
    "Peixinho": "Little fish", "clássico": "classic", "Peixe-palhaço": "Clownfish", "mora no coral": "lives in the coral",
    "Cascudo": "Pleco", "ajuda a limpar": "helps clean", "Baiacu": "Pufferfish", "infla no susto": "puffs up when scared",
    "Cavalo-marinho": "Seahorse", "flutua em pé": "floats upright", "Água-viva": "Jellyfish",
    "brilha à noite": "glows at night", "Peixe-espada": "Swordfish", "o mais rápido": "the fastest",
    "Tiktaalik": "Tiktaalik", "anda no fundo e sobe para respirar": "walks the floor and comes up to breathe",
    "Náutilo": "Nautilus", "nada de ré, em impulsos": "swims backwards, in pulses",
    "Betta": "Betta", "briga por território": "fights for territory",
    "Moreia": "Moray eel", "mora no navio naufragado": "lives in the shipwreck",
    "Axolote": "Axolotl", "sempre sorrindo, já nasce manso": "always smiling, born tame",
    "Celacanto": "Coelacanth", "fóssil vivo, fica de cabeça para baixo": "living fossil, does headstands",
    "Peixe-voador": "Flying fish", "salta e plana fora da água": "jumps and glides out of the water",
    "Peixe-anjo": "Angelfish", "desliza perto das algas": "glides near the plants",
    "Navio naufragado": "Shipwreck", "Espelho": "Mirror",
    "Plesiossauro": "Plesiosaur", "pescoço longo, sobe a cabeça para respirar": "long neck, lifts its head to breathe",
    "tiktaalik, náutilo, celacanto e plesiossauro juntos": "tiktaalik, nautilus, coelacanth and plesiosaur together",
    "Vivo": "Bright", "Pastel": "Pastel", "Escuro": "Dark", "Neon": "Neon", "Especiais": "Special", "Tom": "Tone",
    "Pintar": "Paint", "Corpo": "Body", "Cauda": "Tail", "Cauda Igual": "Same Tail", "Branco": "White",
    "Prata": "Silver", "Grafite": "Graphite", "Dourado": "Gold", "Cobre": "Copper", "Rosé": "Rosé",
    "Semente devolvida: +$%d": "Seed refunded: +$%d", "Arrancar esta planta": "Pull out this plant",
    "Para arrancar outra: botão direito em cima dela": "To pull out another: right-click on it",
    "Broto": "Sprout", "Crescendo": "Growing", "Com Botão": "Budding", "Florida": "In bloom", "Planta": "Plant",
    "Dia %d de 4": "Day %d of 4", "Botão direito em cima dela: arrancar": "Right-click on it: pull out",
    "Amigo: %s": "Friend: %s", "Prefere %s": "Likes %s", "Cuida de %s": "Guards the %s",
    "dar uma volta": "do a loop", "saltar": "jump", "desenhe um círculo com o mouse perto dele": "draw a circle with the mouse near it",
    "clique duas vezes nele": "double-click it", "Adestrador": "Trainer", "um peixe aprendeu um truque": "a fish learned a trick",
    "Cartão de visita": "Calling card", "salvou o cartão de um peixe": "saved a fish card",
    "chegou da loja": "came from the shop", "nasceu no aquário": "was born in the aquarium", "chegou de presente": "arrived as a gift",
    "chegou ao aquário": "arrived at the aquarium", "teve um filhote: %s": "had a baby: %s", "ficou amigo de %s": "became friends with %s",
    "virou %s": "became %s", "fez %s": "turned %s", "venceu uma corrida": "won a race",
    "%s aprendeu a %s!": "%s learned to %s!", "aprendeu a %s": "learned to %s",
    "Truque, %s: %s": "Trick, %s: %s", "aprendido": "learned", "precisa ser manso": "needs to be tame",
    "Cartão de %s...": "%s's card...", ", lendário": ", legendary", "Idade": "Age", "%d dias (%s)": "%d days (%s)",
    "Comida Preferida": "Favorite Food", "Truques": "Tricks", "Momentos Marcantes": "Special Moments",
    "camarão": "shrimp", "flocos": "flakes", "cartao": "card", "Cartão salvo em Imagens": "Card saved in Pictures",
    "Não consegui salvar o cartão": "Couldn't save the card", "Código de %s copiado": "%s's code copied",
    "Copiar código": "Copy code", "Salvar imagem": "Save image",
    "Claro, para papel de parede claro": "Light, for light wallpapers", "Caçador de ovos": "Egg hunter",
    "achou todos os ovinhos de Páscoa": "found all the Easter eggs", "Parabéns!": "Happy birthday!",
    "um peixe fez aniversário": "a fish had a birthday", "1 mês": "1 month", "%d meses": "%d months",
    "1 ano": "1 year", "%d anos": "%d years", "O aquário faz %s!": "The aquarium turns %s!", "%s faz %s!": "%s turns %s!",
    "Desde %s: %d filhotes, %d de %d visitantes vistos": "Since %s: %d babies, %d of %d visitors seen",
    "%s e %s: melhores amigos": "%s and %s: best friends", "Achou todos os ovinhos!": "Found all the eggs!",
    "???: vem da ostra": "???: comes from the oyster", "Resumo do aquário": "Aquarium summary",
    "Álbum (%d)...": "Album (%d)...", "GIF": "GIF", "Foto": "Photo", "não consegui abrir": "couldn't open it",
    "Mostrar na pasta": "Show in folder",
    "Sobre o Aquário ASCII...": "About ASCII Aquarium...", "Criado por %s": "Made by %s", "Licença %s": "License: %s",
    "Uso pessoal, educacional e sem fins lucrativos: livre.": "Personal, educational and nonprofit use: free.",
    "Uso comercial: só com autorização do autor.": "Commercial use: only with the author's permission.",
    "Ao copiar ou modificar, mantenha o crédito.": "If you copy or change it, keep the credit.",
    "Abrir no GitHub": "Open on GitHub",
    "O Tk 9 deixa o aquário mais lento no Windows.\nInstale o Python 3.13 e abra por \"Abrir o Aquario.cmd\".":
        "Tk 9 makes the aquarium slower on Windows.\nInstall Python 3.13 and open with \"Abrir o Aquario.cmd\".",
    "Túnel de pedra": "Stone tunnel", "Ostra com pérola": "Pearl oyster", "Fonte termal": "Hot spring",
    "Sino submerso": "Sunken bell", "Ruínas de Atlântida": "Ruins of Atlantis", "Comedouro": "Feeder",
    "Caracol": "Snail", "Camarãozinho": "Little shrimp", "Pérola": "Pearl",
    "Semente de planta (%d de %d)": "Plant seed (%d of %d)", "Arrancar a planta mais nova": "Pull out the newest plant",
    "Pérola rara": "Rare pearl", "pegou uma pérola da ostra": "picked a pearl from the oyster",
    "Mão verde": "Green thumb", "uma planta cresceu até florir": "a plant grew until it bloomed",
    "Passagem secreta": "Secret passage", "20 passagens pelo túnel": "20 trips through the tunnel",
    "Pedra de bolhas": "Bubble stone", "Farol submarino": "Underwater lighthouse",
    "Roda d'água": "Water wheel", "Pista de corrida": "Race track", ", precisa da pedra de bolhas": ", needs the bubble stone",
    "Corrida": "Race", "Corrida em andamento": "Race in progress", "Os peixes estão dormindo": "The fish are asleep",
    "Apostar em %s": "Bet on %s", "Só assistir": "Just watch", "Se o seu peixe ganhar, a aposta dobra": "If your fish wins, the bet doubles",
    "corrida!": "race!", "vai!": "go!", "%s venceu! A aposta rendeu $%d": "%s won! The bet paid $%d",
    "%s venceu a corrida": "%s won the race", "O plâncton está brilhando!": "The plankton is glowing!",
    "Noite brilhante": "Glowing night", "viu o plâncton brilhar": "saw the plankton glow",
    "Elevador de bolhas": "Bubble elevator", "10 subidas na corrente de bolhas": "10 rides up the bubble stream",
    "Na torcida": "Cheering", "assistiu a uma corrida": "watched a race",
    "Pé quente": "Lucky charm", "ganhou uma aposta na corrida": "won a bet on a race",
    "Museu vivo": "Living museum", "tiktaalik, náutilo e celacanto juntos": "tiktaalik, nautilus and coelacanth together",
    # visitantes
    "Polvo": "Octopus", "Tubarão": "Shark", "Baleia": "Whale", "Golfinho": "Dolphin", "Patos": "Ducks", "Navio": "Ship",
    "Tartaruga": "Turtle", "Arraia": "Stingray", "Lula": "Squid", "Sardinhas": "Sardines", "Mergulhador": "Diver",
    "Garrafa com mensagem": "Message in a bottle", "Peixe-lanterna": "Anglerfish", "Submarino": "Submarine",
    "Monstro do lago": "Lake monster", "OVNI": "UFO", "Trenó": "Sleigh", "Barco fantasma": "Ghost ship",
    "só à noite": "only at night", "só em dezembro": "only in December", "só em outubro": "only in October",
    "muito raro": "very rare", "raro": "rare",
    # recados da garrafa
    "beba água!": "drink some water!", "alongue as costas": "stretch your back", "hoje vai dar certo": "today will go well",
    "salve seu trabalho": "save your work", "um abraço do mar": "a hug from the sea", "faça um backup": "make a backup",
    "olhe para longe um pouco": "look far away for a bit",
    # temas, enfeites, brinquedos, ambiente
    "Recife": "Reef", "Abismo": "Abyss", "Fósforo verde": "Green phosphor", "Natal": "Christmas",
    "Coral": "Coral", "Âncora": "Anchor", "Baú do tesouro": "Treasure chest", "Castelo": "Castle",
    "Bolinha": "Ball", "Anel de mergulho": "Diving ring",
    "Água salgada": "Salt water", "Água doce": "Fresh water", "Areia": "Sand", "Cascalho": "Gravel", "Pedras": "Stones",
    "Sem algas": "No plants", "Poucas": "Few", "Médias": "Some", "Muitas": "Many",
    "Fitas": "Ribbons", "Arbustos": "Bushes", "Folhas": "Leaves",
    "Raios de luz": "Light rays", "Partículas na água": "Particles in the water", "Bolhas": "Bubbles",
    "Brilho nos peixes": "Fish glow", "Luz do dia e da noite": "Day and night light",
    "Chuva quando chove na cidade": "Rain when it rains in your city", "Enfeites de datas especiais": "Holiday decorations",
    "Cliques fazem ondas": "Clicks make ripples", "Acompanhar seu ritmo de uso": "Follow your activity",
    "CPU e memória": "CPU and memory", "Avisar se a internet cair": "Warn if the internet goes down",
    "Dançar com o som do PC": "Dance to the PC's sound",
    "Beber água": "Drink water", "Alongar e levantar": "Stand up and stretch", "Postura!": "Posture!",
    "Olhar para longe por 20 s": "Look far away for 20 s",
    # conquistas
    "Primeira refeição": "First meal", "um peixe comeu": "a fish ate", "Banquete": "Feast",
    "200 flocos comidos": "200 flakes eaten", "Amigo dos peixes": "Fish friend", "50 carinhos": "50 pets",
    "Já é gente grande": "All grown up", "um peixe adulto": "an adult fish", "Colosso": "Colossus",
    "um peixe gigante": "a giant fish", "Casa cheia": "Full house", "6 peixes juntos": "6 fish together",
    "Cabeça no lugar": "In the zone", "1 sessão de foco": "1 focus session", "Maratona": "Marathon",
    "20 sessões de foco": "20 focus sessions", "Água cristalina": "Crystal clear", "5 limpezas": "5 cleanings",
    "Jardineiro": "Gardener", "5 podas": "5 trims", "Decorador": "Decorator", "todos os enfeites": "every decoration",
    "Família": "Family", "nasceu um filhote": "a baby was born", "Colecionador": "Collector",
    "4 espécies juntas": "4 species together", "Vigia do mar": "Sea watcher", "viu 6 visitantes": "saw 6 visitors",
    "Conhece o oceano": "Ocean expert", "viu 14 visitantes": "saw 14 visitors", "Correio marítimo": "Sea mail",
    "abriu uma garrafa": "opened a bottle", "Lenda viva": "Living legend", "nasceu um peixe lendário": "a legendary fish was born",
    "Lanche da madrugada": "Midnight snack", "alimentou entre 0h e 4h": "fed between midnight and 4 am",
    "Acrobata": "Acrobat", "10 passagens pelo anel": "10 swims through the ring", "Chef do mar": "Sea chef",
    "5 camarões servidos": "5 shrimp served", "Tá com você!": "Tag, you're it!",
    "peixes brincaram de pega-pega": "fish played tag", "Amizade": "Friendship",
    "recebeu um peixe de presente": "got a fish as a gift", "Fotógrafo": "Photographer",
    "tirou uma foto do aquário": "took a photo of the aquarium", "Dinastia": "Dynasty",
    "um peixe da 3ª geração": "a 3rd generation fish", "Não estamos sós": "We are not alone", "viu o OVNI": "saw the UFO",
    "Que susto!": "What a scare!", "sobreviveu ao tubarão": "survived the shark",
    # avisos e efeitos
    "+%d moedas": "+%d coins", "Faltam %d moedas": "You need %d more coins",
    "Código inválido. Confira se copiou tudo.": "Invalid code. Check that you copied all of it.",
    "O aquário está cheio.": "The aquarium is full.", "%s chegou de presente!": "%s arrived as a gift!",
    "%s voltou para o mar": "%s went back to the sea", "Algo se aproxima...": "Something is coming...",
    "%s e %s": "%s and %s", "%s botaram um ovo!": "%s laid an egg!", "Nasceu %s%s!": "%s%s was born!",
    ", um peixe lendário": ", a legendary fish", "Foco concluído! Hora da pausa": "Focus done! Time for a break",
    "Fim da pausa": "Break is over", "foco": "focus", "pausa": "break", "Conquista: ": "Achievement: ",
    "Clima de %s, %s": "Weather for %s, %s", "Clima de ": "Weather for ",
    "Não achei a cidade (há internet?)": "City not found (is the internet on?)",
    "A internet voltou!": "The internet is back!", "A internet caiu": "The internet is down",
    "pega-pega!": "tag!", "Mensagem: ": "Message: ", "%s cresceu!": "%s grew!", "[sem internet]": "[no internet]",
    # atualizacao e erros
    "o arquivo baixado não é do Aquário ASCII": "the downloaded file is not ASCII Aquarium",
    "não reconheci o arquivo do GitHub": "couldn't recognize the file from GitHub",
    "não achei o .exe no GitHub": "couldn't find the .exe on GitHub",
    "o arquivo baixado não é um programa válido": "the downloaded file is not a valid program",
    "não consegui ler a tela": "couldn't read the screen", "sem conexão com o GitHub (%s)": "no connection to GitHub (%s)",
    # menu
    "Aquário ASCII": "ASCII Aquarium", "Mostrar o aquário": "Show the aquarium", "Alimentar": "Feed",
    "Fazer carinho": "Pet", "Dar um camarão": "Give a shrimp", "Abrir a garrafa!": "Open the bottle!",
    "Limpar a água (%d%% suja)": "Clean the water (%d%% dirty)", "Podar as algas (%d%% altas)": "Trim the plants (%d%% overgrown)",
    "Melhor amigo: %s": "Best friend: %s", "%s ainda não tem amigos": "%s has no friends yet",
    "Cuida de: %s": "Guards: %s", "Esperam comida às %s": "They expect food at %s",
    "Ainda aprendendo seus horários de comida": "Still learning your feeding times", "Confiança em você: %s": "Trusts you: %s",
    "alta (manso)": "a lot (tame)", "baixa (arisco)": "little (skittish)", "média": "somewhat",
    "Instalar a versão %s": "Install version %s", "Peixes": "Fish", "Ovo: nasce em %d min": "Egg: hatches in %d min",
    "Renomear %s...": "Rename %s...", "Aumentar %s": "Make %s bigger", "Diminuir %s": "Make %s smaller",
    "Soltar %s no mar...": "Release %s into the sea...", "Enviar %s a um amigo...": "Send %s to a friend...",
    "Receber peixe de um amigo...": "Receive a fish from a friend...", "Nadar em cardume": "Swim in schools",
    "Loja   $%d": "Shop   $%d", "Peixe novo (%d de %d)": "New fish (%d of %d)", "Formar casal": "Pair up",
    "Isca para visitantes": "Bait for visitors", "Brinquedos": "Toys", "Enfeites": "Decorations", "Temas": "Themes",
    ", já é seu": ", already yours", "Aquário": "Aquarium", "Tema": "Theme", "Mais temas na Loja": "More themes in the Shop",
    "Enfeites e brinquedos": "Decorations and toys", "Mover %s com o mouse": "Move the %s with the mouse",
    "Compre na Loja": "Buy them in the Shop", "Chão": "Floor", "Algas": "Plants", "Efeitos": "Effects",
    "Fundo transparente": "Transparent background",
    "Contorno no tom do papel de parede": "Letter edges match the wallpaper",
    "Letras nítidas, sem contorno (reinicia)": "Crisp letters, no outline (restarts)", "Relógio e clima": "Clock and weather", "Mostrar relógio": "Show clock",
    "Mover com o mouse (clique para soltar)": "Move with the mouse (click to drop)", "Posições prontas": "Preset positions",
    "Em cima": "Top", "No meio": "Middle", "Embaixo": "Bottom", "à esquerda": "left", "no centro": "center",
    "à direita": "right", "Cidade do clima: %s...": "Weather city: %s...", "escolher": "choose",
    "Desligar o clima": "Turn weather off", "Foco": "Focus", "Cancelar %s": "Cancel %s",
    "Focar %d min (ganha $%d)": "Focus %d min (earn $%d)", "Coleção": "Collection",
    "Espécies   %d de %d": "Species   %d of %d", "Visitantes   %d de %d": "Visitors   %d of %d",
    "Conquistas   %d de %d": "Achievements   %d of %d", "???: conquista secreta": "???: secret achievement",
    "Árvore da família...": "Family tree...", "Tirar uma foto": "Take a photo", "Gravar um GIF de 3 s": "Record a 3 s GIF",
    "Ajustes": "Settings", "Janela": "Window", "Sempre por cima das janelas": "Always on top of windows",
    "Só na área de trabalho": "Desktop only", "Travar posição e tamanho": "Lock position and size",
    "Canto da tela": "Screen corner", "Superior esquerdo": "Top left", "Superior direito": "Top right",
    "Inferior esquerdo": "Bottom left", "Inferior direito": "Bottom right", "Voltar ao tamanho padrão": "Reset size",
    "Iniciar com o Windows": "Start with Windows", "Esconder (volta pelo ícone perto do relógio)":
        "Hide (bring it back from the icon by the clock)",
    "Zoom do desenho": "Drawing zoom", "Pequeno": "Small", "Médio": "Medium", "Grande": "Large", "Enorme": "Huge",
    "Missões do dia   %d de %d": "Daily missions   %d of %d", "Todas: +%d de bônus": "All of them: +%d bonus",
    " (ganho)": " (earned)", "Dias seguidos: %d": "Days in a row: %d", "Gorjeta de hoje: %d de %d": "Today's tips: %d of %d",
    "Visita diária: +%d moedas": "Daily visit: +%d coins",
    "Visita diária: +%d moedas (%d dias seguidos)": "Daily visit: +%d coins (%d days in a row)",
    "Missão: %s +%d": "Mission: %s +%d", "Missões do dia completas! +%d": "Daily missions done! +%d",
    "Gorjeta dos peixes felizes: +%d": "Tips from happy fish: +%d",
    "Faça carinho em todos os peixes": "Pet every fish", "Dê um camarão": "Give a shrimp",
    "Alimente no horário de sempre": "Feed at the usual time", "Alimente os peixes 3 vezes": "Feed the fish 3 times",
    "Limpe o aquário": "Clean the tank", "Pode as algas": "Trim the plants", "Faça uma sessão de foco": "Do a focus session",
    "Pegue uma moeda afundando": "Catch a sinking coin", "Leve um peixe para passear": "Take a fish for a ride",
    "Tesouros   %d de %d": "Treasures   %d of %d", "???: aparece ao limpar o aquário": "???: shows up when you clean the tank",
    "Moeda antiga": "Old coin", "Concha rara": "Rare shell", "Dente de tubarão": "Shark tooth",
    "Achou: %s! +%d moedas": "Found: %s! +%d coins", "Cardume migrando": "Migrating school",
    "Prefere": "Likes", "Flocos": "Flakes", " (Idoso)": " (Elder)",
    "Surpresa": "Surprise", "Escolher...": "Choose...", "Novo %s": "New %s", "Cor": "Color", "Corpo": "Body",
    "Nome": "Name", "Comprar $%d": "Buy $%d",
    "Tamanho do painel": "Panel size", "Muito grande": "Very large",
    "Dica: Ctrl + roda do mouse sobre o painel": "Tip: Ctrl + mouse wheel over the panel",
    "Aquário": "Aquarium", " · %d Peixes · ": " · %d Fish · ", " · 1 Peixe · ": " · 1 Fish · ",
    "[Peixes ▼]": "[Fish ▼]", "[▲ Fechar]": "[▲ Close]", "[◄ Voltar]": "[◄ Back]",
    "Água": "Water", "Comida": "Food", "(Média)": "(Average)", "Próxima Comida ": "Next Feeding ",
    "%d Dormindo": "%d Sleeping", "%d Com Fome": "%d Hungry", "Todos Bem": "All Good",
    "Nenhum Peixe Ainda": "No Fish Yet", "CPU %d%%  ·  Memória %d%%  ·  %d FPS": "CPU %d%%  ·  Memory %d%%  ·  %d FPS",
    "Peixes (%d)": "Fish (%d)", "%d Dia": "%d Day", "%d Dias": "%d Days",
    "Humor": "Mood", "Crescimento": "Growth", "Confiança": "Trust", "Melhor Amigo": "Best Friend",
    "Território": "Territory", "Idade": "Age", "Alta": "High", "Baixa": "Low", "Média": "Medium",
    "Fluidez": "Smoothness", "Suave, 60 fps (PC folgado)": "Smooth, 60 fps (idle PC)", "Leve, 30 fps": "Light, 30 fps",
    " (PC ocupado, usando 30)": " (PC busy, using 30)", "Lembretes": "Reminders", "Novo lembrete...": "New reminder...",
    "Apagar": "Delete", "Comida automática": "Automatic feeding", "Outro horário...": "Another time...",
    "Reações ao PC": "PC reactions", "Atalhos de teclado": "Keyboard shortcuts", "Ligados": "On",
    "Ctrl+Alt+A  alimentar": "Ctrl+Alt+A  feed", "Ctrl+Alt+H  esconder e mostrar": "Ctrl+Alt+H  hide and show",
    "Ctrl+Alt+M  abrir o menu": "Ctrl+Alt+M  open the menu", "  (em uso por outro programa)": "  (used by another program)",
    "Atualização": "Updates", "Procurando...": "Searching...", "Procurar agora": "Check now",
    "Instalar sozinho, sempre que abrir": "Install by itself every time it starts",
    "Atualizando para a versão %s...": "Updating to version %s...",
    "Procurar sozinho uma vez por dia": "Check automatically once a day",
    "Voltar para a versão anterior...": "Go back to the previous version...", "Salvar e sair": "Save and quit",
    # caixas de dialogo
    "Soltar no mar": "Release into the sea", "Soltar %s no mar? Não dá para desfazer.": "Release %s into the sea? This can't be undone.",
    "Clima": "Weather", "Cidade (ex.: Curitiba, PR).\nO nome é enviado ao Open-Meteo para buscar o clima.":
        "City (e.g. Lisbon, PT).\nThe name is sent to Open-Meteo to look up the weather.",
    "Ocupado, tente de novo": "Busy, try again", "Horário (ex.: 15:30):": "Time (e.g. 15:30):",
    "Horário inválido": "Invalid time", "Renomear": "Rename", "Novo nome:": "New name:",
    "Não consegui alterar: %s": "Couldn't change it: %s", "Versão %s disponível": "Version %s available",
    ", veja no menu": ", see the menu", "Você já está na versão mais nova (%s).": "You already have the newest version (%s).",
    "Não consegui procurar: %s.": "Couldn't check: %s.", "Versão %s disponível (você tem a %s).": "Version %s available (you have %s).",
    "Novidade: ": "What's new: ",
    "Instalar agora? O aquário fecha e abre de novo, e seus peixes continuam.":
        "Install now? The aquarium will close and reopen, and your fish will stay.",
    "Baixando a versão %s...": "Downloading version %s...", "Não consegui instalar: %s": "Couldn't install: %s",
    "Versão anterior": "Previous version",
    "Voltar para a versão que estava antes da última atualização? O aquário fecha e abre de novo.":
        "Go back to the version before the last update? The aquarium will close and reopen.",
    "Não consegui voltar: %s": "Couldn't go back: %s", "Foto salva em Imagens": "Photo saved to Pictures",
    "Não consegui tirar a foto": "Couldn't take the photo", "Gravando 3 segundos...": "Recording 3 seconds...",
    "Não consegui gravar": "Couldn't record", "Montando o GIF...": "Building the GIF...",
    "GIF salvo em Imagens": "GIF saved to Pictures", "Enviar peixe": "Send a fish",
    "O código de %s foi copiado. Mande para seu amigo colar em Peixes > Receber peixe de um amigo.\n\nQuem recebe ganha uma cópia, como alevino. %s continua com você.\n\n%s":
        "%s's code was copied. Send it to a friend to paste in Fish > Receive a fish from a friend.\n\nThey get a copy as a fry. %s stays with you.\n\n%s",
    "Receber peixe": "Receive a fish", "Cole o código que seu amigo mandou:": "Paste the code your friend sent:",
    "Árvore da família": "Family tree", "Geração %d": "Generation %d", " e ": " and ", "o primeiro": "the first one",
    "veio da loja": "came from the shop", "presente de um amigo": "a gift from a friend", "filho de %s": "child of %s",
    "nasceu de um ovo": "hatched from an egg", " lendário": " legendary", ", voltou para o mar": ", went back to the sea",
    "todo dia às %s": "every day at %s", "a cada %d h": "every %d h", "a cada %d min": "every %d min",
    "Novo lembrete": "New reminder", "O que o peixe deve lembrar?": "What should the fish remind you of?",
    "Quando? Digite os minutos (ex.: 90)\nou um horário de todo dia (ex.: 14:30).":
        "When? Type the minutes (e.g. 90)\nor a time of day (e.g. 14:30).",
    "Não entendi o horário.": "I didn't understand the time.",
    # painel
    "%d dia": "%d day", "%d dias": "%d days", ", de %s": ", child of %s", "comida": "food", "humor": "mood",
    "cresce": "growth", "água": "water", "moedas": "coins",
    "%s %d°C, umidade %d%%, vento %d km/h": "%s %d°C, humidity %d%%, wind %d km/h", "umidade": "humidity", "um.": "hum.",
    ": buscando o clima...": ": getting the weather...", "cpu %d%%  ·  memória %d%%  ·  %d fps": "cpu %d%%  ·  memory %d%%  ·  %d fps",
    "! não consegui gravar o save": "! couldn't write the save file",
    "[alimentar]": "[feed]", "[carinho]": "[pet]",
    # terminal e linha de comando
    "Abra pelo terminal: python aquario.pyw --terminal": "Open it from a terminal: python aquario.pyw --terminal",
    "\x1b[0m %s, %s  comida %s  humor %s  $%d\x1b[K\r\n": "\x1b[0m %s, %s  food %s  mood %s  $%d\x1b[K\r\n",
    " a alimentar  c carinho  l limpar  p podar\x1b[K\r\n f foco 25 min  n novo peixe ($30)  i isca ($10)  g garrafa  k camarão ($5)\x1b[K\r\n +/- tamanho  tab troca peixe  r relógio  q sair\x1b[K":
        " a feed  c pet  l clean  p trim\x1b[K\r\n f focus 25 min  n new fish ($30)  i bait ($10)  g bottle  k shrimp ($5)\x1b[K\r\n +/- size  tab next fish  r clock  q quit\x1b[K",
    "Nenhum aquário salvo ainda.": "No saved aquarium yet.", "%-14s %-8s comida %s  humor %s": "%-14s %-8s food %s  mood %s",
    "Feche o aquário antes de atualizar pelo terminal.": "Close the aquarium before updating from the terminal.",
    "Procurando no GitHub...": "Checking GitHub...", "Instalar? [s/N] ": "Install? [y/N] ",
    "Pronto! Abra o aquário de novo.": "Done! Open the aquarium again.", "O aquário não está aberto.": "The aquarium isn't open.",
    "Comida a caminho!": "Food on the way!", "O aquário já está aberto.": "The aquarium is already open.",
})


def descrever(p, jeito=False, comum=True):
    """'Bolha, peixe-palhaço adulto, curioso' / 'Bubble, curious adult clownfish'."""
    mostra = comum or p.especie != "comum"
    especie = ESPECIES[p.especie][0].lower()
    if IDIOMA == "en":
        texto = "%s, %s%s%s" % (p.nome, JEITOS[p.jeito] + " " if jeito else "", FASES[p.fase][1],
                                " " + especie if mostra else "")
        return texto + (", legendary" if p.lendario else "")
    texto = "%s, %s%s%s" % (p.nome, especie + " " if mostra else "", FASES[p.fase][1], " lendário" if p.lendario else "")
    return texto + (", " + JEITOS[p.jeito] if jeito else "")


def aplicar_idioma(idioma):
    """Escolhe o idioma e traduz os catalogos. Chamado uma vez, ao abrir."""
    global IDIOMA
    IDIOMA = idioma if idioma in ("pt", "en") else "pt"
    if IDIOMA == "en" and not getattr(aplicar_idioma, "feito", False):
        aplicar_idioma.feito = True
        for tabela in (EFEITOS, AGUAS, CHAOS, TIPOS_ALGA, JEITOS):
            for k in tabela:
                tabela[k] = tr(tabela[k])
        for tabela in (DENSIDADES, BRINQUEDOS, REACOES, TEMAS, ENFEITES, VISITANTES):
            for k, v in tabela.items():
                tabela[k] = (tr(v[0]),) + tuple(v[1:])
        for k, v in ESPECIES.items():
            ESPECIES[k] = (tr(v[0]),) + tuple(v[1:5]) + (tr(v[5]),)
        for k, v in CONQUISTAS.items():
            CONQUISTAS[k] = (tr(v[0]), tr(v[1])) + tuple(v[2:])
        FASES[:] = [(x, tr(n)) for x, n in FASES]
        NOMES[:] = [tr(n) for n in NOMES]
        RECADOS[:] = [tr(n) for n in RECADOS]
        for i, l in enumerate(LEMBRETES_PRONTOS):
            LEMBRETES_PRONTOS[i] = [tr(l[0])] + l[1:]
    x, botoes = 2.5, []
    for texto, acao in ((tr("[alimentar]"), "alimentar"), (tr("[carinho]"), "carinho"),
                        ("[-]", "-"), ("[+]", "+"), ("[menu]", "menu")):
        botoes.append((x, texto, acao))
        x += len(texto) + 2
    Janela.BOTOES = botoes


# ----------------------------------------------------------------- comandos
def ler_pedido():
    """Outro terminal pediu comida? (python aquario.pyw alimentar)"""
    try:
        (PASTA / "alimentar").unlink()
        return True
    except OSError:
        return False


def status():
    d = carregar()
    if not d:
        return print(tr("Nenhum aquário salvo ainda."))
    for p in map(Peixe, d["peixes"]):
        print(tr("%-14s %-8s comida %s  humor %s") % (p.nome, FASES[p.fase][1],
                                                  barra(p.saciedade), barra(p.humor)))


def anotar_erro():
    """Sem console ninguem veria o erro, entao ele vai para um arquivo."""
    import traceback
    try:
        with open(PASTA / "erro.log", "a", encoding="utf-8") as f:
            f.write(time.strftime("\n%d/%m/%Y %H:%M:%S\n") + traceback.format_exc())
    except OSError:
        pass


def atualizar_pelo_terminal():
    if travar() is None:
        return print(tr("Feche o aquário antes de atualizar pelo terminal."))
    at = Atualizador()
    print(tr("Procurando no GitHub..."))
    at._procurar()
    r = at.resposta
    if r[0] == "em_dia":
        return print(tr("Você já está na versão mais nova (%s).") % VERSAO)
    if r[0] == "erro":
        return print(tr("Não consegui procurar: %s.") % r[1])
    print(tr("Versão %s disponível (você tem a %s).") % (nome_versao(r[1]), VERSAO), r[3])
    if input(tr("Instalar? [s/N] ")).strip().lower()[:1] in ("s", "y"):
        instalar_codigo(r[2], programa())
        print(tr("Pronto! Abra o aquário de novo."))


def main():
    cfg = carregar().get("config") or {}
    aplicar_idioma(cfg.get("idioma") if cfg.get("idioma") in ("pt", "en") else idioma_do_sistema())
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "status":
        return status()
    reaberto = "--reabrir" in sys.argv
    if reaberto:
        sys.argv.remove("--reabrir")
        arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "atualizar":
        return atualizar_pelo_terminal()
    if arg == "--icone" and len(sys.argv) > 2:     # usado para montar o .exe
        return Path(sys.argv[2]).write_bytes(icone_ico())
    if arg not in ("", "--terminal", "alimentar"):
        return print(__doc__ if IDIOMA == "pt" else USO_EN)
    trava = travar()
    for _ in range(40 if reaberto else 0):    # espera a versao antiga terminar de fechar
        if trava:
            break
        time.sleep(.25)
        trava = travar()
    if arg == "alimentar":
        if trava:
            return print(tr("O aquário não está aberto."))
        (PASTA / "alimentar").touch()
        return print(tr("Comida a caminho!"))
    if not trava:
        if sys.stdout:
            print(tr("O aquário já está aberto."))
        return
    if arg == "--terminal":
        rodar_terminal()
    else:
        try:
            Janela().raiz.mainloop()
        except Exception:
            anotar_erro()
            raise


if __name__ == "__main__":
    main()
