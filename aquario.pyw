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
"""
import bisect
import colorsys
import json
import math
import os
import random
import sys
import time
from functools import lru_cache
from pathlib import Path

VERSAO = "1.5.1"                  # suba a cada envio ao GitHub: e o que o atualizador compara
REPOSITORIO = "gustavo-B-bueno/aquario-ascii-ptbr"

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
MAX_PEIXES = 8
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
                 "reacoes": None, "fps": 60, "agua": "salgada", "chao": "areia",
                 "algas": "medias", "tipos_alga": ["fita", "arbusto", "folha"], "efeitos": None,
                 "atualizar_auto": True, "ult_verificacao": 0}
EFEITOS = {"raios": "Raios de luz", "particulas": "Partículas na água",
           "bolhas": "Bolhas", "brilho": "Brilho nos peixes"}
AGUAS = {"salgada": "Água salgada", "doce": "Água doce"}
CHAOS = {"areia": "Areia", "cascalho": "Cascalho", "pedras": "Pedras"}
DENSIDADES = {"nenhuma": ("Sem algas", 0.0), "poucas": ("Poucas", .35),
              "medias": ("Médias", .65), "muitas": ("Muitas", 1.01)}
TIPOS_ALGA = {"fita": "Fitas", "arbusto": "Arbustos", "folha": "Folhas"}
# jeito de cada peixe: muda como ele reage a voce
JEITOS = {"curioso": "curioso", "timido": "tímido", "guloso": "guloso",
          "brincalhao": "brincalhão", "preguicoso": "preguiçoso"}
BRINQUEDOS = {"bola": ("Bolinha", 15), "anel": ("Anel de mergulho", 25)}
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
    "natal": ("Natal", 40, (30, 52, 84), (14, 24, 48), "#2a3038")}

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
        r" |#####| |#####| "])}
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
    "espada": ("Peixe-espada", 70, .9, 1.6, True, "o mais rápido")}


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
    return ("><" + corpo * n + "°>",)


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

CONTAS = ("flocos", "carinhos", "focos", "limpezas", "podas", "filhotes", "lendarios", "garrafas", "aneis", "camaroes", "pegas")
# nome, descricao, secreta, teste
CONQUISTAS = {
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
    "ovni": ("Não estamos sós", "viu o OVNI", True, lambda a: "ovni" in a.vistos),
    "susto": ("Que susto!", "sobreviveu ao tubarão", True, lambda a: "tubarao" in a.vistos)}

PRECO_CASAL, PRECO_ISCA = 20, 10
MASTIGAR = ("*chomp*", "*crunch*", "*munch*", "gulp", "nhac", "*nham*")
MOEDAS_INICIAIS = 50
DIAS_ATE_SUJAR, DIAS_ATE_CRESCER_ALGA = 3, 4
HORAS_CHOCAR, HORAS_ENTRE_OVOS = 1, 12


# -------------------------------------------------------------------- peixe
class Peixe:
    def __init__(self, d=None):
        d = d if isinstance(d, dict) else {}
        self.nome = str(d.get("nome") or random.choice(NOMES))[:14]
        self.matiz = _numero(d.get("matiz"), random.random(), 0, 1)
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
        self.x = LARGURA * random.uniform(.2, .8)
        self.y = random.uniform(CHAO * .35, CHAO * .8)
        self.vx, self.vy = random.choice((-3, 3)), 0.0
        self.lado = self.virando = math.copysign(1, self.vx)   # -1 esquerda, 1 direita
        self.fase_nado = random.random() * 6
        self.alvo, self.troca_alvo = (self.x, self.y), 0.0
        self.pisca = random.uniform(1, 5)
        self.dormindo = False
        self.tam = self.tamanho_alvo()

    def dados(self):
        return {k: getattr(self, k) for k in
                ("nome", "especie", "jeito", "matiz", "corpo", "xp", "saciedade", "humor", "ajuste", "nasceu",
                 "lendario", "pais")}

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

    def meio(self, terminal=False):
        """Metade do comprimento."""
        return len(self.linhas(terminal)[0]) * (1.0 if terminal else self.tam) / 2

    def alto(self, terminal=False):
        """Metade da altura."""
        return len(self.linhas(terminal)) * (1.0 if terminal else self.tam) / 2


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
        raise ValueError("o arquivo baixado não é do Aquário ASCII")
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
    COMMITS = "https://api.github.com/repos/%s/commits?path=aquario.pyw&per_page=1" % REPOSITORIO

    def __init__(self):
        self.ocupado = False
        self.resposta = None          # ("nova", versao, texto, novidade), ("em_dia",) ou ("erro", motivo)
        self.disponivel = None        # a ultima ("nova", ...) encontrada
        self.manual = False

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
        try:
            texto = self._baixar(self.ARQUIVO)
            versao = ler_versao(texto)
            if not versao:
                self.resposta = ("erro", "não reconheci o arquivo do GitHub")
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
            self.resposta = ("erro", "sem conexão com o GitHub (%s)" % type(e).__name__)
        finally:
            self.ocupado = False


def reabrir(argumentos=()):
    """Abre de novo este programa; o novo processo espera este fechar."""
    import subprocess
    exe = sys.executable
    if WINDOWS and not getattr(sys, "frozen", False):
        w = Path(exe).with_name("pythonw.exe")
        exe = str(w) if w.exists() else exe
    cmd = [exe] if getattr(sys, "frozen", False) else [exe, str(Path(__file__).resolve())]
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
            a = self._json(self.TEMPO, latitude=cidade["lat"], longitude=cidade["lon"],
                           current="temperature_2m,relative_humidity_2m,wind_speed_10m")["current"]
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
            self.peixes = [Peixe({"nome": "Bolha", "matiz": 0.08, "corpo": "("})]
        self.relogio_real = _numero(d.get("visto"), time.time(), 0, 1e11)
        self._ler_estado(d.get("estado") if isinstance(d.get("estado"), dict) else {})
        usar_tema(self.config["tema"])
        self.clima = Clima()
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
        c["fps"] = c["fps"] if c["fps"] in (30, 60) else 60
        c["atualizar_auto"] = c["atualizar_auto"] is not False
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
        self.temas = {"recife"} | set(lista("temas", TEMAS))
        if self.config["tema"] not in self.temas:
            self.config["tema"] = "recife"
        enf = e.get("enfeites") if isinstance(e.get("enfeites"), dict) else {}
        self.enfeites = {k: {"x": _numero(v.get("x"), .5, 0, 1), "visivel": v.get("visivel") is not False}
                         for k, v in enf.items() if k in ENFEITES and isinstance(v, dict)}
        b = e.get("brinquedos") if isinstance(e.get("brinquedos"), dict) else {}
        self.brinquedos = {k: {"visivel": v.get("visivel") is not False}
                           for k, v in b.items() if k in BRINQUEDOS and isinstance(v, dict)}
        self.sujeira = _numero(e.get("sujeira"), 0, 0, 100)
        self.mato = _numero(e.get("mato"), 0, 0, 100)
        self.coruja = e.get("coruja") is True
        self.ultimo_ovo = _numero(e.get("ultimo_ovo"), 0, 0, 1e11)
        o = e.get("ovo")
        self.ovo = None
        if isinstance(o, dict):
            self.ovo = {"x": _numero(o.get("x"), .5, 0, 1), "nasce": _numero(o.get("nasce"), 0, 0, 1e11),
                        "matiz": _numero(o.get("matiz"), .5, 0, 1), "corpo": o.get("corpo"),
                        "especie": o.get("especie"), "jeito": o.get("jeito"),
                        "lendario": o.get("lendario") is True, "pais": str(o.get("pais") or "")}

    def salvar(self):
        self.ult_save = self.t
        self.salvou = gravar({
            "versao": 2, "visto": time.time(), "config": self.config,
            "peixes": [p.dados() for p in self.peixes],
            "estado": {"moedas": self.moedas, "contas": self.contas, "conquistas": self.conquistas,
                       "vistos": sorted(self.vistos), "temas": sorted(self.temas),
                       "enfeites": self.enfeites, "brinquedos": self.brinquedos, "sujeira": self.sujeira, "mato": self.mato,
                       "coruja": self.coruja, "ultimo_ovo": self.ultimo_ovo, "ovo": self.ovo}})

    def passar_tempo(self):
        agora = time.time()
        horas = max(0.0, agora - self.relogio_real) / 3600
        self.relogio_real = agora
        ajuda = max(.3, 1 - .35 * sum(p.especie == "cascudo" for p in self.peixes))
        self.sujeira = min(100, self.sujeira + ajuda * horas / 24 / DIAS_ATE_SUJAR * 100)
        self.mato = min(100, self.mato + horas / 24 / DIAS_ATE_CRESCER_ALGA * 100)
        for p in self.peixes:
            p.saciedade = max(0.0, p.saciedade - 100 / HORAS_ATE_FOME * horas)
            # o humor caminha devagar para a saciedade; o peixe nunca morre
            meta = max(p.saciedade - max(0, self.sujeira - 60) * .6, 15)
            p.humor += (meta - p.humor) * (1 - math.exp(-horas / 4))

    # -- acoes de cuidado
    def alimentar(self, x=None, n=5, manual=True):
        x = LARGURA * random.uniform(.2, .8) if x is None else x
        if manual and time.localtime().tm_hour < 4:
            self.coruja = True
        for _ in range(min(n, 40 - len(self.comida))):
            self.comida.append({"x": limitar(x + random.uniform(-2.5, 2.5), 1, LARGURA - 1),
                                "y": random.uniform(.6, 1.8), "f": random.random() * 6,
                                "vida": 40.0, "c": random.choice("o°.o:"),
                                "h": random.uniform(.08, .13)})

    def dar_camarao(self):
        if not self.gastar(PRECO_CAMARAO):
            return False
        self.comida.append({"x": LARGURA * random.uniform(.2, .8), "y": 1.0, "f": random.random() * 6,
                            "vida": 60.0, "c": "&", "h": .02, "camarao": True})
        self.contas["camaroes"] += 1
        return True

    def comprar_brinquedo(self, k):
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

    def carinho(self, p=None):
        p = p or min(self.peixes, key=lambda q: q.humor)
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
            self.avisar("+%d moedas" % n)

    def gastar(self, n):
        if self.moedas < n:
            self.avisar("Faltam %d moedas" % (n - self.moedas))
            return False
        self.moedas -= n
        return True

    def vagas(self):
        return MAX_PEIXES - len(self.peixes) - bool(self.ovo)

    def comprar_peixe(self, especie="comum"):
        if self.vagas() <= 0 or not self.gastar(ESPECIES[especie][1]):
            return None
        # escolhe a cor mais distante das que ja existem
        matiz = max((random.random() for _ in range(30)), key=lambda h: min(
            min(abs(h - p.matiz), 1 - abs(h - p.matiz)) for p in self.peixes))
        matiz = {"palhaco": .05, "cascudo": .09}.get(especie, matiz)
        return self._chegar(Peixe({"nome": self._nome_livre(), "matiz": matiz, "especie": especie}))

    def _nome_livre(self):
        usados = {p.nome for p in self.peixes}
        return random.choice([n for n in NOMES if n not in usados] or NOMES)

    def _chegar(self, p):
        self.peixes.append(p)
        self.salvar()
        return p

    def soltar(self, p):
        if len(self.peixes) > 1 and p in self.peixes:
            self.peixes.remove(p)
            self.avisar("%s voltou para o mar" % p.nome)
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
        self.avisar("Algo se aproxima...")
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
                    "pais": "%s e %s" % (a.nome, b.nome)}
        self.ultimo_ovo = time.time()
        for p in (a, b):
            self.efeito(p.x, p.y - 1.2 * p.tam, "<3", .95)
        self.avisar("%s botaram um ovo!" % self.ovo["pais"])
        self.salvar()

    def chocar(self):
        o, self.ovo = self.ovo, None
        p = Peixe({"nome": self._nome_livre(), "matiz": o["matiz"], "corpo": o["corpo"],
                   "especie": o.get("especie"), "jeito": o.get("jeito"), "lendario": o["lendario"], "pais": o["pais"]})
        p.x, p.y = 1 + o["x"] * (LARGURA - 2), CHAO - 1.2
        self.contas["filhotes"] += 1
        self.contas["lendarios"] += p.lendario
        self.festa(p.x, p.y)
        self.avisar("Nasceu %s%s!" % (p.nome, ", um peixe lendário" if p.lendario else ""))
        return self._chegar(p)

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
            self.avisar("Foco concluído! Hora da pausa")
            self.ganhar(s["min"])
            self.salvar()
        else:
            self.sessao = None
            self.avisar("Fim da pausa")

    def linhas_relogio(self):
        linhas = []
        if self.sessao:
            seg = max(0, math.ceil(self.sessao["fim"] - time.time()))
            linhas.append("%s %02d:%02d" % (self.sessao["tipo"], seg // 60, seg % 60))
        clima = self.clima.atual() if self.config["cidade"] else None
        if clima:
            linhas.append("%d°C  %d%%" % clima[:2])
        return linhas

    # -- tarefas que bastam uma vez por segundo
    def _a_cada_segundo(self):
        self._sessao()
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
                self.avisar("Conquista: " + nome)
                self.ganhar(25 if secreta else 10)
                self.salvar()
        self._receber_cidade()
        self.clima.manter(self.config["cidade"])

    def _receber_cidade(self):
        c, self.clima.achada = self.clima.achada, None
        if c:
            self.config["cidade"] = c
            self.clima.dados, self.clima.proxima = None, 0.0
            self.avisar("Clima de %s, %s" % (c["nome"], c["regiao"]) if c["regiao"] else "Clima de " + c["nome"])
            self.salvar()
        elif c is False:
            self.avisar("Não achei a cidade (há internet?)")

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
            self.avisar("A internet voltou!" if online else "A internet caiu")

    def susto(self, x, y):
        """Clique perto do aquario: onda na agua e peixes se afastando."""
        if len(self.ondas) < 6:
            self.ondas.append([x, y, 0.0])
        for p in self.peixes:
            dx, dy = p.x - x, (p.y - y) * 2
            d = math.hypot(dx, dy)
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
        self.passar_tempo()
        hora = time.localtime().tm_hour
        self.noite = hora >= HORA_DORMIR or hora < HORA_ACORDAR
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

        if self.esponja is not None:
            self.esponja += LARGURA / 2.5 * dt
            if self.esponja > LARGURA:
                self.esponja = None
                self.contas["limpezas"] += 1
                self.ganhar(3 if self.sujeira >= 40 else 0)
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
            self.avisar("Mensagem: " + random.choice(RECADOS))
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
        self.efeito(a.x, a.y - 1.6, "pega-pega!", .3, 0, -.8, 1.6)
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
        if p.olhar:
            p.olhar[2] -= dt
            if p.olhar[2] <= 0:
                p.olhar = None
        com_fome = p.saciedade < (99.5 if p.jeito == "guloso" else 96)
        presa = min(self.comida, key=lambda c: (c["x"] - p.x) ** 2 + 4 * (c["y"] - p.y) ** 2,
                    default=None) if com_fome else None
        v, perigo = self.visita, False
        if v and v["tipo"] == "tubarao":
            perigo = abs(p.x - v["x"]) < 18 + meio
        sono = 120 if p.jeito == "preguicoso" else 300
        b = self.brincadeira
        dormindo = (self.noite or self.ocioso > sono) and not presa and not self.cursor and not perigo
        p.dormindo = dormindo
        if perigo and esp == "baiacu":
            p.inflado = 1.5
        if perigo:                            # foge para cima ou para baixo do tubarao
            presa = None
            meio_tub = v["y"] + 3
            espaco_baixo = CHAO - meio_tub > meio_tub - self.nivel
            alvo = (p.x + math.copysign(10, p.x - v["x"]), CHAO - 1 if espaco_baixo else 2 + self.nivel)
            vel = 13.0
        elif presa:
            dx = presa["x"] - p.x
            ax = presa["x"] - math.copysign(meio * .8, dx) if abs(dx) > meio else presa["x"]
            alvo, vel = (ax, presa["y"]), (14.0 if p.jeito == "guloso" else 12.0)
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
        elif (self.cursor and esp != "medusa" and not self.noite
              and (p.jeito == "timido" or p.humor > (20 if p.jeito == "curioso" else 40))):
            if p.jeito == "timido":           # se esconde perto do fundo, longe do mouse
                s = math.copysign(1, p.x - self.cursor[0])
                alvo, vel = (p.x + s * 12, CHAO - 2.5), 7.0
            else:
                i = self.peixes.index(p)      # cada um para num lugar em volta do mouse
                perto = 1.5 if p.jeito == "curioso" else 3
                alvo = (self.cursor[0] + math.cos(i * 2.4 + self.t * .5) * (meio + perto),
                        self.cursor[1] + math.sin(i * 2.4 + self.t * .7) * 2.2)
                vel = 7.5 if p.jeito == "curioso" else 6.0
        elif self.juntos and ESPECIES[esp][4] and not dormindo:
            i = self.peixes.index(p)          # formacao em fileiras atras do alvo comum
            k = min(1.0, LARGURA / 60)
            alvo = (self.alvo_cardume[0] + (i % 3 - 1) * 11 * k,
                    self.alvo_cardume[1] + (i // 3 - .5 * ((len(self.peixes) - 1) // 3)) * 2.6 + i % 3 % 2)
            vel = 5.5
        elif p.rota and self.tem("anel") and not dormindo:
            alvo, vel = p.rota[0], 5.5            # vai ate a frente do anel e atravessa
            if abs(alvo[0] - p.x) + abs(alvo[1] - p.y) < 1.6:
                p.rota.pop(0)
                if not p.rota:
                    ax, ay = self.anel()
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
                p.troca_alvo = random.uniform(4, 10)
                gosta = p.jeito in ("brincalhao", "curioso")
                if not dormindo and esp not in ("cascudo", "medusa"):
                    if self.tem("anel") and random.random() < (.45 if gosta else .15):
                        ax, ay = self.anel()
                        s = math.copysign(1, ax - p.x)
                        p.rota = [(ax - s * (meio + 4), ay), (ax + s * (meio + 5), ay)]
                    elif self.tem("bola") and random.random() < (.45 if gosta else .12):
                        p.mira_bola = self.t + 6
            alvo, vel = p.alvo, (.9 if dormindo else (2.4 + p.humor * .03) * (.8 + .4 * self.ritmo))
            if p.jeito == "preguicoso":
                vel *= .7
        if esp == "medusa":                   # sobe em impulsos
            alvo = (alvo[0], alvo[1] - 2.5 * math.sin(self.t * 1.6 + p.matiz * 9))
        vel *= ESPECIES[esp][3] if not perigo else 1
        dx, dy = alvo[0] - p.x, (alvo[1] - p.y) * 2
        dist = math.hypot(dx, dy) or 1
        vel *= min(1, dist / 3)
        k = min(1, dt * (4 if presa or perigo else 3 if b and p in (b["pega"], b["foge"]) else 1.6))
        if not presa:                         # peixes nao ficam um em cima do outro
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
        if dormindo and random.random() < dt * .35:
            self.efeito(p.x + meio * p.lado, p.y - .8, "z", .6, .4, -.7, 2.5)
        if perigo and random.random() < dt * .8:
            self.efeito(p.x, p.y - p.tam, "!", .12, 0, -1.5, .8)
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
                p.humor = min(100, p.humor + (10 if camarao else 3))
                p.xp += XP_POR_FLOCO * (6 if camarao else 1)
                if camarao:
                    p.ult_som = -9.0          # o "yum" sempre aparece

                self.contas["flocos"] += 1
                p.mastiga = .9
                boca = p.x + math.copysign(p.meio(self.terminal), c["x"] - p.x)   # a comida esta do lado da boca
                if self.t - p.ult_som > 1.1:          # um recado por vez, para nao poluir
                    p.ult_som = self.t
                    self.efeito(boca, p.y - p.alto(self.terminal) - .6,
                                "yum!" if camarao else random.choice(MASTIGAR), .13, p.lado * .3, -.8, 1.3)
                for _ in range(random.randint(1, 2)):
                    self.bolhas.append([boca + random.uniform(-.5, .5), p.y - .4, random.random() * 6, .2])
                if p.fase > antes:
                    self.efeito(p.x, p.y - 1.8, p.nome + " cresceu!", .15, 0, -.8, 3.0)
                    self.festa(p.x, p.y)
                    self.salvar()
                return

    # -- desenho: so chama r.car (um caractere), r.txt (uma linha) e r.relogio
    def desenhar(self, r, relogio=True):
        t = self.t
        luz = .72 if self.noite else 1.0
        natal = self.config["tema"] == "natal"
        self._recortar()
        fx = self.config["efeitos"]
        doce = self.config["agua"] == "doce"
        tom = (.47 if doce else .55) + .42 * self.calor
        if fx["raios"] and not self.noite and not self.terminal:
            self._raios(r)
        for i in range(math.ceil(LARGURA)):  # superficie: uma camada atras, outra na frente
            o2 = math.sin(i * .31 - t * 1.25) + .6 * math.sin(i * .13 + t * .7)
            y = .5 + self.nivel + o2 * .12
            if o2 > .2 and not self.coberto(i + .5, y):
                r.car(i + .5, y, "~", cor(tom + .03, .6, (.24 + o2 * .05) * luz))
            o = math.sin(i * .45 + t * 1.6) + math.sin(i * .21 - t * 1.1)
            y = .85 + self.nivel + o * .14
            brilho = math.sin(i * 1.7 + t * .9) * math.sin(i * .53 - t * .7) > .8
            if not self.coberto(i + .5, y):
                r.car(i + .5, y, "'" if brilho else "~" if o > -.6 else "-",
                      cor(tom + o * .02, .5 if brilho else .9, (.88 if brilho else .55 + o * .08) * luz))
        if fx["particulas"] and not self.terminal:
            fundo = max(1.0, CHAO - 2.5 - self.nivel)
            for k, (px, py, v, f) in enumerate(self.particulas[:int(LARGURA * .6)]):
                y = 2 + self.nivel + (py * fundo + t * .12 * v) % fundo
                x = (px * LARGURA + math.sin(t * .35 * v + f) * 1.4) % LARGURA
                if not self.coberto(x, y):
                    r.car(x, y, "." if k % 3 else "·", cor(tom, .4, (.30 + .1 * math.sin(t + f)) * luz), .8)
        if natal:
            for k in range(int(LARGURA / 3)):
                y = (t * (.7 + k % 4 * .2) + k * 5.77) % CHAO
                r.car((k * 7.3 + math.sin(t * .6 + k) * 1.5) % LARGURA, y, "*" if k % 3 else ".",
                      cor(.56, .3, .75 * luz), .8)
        linhas = self.linhas_relogio()
        mostra = bool(self.config["relogio"])
        r.rel_a = (2.5 if mostra else 0) + len(linhas)
        if relogio and (mostra or linhas):
            r.relogio(time.strftime("%H:%M") if mostra else "", t, luz, *self.config["pos_relogio"], linhas, self.coberto)
        if self.visita:
            self._desenhar_visita(r, luz)
        for alga in self.alguns_algas():
            if alga[0] > LARGURA - 1:
                break
            self._desenhar_alga(r, alga, luz)
        if self.tem("anel"):
            ax, ay = self.anel()
            for k in range(14):
                a = k * math.pi / 7 + t * .3
                r.car(ax + math.cos(a) * 1.9, ay + math.sin(a) * 1.25, "o", cor(.13, .9, (.55 + .12 * math.sin(a * 2 + t)) * luz))
        for arte, x, y, h in self.figuras:
            self._figura(r, arte, x, y, h, .66 * luz)
        if self.ovo:
            x = 1 + self.ovo["x"] * (LARGURA - 2)
            quase = self.ovo["nasce"] - time.time() < 120
            x += math.sin(t * 12) * .15 if quase else 0
            for i, ch in enumerate("(°)"):
                r.car(x + (i - 1) * .8, CHAO - .45, ch, cor(self.ovo["matiz"], .6, .78 * luz), 1.1, True)
        for c in self.comida:
            r.car(c["x"], c["y"], c["c"], cor(c["h"], .95, .62 * min(1, c["vida"] / 4)), 1.15, True)
        for b in self.bolhas:
            r.car(b[0], b[1], "." if b[3] < .5 else "o" if b[3] < .85 else "O",
                  cor(.53, .8, .72 * luz), .8)
        for x, y, idade in self.ondas:
            for k in range(16):
                a = k * math.pi / 8
                oy = y + math.sin(a) * idade * 4.5
                if .7 + self.nivel < oy < CHAO:
                    r.car(x + math.cos(a) * idade * 9, oy, ".", cor(.53, .7, .75 * (1 - idade / 1.2)))
        if self.config["efeitos"]["brilho"] and not self.terminal:
            for p in self.peixes:             # primeiro o brilho de todos, depois os corpos
                self._desenhar_peixe(r, p, luz, True)
        for p in self.peixes:
            self._desenhar_peixe(r, p, luz)
        if not self.online:
            p = self.peixes[0]
            self._centrado(r, p.x, max(1.6, p.y - p.alto(self.terminal) - 1.2), "[sem internet]", cor(.0, .9, .65))
        self._desenhar_sujeira(r, luz)
        for x, y, txt, h, _, _, vida, total in self.efeitos:
            c = cor(h, .95, .25 + .45 * min(1, vida / total * 1.6))
            if len(txt) == 1:
                if y < CHAO:
                    r.car(x, y, txt, c)
            else:
                self._centrado(r, x, max(1.5, y), txt, c)
        self._desenhar_chao(r, luz, natal)
        if self.tem("bola"):
            b = self.bola
            listra = int(b["giro"] * 1.5) % 2
            r.car(b["x"], b["y"], "O", cor(0.0 if listra else .14, .9, .62 * luz), 1.5, True)
            r.car(b["x"], b["y"], "-" if listra else "|", cor(.55, .2, .95 * luz), .9, True)
        if self.avisos:
            txt, vida = self.avisos[0]
            self._centrado(r, LARGURA / 2, CHAO * .55, txt, cor(.14, .95, .3 + .4 * min(1, vida * 2)))

    def _raios(self, r):
        """Faixas de luz descendo na diagonal, bem fracas."""
        t = self.t
        for k in range(max(1, int(LARGURA / 16))):
            x0 = (k * 16.7 + 8 + math.sin(t * .07 + k) * 3) % (LARGURA + 8)
            forca = .5 + .5 * math.sin(t * .4 + k * 2.1)
            altura = int(CHAO * .7)
            for j in range(0, altura, 2):         # tracejado: luz, nao chuva
                x, y = x0 - j * .55, 1.8 + self.nivel + j
                if 0 < x < LARGURA and not self.coberto(x, y):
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
            ax, ay = x + o * min(.13 * (j + 1), 1.1), CHAO - .4 - j * .92
            ponta = j == alt - 1
            luzinha = (.30 + .25 * j / alt + .03 * o + (.14 if ponta else 0)) * luz + self._clarao(ax, ay)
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
                if not self.coberto(ax + dx, ay):
                    r.car(ax + dx, ay, ch, c)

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
        self.figuras, self.silhuetas = [], []
        for k, e in self.enfeites.items():
            if e["visivel"]:
                arte = BAU_ABERTO if k == "bau" and self.t % 14 > 10 else ENFEITES[k][3]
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

    def coberto(self, x, y):
        for x0, y0, larg, linhas in self.silhuetas:
            j = math.floor(y - y0)
            if 0 <= j < len(linhas) and linhas[j][0] - .3 <= x - x0 <= linhas[j][1] + .3:
                return True
        return False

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

    def _desenhar_peixe(self, r, p, luz, halo=False):
        arte = p.linhas(self.terminal)
        n, alt = len(arte[0]), len(arte)
        medusa = p.especie == "medusa"
        virado = p.lado < 0 and not medusa
        giro = 1 if medusa else max(.35, abs(p.lado))
        passo = (1.0 if self.terminal else p.tam) * giro
        desce = 1.0 if self.terminal else p.tam * .95
        sat = .35 + .65 * min(1, p.saciedade / 35)      # com fome, a cor desbota
        olho = "-" if p.dormindo or p.pisca < 0 else "°" if p.saciedade > 15 else "."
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
                if ch == " ":
                    continue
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
                    c = cor(matiz + rabo * faixa + .02 * math.sin(self.t * 2 + i),
                            sat, (.60 + .08 * math.sin(self.t * 3 - i * .8)) * luz)
                x = p.x + (i - (n - 1) / 2) * passo * sentido + balanco
                y = p.y + onda + self.som * .9 * math.sin(self.t * 7 + p.matiz * 6) + (j - (alt - 1) / 2) * desce
                ch = ch.translate(ESPELHO) if virado else ch
                if halo:
                    r.car(x, y, ch, cor(matiz + rabo * faixa, .85, .17 * min(luz, 1)), p.tam * 1.45)
                    continue
                r.car(x, y, ch, c, p.tam, True)
                if p.fase >= 3 and not self.terminal and alt == 1 and i == n // 2 and p.especie != "cascudo":
                    c2 = cor(matiz + .12, sat, .55 * luz)
                    r.car(x, y - .55 * p.tam, "\\" if virado else "/", c2, p.tam * .6, True)
                    r.car(x, y + .6 * p.tam, "/" if virado else "\\", c2, p.tam * .5, True)
        if p.lendario and not halo and int(self.t * 2 + p.matiz * 9) % 3 == 0:
            r.car(p.x + math.sin(self.t * 3) * p.meio(self.terminal), p.y - p.alto() - .4, "*", cor(.14, .9, .75))


# 3x5 pontinhos para cada digito
DIGITOS = {
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111",
    "3": "111001111001111", "4": "101101111001001", "5": "111100111001111",
    "6": "111100111101111", "7": "111001001001001", "8": "111101111101111",
    "9": "111101111001111"}


# ------------------------------------------------- modo area de trabalho (Tk)
CHAVE = "#02060c"                     # cor que o Windows torna transparente
PAINEL = "#0b1a2b"


class Tela:
    """Desenha no Canvas reaproveitando os mesmos itens a cada quadro."""

    def __init__(self, cv, familia, px, tag="cena"):
        self.cv, self.familia, self.tag = cv, familia, tag
        self.px, self.rel_a = px, 2.5         # rel_a = altura do relogio, em linhas
        self.cw, self.ch = self.px * .56, self.px * 1.08
        self.itens, self.estado, self.n = [], [], 0

    def _por(self, x, y, txt, c, px, negrito, anc):
        fonte = (self.familia, -max(6, round(px)), "bold" if negrito else "normal")
        x, y = round(x), round(y)
        novo = (x, y, txt, c, fonte, anc)
        i = self.n
        self.n += 1
        if i == len(self.itens):
            self.itens.append(self.cv.create_text(x, y, text=txt, fill=c, font=fonte, anchor=anc,
                                                  tags=self.tag))
            self.estado.append(novo)
            return
        velho, item = self.estado[i], self.itens[i]
        if novo == velho:
            return
        if velho[:2] != novo[:2]:
            self.cv.coords(item, x, y)
        if velho[2:] != novo[2:]:
            self.cv.itemconfigure(item, text=txt, fill=c, font=fonte, anchor=anc)
        self.estado[i] = novo

    def car(self, x, y, ch, c, tam=1.0, negrito=False):
        self._por(x * self.cw, y * self.ch, ch, c, self.px * tam, negrito, "center")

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
                    if not coberto(x0 + 9.5, y0 + y):
                        self.car(x0 + 9.5, y0 + y, "•", cor(.55, .3, .8 * luz))
                continue
            px = x0 + (0, 4.6, 0, 11.4, 16)[k]
            for i, b in enumerate(DIGITOS[d]):
                if b == "1":
                    cx = px + i % 3 * 1.2
                    if coberto(cx, y0 + i // 3 * .62):
                        continue
                    self.car(cx, y0 + i // 3 * .62, "•",
                             cor((cx - x0) / 35 + .27 - t * .02, .75, .68 * luz))

    def fim(self):
        for i in range(self.n, len(self.itens)):
            if self.estado[i][2]:
                self.cv.itemconfigure(self.itens[i], text="")
                self.estado[i] = self.estado[i][:2] + ("",) + self.estado[i][3:]
        self.n = 0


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
                ("GetTopWindow", w.HWND, [w.HWND]),
                ("GetWindow", w.HWND, [w.HWND, w.UINT]),
                ("GetAncestor", w.HWND, [w.HWND, w.UINT]),
                ("IsWindowVisible", w.BOOL, [w.HWND]),
                ("FindWindowExW", w.HWND, [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR]),
                ("GetClassNameW", ctypes.c_int, [w.HWND, w.LPWSTR, ctypes.c_int]),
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
            self.prox_medidor = agora + 10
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


class Janela:
    BOTOES = [(2.5, "[alimentar]"), (14.5, "[carinho]"), (24.5, "[-]"), (28.5, "[+]"), (32.5, "[menu]")]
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
        self.aq = Aquario()
        self.raiz = raiz = tk.Tk()
        raiz.withdraw()
        raiz.title("Aquário ASCII")
        raiz.overrideredirect(True)
        familias = set(tkfont.families(raiz))
        self.familia = next((f for f in ("Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono")
                             if f in familias), "Courier")
        self.dpi = limitar(raiz.winfo_fpixels("1i") / 96, 1, 3)
        self.cv = tk.Canvas(raiz, highlightthickness=0, bd=0, bg=CHAVE)
        self.cv.pack(fill="both", expand=True)
        self.cv.bind("<ButtonPress-1>", self.apertou)
        self.cv.bind("<B1-Motion>", self.arrastou)
        self.cv.bind("<ButtonRelease-1>", self.soltou)
        self.cv.bind("<Button-3>", self.menu)
        self.cv.bind("<Motion>", self.seta)
        raiz.report_callback_exception = lambda *e: anotar_erro()
        raiz.protocol("WM_DELETE_WINDOW", self.sair)
        self.arrasto, self.foco, self.oculto = None, self.aq.peixes[0], False
        self.mouse_dentro, self.novo_ret, self.seta_atual = False, None, ""
        self.movendo = None                   # "relogio" ou o enfeite que segue o mouse
        self.maquina, self.prox_leitura = None, 0.0
        self.atualizador = Atualizador()
        self.fps, self.custo = self.aq.config["fps"], 0.0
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
        self.ui = Tela(self.cv, self.familia, 13 * self.dpi, "ui")
        self.barra, self.ordem = round(24 * self.dpi), None
        transparente = cfg["fundo"] == "transparente"
        if transparente:
            try:
                self.raiz.attributes("-transparentcolor", CHAVE)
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
        self.painel = ret(0, 0, 1, 1, width=0, fill=PAINEL, state="hidden", tags="ui")
        # moldura: 4 lados e 4 cantos, so aparece com o mouse em cima
        self.moldura = [ret(0, 0, 1, 1, width=0, fill="#2c5f86" if i < 4 else "#6fc3ef",
                            state="hidden", tags="ui") for i in range(8)]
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
        self.pcol = min(w / self.ui.cw, 54)
        self.ajustar_painel()
        g, k = round(4 * self.dpi), round(12 * self.dpi)
        for item, r in zip(self.moldura, (
                (0, 0, w, g), (0, h - g, w, h), (0, 0, g, h), (w - g, 0, w, h),
                (0, 0, k, k), (w - k, 0, w, k), (0, h - k, k, h), (w - k, h - k, w, h))):
            cv.coords(item, *r)
        self.raiz.geometry("%dx%d+%d+%d" % (w, h, x, y))

    def contar_linhas(self):
        return 4 + bool(self.aq.config["cidade"]) + (self.aq.cpu is not None)

    def ajustar_painel(self):
        self.plinhas = self.contar_linhas()
        self.pfim = self.py + (.3 + 1.2 * self.plinhas) * self.ui.ch
        self.cv.coords(self.painel, 0, self.py, self.pcol * self.ui.cw, self.pfim)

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
        classe = self.win.classe_ativa()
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
                and (x - .5) * self.tela.cw < self.pcol * self.ui.cw)

    def apertou(self, e):
        if self.movendo:                      # este clique larga o que estava no mouse
            self.movendo = None
            self.aq.salvar()
            return
        x, y = self.celula(e)
        borda = self.borda(e)
        peixe = None if borda or y >= CHAO else self.aq.perto(x, y)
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
            self.aq.efeito(p.x, p.y - p.alto() - .8, "uhul!", .55, 0, -.9, 1.2)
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
        x, y = self.celula(e)
        if y >= CHAO:
            ux = e.x / self.ui.cw
            for bx, nome in self.BOTOES:
                if e.y >= self.h - self.barra and bx - .4 <= ux <= bx + len(nome) + .4:
                    return self.botao(nome, e)
            return
        v, p = self.aq.garrafa(), self.aq.perto(x, y)
        if v and abs(x - v["x"]) < 8 and abs(y - v["y"] - 1.5) < 2.5:
            self.aq.abrir_garrafa()
        elif p:
            self.foco = p
            self.aq.carinho(p)
        else:
            self.aq.alimentar(x)

    def botao(self, nome, e):
        if nome == "[alimentar]":
            self.aq.alimentar()
        elif nome == "[carinho]":
            self.aq.carinho(self.foco)
        elif nome == "[menu]":
            self.menu(e)
        else:
            self.aq.redimensionar(self.foco, .1 if nome == "[+]" else -.1)

    # -- menu
    def tema(self):
        return dict(tearoff=0, bd=0, relief="flat", font=(self.familia, 10), bg=PAINEL, fg="#cfe6f7",
                    activebackground="#1f5a82", activeforeground="#ffffff",
                    disabledforeground="#6f93b0")

    def menu(self, e):
        tk, aq, cfg = self.tk, self.aq, self.aq.config
        p = self.foco

        def liga(chave, a=True, b=False):
            return lambda: self.mudar(chave, b if cfg[chave] == a else a)

        def grupo(pai, titulo=None, estado="normal"):
            g = tk.Menu(pai, **self.tema())
            if titulo:
                pai.add_cascade(label="    " + titulo, menu=g, state=estado)
            return g

        # letra de largura fixa: as marcas ficam alinhadas em coluna
        def item(menu, texto, acao, estado="normal"):
            menu.add_command(label="    " + texto, command=acao or (lambda: None), state=estado)

        def caixa(menu, texto, ligado, acao):
            menu.add_command(label=("[x] " if ligado else "[ ] ") + texto, command=acao or (lambda: None))

        def escolha(menu, texto, atual, acao):
            menu.add_command(label=("(o) " if atual else "( ) ") + texto, command=acao)

        def preco(menu, texto, valor, acao, pode=True):
            menu.add_command(label="    %s ($%d)" % (texto, valor), command=acao,
                             state="normal" if pode and aq.moedas >= valor else "disabled")

        solto = "disabled" if cfg["travado"] else "normal"
        m = grupo(self.raiz)
        m.add_command(label="><> %s, %s" % (p.nome, FASES[p.fase][1]), state="disabled")
        m.add_separator()

        # -- o dia a dia: so aparece o que da para fazer agora
        item(m, "Alimentar", aq.alimentar)
        item(m, "Fazer carinho", lambda: aq.carinho(p))
        preco(m, "Dar um camarão", PRECO_CAMARAO, aq.dar_camarao)
        if aq.garrafa():
            item(m, "Abrir a garrafa!", aq.abrir_garrafa)
        if aq.sujeira >= 5:
            item(m, "Limpar a água (%d%% suja)" % aq.sujeira, aq.limpar)
        if aq.mato >= 5:
            item(m, "Podar as algas (%d%% altas)" % aq.mato, aq.podar)
        nova = self.atualizador.disponivel
        if nova:
            item(m, "Instalar a versão %s" % nome_versao(nova[1]), self.instalar)
        m.add_separator()

        # -- peixes: cuidar dos que voce ja tem
        g = grupo(m, "Peixes")
        for q in aq.peixes:
            escolha(g, "%s, %s %s, %s%s" % (q.nome, ESPECIES[q.especie][0].lower(), FASES[q.fase][1],
                                            JEITOS[q.jeito], " *" if q.lendario else ""), q is p,
                    lambda q=q: setattr(self, "foco", q))
        if aq.ovo:
            falta = max(1, math.ceil((aq.ovo["nasce"] - time.time()) / 60))
            item(g, "Ovo: nasce em %d min" % falta, None, "disabled")
        g.add_separator()
        item(g, "Renomear " + p.nome + "...", lambda: self.renomear(p))
        item(g, "Aumentar " + p.nome, lambda: aq.redimensionar(p, .1))
        item(g, "Diminuir " + p.nome, lambda: aq.redimensionar(p, -.1))
        item(g, "Soltar " + p.nome + " no mar...", lambda: self.soltar_no_mar(p),
             "normal" if len(aq.peixes) > 1 else "disabled")
        g.add_separator()
        caixa(g, "Nadar em cardume", cfg["cardume"], liga("cardume"))

        # -- loja: tudo o que custa moedas
        g = grupo(m, "Loja   $%d" % aq.moedas)
        c = grupo(g, "Peixe novo (%d de %d)" % (len(aq.peixes), MAX_PEIXES), "normal" if aq.vagas() > 0 else "disabled")
        for k, (nome, valor, _, _, _, faz) in ESPECIES.items():
            preco(c, nome + ", " + faz, valor, lambda k=k: self.novo(k))
        preco(g, "Formar casal", PRECO_CASAL, aq.formar_casal, bool(aq.casal()))
        preco(g, "Isca para visitantes", PRECO_ISCA, aq.jogar_isca, not aq.visita and aq.prox_visita > 6)
        g.add_separator()
        for titulo, catalogo, tem, comprar in (
                ("Brinquedos", {k: v[:2] for k, v in BRINQUEDOS.items()}, aq.brinquedos, aq.comprar_brinquedo),
                ("Enfeites", {k: v[:2] for k, v in ENFEITES.items()}, aq.enfeites, self.por_enfeite),
                ("Temas", {k: v[:2] for k, v in TEMAS.items() if v[1]}, aq.temas, self.por_tema)):
            c = grupo(g, titulo)
            for k, (nome, valor) in catalogo.items():
                if k in tem:
                    item(c, nome + ", já é seu", None, "disabled")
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
                item(c, "Mover " + ENFEITES[k][0].lower() + " com o mouse", lambda k=k: setattr(self, "movendo", k))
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
                escolha(d, ny + ", " + nx, cfg["pos_relogio"] == [fx, fy],
                        lambda v=(fx, fy): self.mudar("pos_relogio", list(v)))
        c.add_separator()
        cidade = cfg["cidade"]
        item(c, "Cidade do clima: %s..." % (cidade["nome"] if cidade else "escolher"), self.escolher_cidade)
        if cidade:
            item(c, "Desligar o clima", lambda: self.mudar("cidade", None))

        # -- foco e conquistas
        g = grupo(m, "Foco" + ("   " + aq.linhas_relogio()[0] if aq.sessao else ""))
        if aq.sessao:
            item(g, "Cancelar " + aq.sessao["tipo"], lambda: setattr(aq, "sessao", None))
            g.add_separator()
        for minutos in (15, 25, 50):
            item(g, "Focar %d min (ganha $%d)" % (minutos, minutos), lambda n=minutos: aq.iniciar_foco(n))
        g = grupo(m, "Conquistas   %d de %d" % (len(aq.conquistas), len(CONQUISTAS)))
        for k, (nome, desc, secreta, _) in CONQUISTAS.items():
            tem = k in aq.conquistas
            caixa(g, "???: conquista secreta" if secreta and not tem else nome + ": " + desc, tem, None)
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
        c = grupo(g, "Zoom do desenho")
        for nome, v in (("Pequeno", .8), ("Médio", 1.0), ("Grande", 1.4), ("Enorme", 1.9)):
            escolha(c, nome, cfg["escala"] == v, lambda v=v: self.mudar("escala", v))
        c = grupo(g, "Fluidez")
        for v, nome in ((60, "Suave, 60 fps"), (30, "Econômica, 30 fps")):
            reduzido = " (PC ocupado, usando 30)" if v == 60 and cfg["fps"] == 60 and self.fps == 30 else ""
            escolha(c, nome + reduzido, cfg["fps"] == v, lambda v=v: self.mudar("fps", v))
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
        g.add_separator()
        c = grupo(g, "Atualização")
        c.add_command(label="    Aquário ASCII %s" % VERSAO, state="disabled")
        if nova:
            item(c, "Instalar a versão %s" % nome_versao(nova[1]), self.instalar)
        item(c, "Procurando..." if self.atualizador.ocupado else "Procurar agora",
             lambda: self.atualizador.procurar(True), "disabled" if self.atualizador.ocupado else "normal")
        caixa(c, "Procurar sozinho uma vez por dia", cfg["atualizar_auto"], liga("atualizar_auto"))
        anterior = Path(__file__).resolve().with_name(Path(__file__).name + ".anterior")
        if anterior.exists() and not getattr(sys, "frozen", False):
            c.add_separator()
            item(c, "Voltar para a versão anterior...", lambda: self.voltar_versao(anterior))

        m.add_separator()
        item(m, "Salvar e sair", self.sair)
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def tamanho_padrao(self):
        self.aq.config.update(tam=None, escala=1.0)
        self.montar()
        self.camada()
        self.aq.salvar()

    def mostrar_brinquedo(self, k):
        b = self.aq.brinquedos[k]
        b["visivel"] = not b["visivel"]
        self.aq.salvar()

    def alternar_tipo_alga(self, k):
        tipos = set(self.aq.config["tipos_alga"]) ^ {k}
        if tipos:                             # pelo menos um tipo fica
            self.mudar("tipos_alga", [t for t in TIPOS_ALGA if t in tipos])

    def mudar(self, chave, valor):
        if chave == "escala":                 # o zoom muda o desenho, nao a janela
            self.guardar_tamanho()
        self.aq.config[chave] = valor
        if chave == "pos_relogio":            # escolher uma posicao implica querer ve-lo
            self.aq.config["relogio"] = True
        if chave == "fps":
            self.fps, self.custo = valor, 0.0
        if chave in ("escala", "fundo", "agua"):
            self.montar()
        self.camada()
        self.aq.salvar()

    def novo(self, especie):
        self.foco = self.aq.comprar_peixe(especie) or self.foco

    def soltar_no_mar(self, p):
        from tkinter import messagebox
        if messagebox.askyesno("Soltar no mar", "Soltar %s no mar? Não dá para desfazer." % p.nome,
                               parent=self.raiz):
            self.aq.soltar(p)
            self.foco = self.aq.peixes[0]

    def por_tema(self, k):
        if self.aq.comprar_tema(k):
            self.montar()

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
        n = self.perguntar("Clima", "Cidade (ex.: Curitiba, PR).\nO nome é enviado ao Open-Meteo para buscar o clima.",
                           atual["nome"] if atual else "")
        if n:
            self.aq.avisar("Procurando..." if self.aq.clima.procurar(n[:60]) else "Ocupado, tente de novo")

    def alternar_refeicao(self, h):
        self.mudar("comida_auto", sorted(set(self.aq.config["comida_auto"]) ^ {h})[:12])

    def outro_horario(self):
        n = self.perguntar("Comida automática", "Horário (ex.: 15:30):")
        if n:
            h = ler_horario(n)
            if h:
                self.mudar("comida_auto", sorted(set(self.aq.config["comida_auto"]) | {h})[:12])
            else:
                self.aq.avisar("Horário inválido")

    def renomear(self, p):
        n = self.perguntar("Renomear", "Novo nome:", p.nome)
        if n:
            p.nome = n[:14]
            self.aq.salvar()

    # -- iniciar com o Windows (chave Run do usuario, nao precisa de admin)
    RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"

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
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN, 0, winreg.KEY_SET_VALUE) as k:
                if self.autostart():
                    winreg.DeleteValue(k, "AquarioASCII")
                    return
                if getattr(sys, "frozen", False):
                    cmd = '"%s"' % sys.executable
                else:
                    exe = Path(sys.executable).with_name("pythonw.exe")
                    cmd = '"%s" "%s"' % (exe if exe.exists() else sys.executable,
                                         Path(__file__).resolve())
                winreg.SetValueEx(k, "AquarioASCII", 0, winreg.REG_SZ, cmd)
        except OSError as erro:
            messagebox.showerror("Aquário ASCII", "Não consegui alterar: %s" % erro)

    def tela_cheia(self):
        """Verdadeiro quando ha jogo, video ou apresentacao em tela cheia."""
        if not WINDOWS:
            return False
        import ctypes
        e = ctypes.c_int(0)
        ok = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(e)) == 0
        return ok and e.value in (2, 3, 4)

    # -- laco principal
    def quadro(self):
        ini = time.perf_counter()
        dt, self.ultimo = ini - self.ultimo, ini
        self.lento += dt
        if self.lento > 2:
            self.lento = 0
            if ler_pedido():
                self.aq.alimentar()
            self.cuidar_atualizacao()
            cheia = bool(self.aq.config["topo"]) and self.tela_cheia()
            if cheia != self.oculto:
                self.oculto = cheia
                self.raiz.withdraw() if cheia else self.raiz.deiconify()
                if not cheia:
                    self.camada()
        self.rapido += dt
        if self.rapido > .25 and not self.aq.config["topo"] and not self.oculto:
            self.rapido = 0.0
            self.so_area_de_trabalho()
        if self.oculto:                       # escondido: quase nao gasta CPU
            self.aq.passo(.1)
            self.tocar_sino()
            self.prox_quadro = time.perf_counter() + 1
            self.raiz.after(1000, self.quadro)
            return
        self.aplicar_ret()
        mx = self.raiz.winfo_pointerx() - self.raiz.winfo_rootx()
        my = self.raiz.winfo_pointery() - self.raiz.winfo_rooty()
        dentro = bool(self.arrasto) or (0 <= mx < self.w and 0 <= my < self.h)
        x, y = mx / self.tela.cw, my / self.tela.ch
        self.observar(mx, my)
        g = self.aq.garrafa()
        if self.movendo:
            self.seguir_mouse(x, y)
        elif g:                               # fundo para a garrafa poder ser clicada
            self.cv.coords(self.placa, (g["x"] - 6.5) * self.tela.cw, (g["y"] - .1) * self.tela.ch,
                           (g["x"] + 6.5) * self.tela.cw, (g["y"] + 3.2) * self.tela.ch)
        livre = dentro and not self.arrasto and my > self.pfim and y < CHAO
        self.aq.cursor = (x, y) if livre else None
        painel = dentro and not self.movendo
        visivel = painel, painel and not self.aq.config["travado"], bool(self.movendo or self.aq.garrafa())
        if visivel != self.mouse_dentro:
            self.mouse_dentro = visivel
            for itens, v in zip(([self.painel], self.moldura, [self.placa]), visivel):
                for item in itens:
                    self.cv.itemconfigure(item, state="normal" if v else "hidden")
        if dentro:
            self.foco = self.aq.perto(x, y, 0) or self.foco
        self.aq.passo(dt)
        self.tocar_sino()
        if self.plinhas != self.contar_linhas():
            self.ajustar_painel()
        self.aq.desenhar(self.tela, relogio=not (painel and self.relogio_coberto()))
        if painel:
            self.info()
        self.tela.fim()
        self.ui.fim()
        itens = len(self.tela.itens), len(self.ui.itens)
        if painel and itens != self.ordem:    # painel e botoes na frente dos peixes
            self.ordem = itens
            self.cv.tag_raise("ui")
        self.agendar(ini)

    def agendar(self, ini):
        """Marca o proximo quadro num horario fixo, para o ritmo nao oscilar."""
        agora = time.perf_counter()
        self.custo += ((agora - ini) - self.custo) * .05
        if self.fps == 60 and self.custo > .013:      # PC ocupado: cai para 30 sozinho
            self.fps = 30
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
            if time.time() >= self.prox_leitura:
                self.prox_leitura = time.time() + 2
                d = liga["desempenho"]
                self.aq.sentir(m.cpu() if d else None, m.mem() if d else None,
                               m.ocioso() if liga["atividade"] else 0.0,
                               m.online() if liga["internet"] else True)
        except (OSError, ValueError, TypeError, AttributeError):
            anotar_erro()                     # desiste das reacoes, nao do aquario
            self.maquina = None
            self.aq.sentir()
            self.aq.som = 0.0

    def cuidar_atualizacao(self):
        """Chamado a cada 2 s: dispara a busca diaria e trata a resposta."""
        at, cfg = self.atualizador, self.aq.config
        dia = time.time() - cfg["ult_verificacao"] > 86400
        if cfg["atualizar_auto"] and dia and self.aq.t > 30 and not at.ocupado and not at.resposta:
            cfg["ult_verificacao"] = int(time.time())
            at.procurar(False)
        resposta, at.resposta = at.resposta, None
        if not resposta:
            return
        if resposta[0] == "nova":
            texto = "Versão %s disponível" % nome_versao(resposta[1])
            if at.manual:
                self.perguntar_instalar(resposta)
            else:
                self.aq.avisar(texto + ", veja no menu")
        elif at.manual:
            from tkinter import messagebox
            if resposta[0] == "em_dia":
                messagebox.showinfo("Atualização", "Você já está na versão mais nova (%s)." % VERSAO,
                                    parent=self.raiz)
            else:
                messagebox.showwarning("Atualização", "Não consegui procurar: %s." % resposta[1],
                                       parent=self.raiz)

    def perguntar_instalar(self, nova):
        from tkinter import messagebox
        texto = "Versão %s disponível (você tem a %s)." % (nome_versao(nova[1]), VERSAO)
        if nova[3]:
            texto += "\n\nNovidade: " + nova[3]
        texto += "\n\nInstalar agora? O aquário fecha e abre de novo, e seus peixes continuam."
        if messagebox.askyesno("Atualização", texto, parent=self.raiz):
            self.instalar()

    def instalar(self):
        from tkinter import messagebox
        nova = self.atualizador.disponivel
        if getattr(sys, "frozen", False):
            messagebox.showinfo("Atualização", "Esta é a versão .exe: baixe a nova no GitHub.\n"
                                "https://github.com/%s/releases" % REPOSITORIO, parent=self.raiz)
            return
        try:
            instalar_codigo(nova[2], Path(__file__).resolve())
        except (OSError, ValueError, SyntaxError) as e:
            anotar_erro()
            messagebox.showerror("Atualização", "Não consegui instalar: %s" % e, parent=self.raiz)
            return
        self.reiniciar()

    def voltar_versao(self, anterior):
        from tkinter import messagebox
        if not messagebox.askyesno("Versão anterior", "Voltar para a versão que estava antes da última "
                                   "atualização? O aquário fecha e abre de novo.", parent=self.raiz):
            return
        try:
            instalar_codigo(anterior.read_text(encoding="utf-8"), Path(__file__).resolve())
        except (OSError, ValueError, SyntaxError) as e:
            messagebox.showerror("Versão anterior", "Não consegui voltar: %s" % e, parent=self.raiz)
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

    def info(self):
        p, t = self.foco, self.ui
        y0, col = self.py / t.ch, self.pcol
        dias = int((time.time() - p.nasceu) // 86400)
        idade = "%d dia%s" % (dias, "" if dias == 1 else "s")
        nome = "" if p.especie == "comum" else ESPECIES[p.especie][0].lower() + " "
        titulo = "%s, %s%s%s, %s" % (p.nome, nome, FASES[p.fase][1], " lendário" if p.lendario else "",
                                      JEITOS[p.jeito])
        if p.pais and len(titulo + p.pais + idade) + 11 < col:
            titulo += ", de " + p.pais
        t.txt(1.5, y0 + .75, titulo, cor(p.matiz, .9, .7))
        t.txt(col - 2 - len(idade), y0 + .75, idade, "#7f9bb8")
        t.txt(1.5, y0 + 1.95, "comida " + barra(p.saciedade), cor(.1, .85, .68))
        t.txt(20.5, y0 + 1.95, "humor " + barra(p.humor), cor(.9, .85, .68))
        t.txt(1.5, y0 + 3.15, "cresce " + barra(p.progresso(), int(col) - 11), cor(.35, .7, .62))
        t.txt(1.5, y0 + 4.35, "água   " + barra(100 - self.aq.sujeira), cor(.53, .8, .66))
        t.txt(20.5, y0 + 4.35, "moedas %d" % self.aq.moedas, cor(.13, .9, .65))
        if self.aq.config["cidade"]:
            c, nome = self.aq.clima.atual(), self.aq.config["cidade"]["nome"]
            linha = "%s %d°C, umidade %d%%, vento %d km/h" % ((nome,) + c) if c else nome + ": buscando o clima..."
            if len(linha) > col - 3:
                linha = linha.replace("umidade", "um.").replace(" km/h", "")[:int(col) - 3]
            t.txt(1.5, y0 + 5.55, linha, "#a9c8e2")
        if self.aq.cpu is not None:
            t.txt(1.5, y0 + 1.2 * self.plinhas - .45, "cpu %d%%   memória %d%%"
                  % (self.aq.cpu * 100, (self.aq.mem or 0) * 100), cor(.45 - .42 * self.aq.calor, .7, .66))
        if not self.aq.salvou:
            t.txt(1.5, y0 + 1.2 * self.plinhas + 1.1, "! nao consegui gravar o save", "#ff6b6b")
        for x, nome in self.BOTOES:
            t.txt(x, (self.h - self.barra * .55) / t.ch, nome, "#ffe2a8")

    def sair(self):
        self.aq.salvar()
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
        sys.exit("Abra pelo terminal: python aquario.pyw --terminal")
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
                g.ansi() + "\x1b[0m %s, %s  comida %s  humor %s  $%d\x1b[K\r\n"
                % (p.nome, FASES[p.fase][1], barra(p.saciedade, 6), barra(p.humor, 6), aq.moedas)
                + " a alimentar  c carinho  l limpar  p podar\x1b[K\r\n"
                  " f foco 25 min  n novo peixe ($30)  i isca ($10)  g garrafa  k camarão ($5)\x1b[K\r\n"
                  " +/- tamanho  tab troca peixe  r relógio  q sair\x1b[K")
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
        return print("Nenhum aquário salvo ainda.")
    for p in map(Peixe, d["peixes"]):
        print("%-14s %-8s comida %s  humor %s" % (p.nome, FASES[p.fase][1],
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
        return print("Feche o aquário antes de atualizar pelo terminal.")
    at = Atualizador()
    print("Procurando no GitHub...")
    at._procurar()
    r = at.resposta
    if r[0] == "em_dia":
        return print("Você já está na versão mais nova (%s)." % VERSAO)
    if r[0] == "erro":
        return print("Não consegui procurar: %s." % r[1])
    print("Versão %s disponível (você tem a %s). %s" % (nome_versao(r[1]), VERSAO, r[3]))
    if input("Instalar? [s/N] ").strip().lower().startswith("s"):
        instalar_codigo(r[2], Path(__file__).resolve())
        print("Pronto! Abra o aquário de novo.")


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "status":
        return status()
    reaberto = "--reabrir" in sys.argv
    if reaberto:
        sys.argv.remove("--reabrir")
        arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "atualizar":
        return atualizar_pelo_terminal()
    if arg not in ("", "--terminal", "alimentar"):
        return print(__doc__)
    trava = travar()
    for _ in range(40 if reaberto else 0):    # espera a versao antiga terminar de fechar
        if trava:
            break
        time.sleep(.25)
        trava = travar()
    if arg == "alimentar":
        if trava:
            return print("O aquário não está aberto.")
        (PASTA / "alimentar").touch()
        return print("Comida a caminho!")
    if not trava:
        if sys.stdout:
            print("O aquário já está aberto.")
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
