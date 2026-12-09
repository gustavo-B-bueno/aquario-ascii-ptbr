#!/usr/bin/env python3
"""
Aquario ASCII - um bichinho de area de trabalho feito de caracteres.
So usa a biblioteca padrao do Python (3.8 ou mais novo).

  Duplo clique em aquario.pyw          fica no canto da tela, sem janela
  python aquario.pyw --terminal        roda dentro do terminal
  python aquario.pyw alimentar         joga comida no aquario que ja esta aberto
  python aquario.pyw status            mostra como os peixes estao

O save fica em  <sua pasta de usuario>/.aquario-ascii/save.json
"""
import colorsys
import json
import math
import os
import random
import sys
import time
from functools import lru_cache
from pathlib import Path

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
                 "tema": "recife", "cardume": True, "comida_auto": [], "cidade": None}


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
        r" \__o__o__o_/ "]])}

CONTAS = ("flocos", "carinhos", "focos", "limpezas", "podas", "filhotes", "lendarios")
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
    "vigia": ("Vigia do mar", "viu os 6 visitantes", False, lambda a: len(a.vistos) == len(VISITANTES)),
    "lendario": ("Lenda viva", "nasceu um peixe lendário", True, lambda a: a.contas["lendarios"] >= 1),
    "coruja": ("Lanche da madrugada", "alimentou entre 0h e 4h", True, lambda a: a.coruja),
    "susto": ("Que susto!", "sobreviveu ao tubarão", True, lambda a: "tubarao" in a.vistos)}

PRECO_PEIXE, PRECO_CASAL, PRECO_ISCA = 30, 20, 10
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
                ("nome", "matiz", "corpo", "xp", "saciedade", "humor", "ajuste", "nasceu",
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
        return self.ajuste * (0.9 + 0.22 * (self.fase + self.progresso() / 100))

    def desenho(self, terminal=False):
        n = self.fase
        if terminal:                  # no terminal a letra nao cresce, o corpo sim
            n = max(0, n + round((self.ajuste - 1) * 5))
        return "><" + self.corpo * n + "°>"

    def meio(self, terminal=False):
        passo = 1.0 if terminal else self.tam
        return len(self.desenho(terminal)) * passo / 2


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
        self.ult_save, self.salvou, self.segundo = 0.0, True, 0.0
        self.ult_refeicao = self.relogio_real
        rnd = random.Random(7)        # cenario sempre igual entre execucoes
        self.algas = [(x + rnd.uniform(-.4, .4), rnd.randint(3, 7), rnd.random() * 6,
                       rnd.uniform(.28, .42))
                      for base in range(0, MAX_COLUNAS, 46)
                      for x in (base + d for d in (3, 5.5, 8, 17, 19.5, 30, 37, 39.5, 42.5))]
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
        self.sujeira = _numero(e.get("sujeira"), 0, 0, 100)
        self.mato = _numero(e.get("mato"), 0, 0, 100)
        self.coruja = e.get("coruja") is True
        self.ultimo_ovo = _numero(e.get("ultimo_ovo"), 0, 0, 1e11)
        o = e.get("ovo")
        self.ovo = None
        if isinstance(o, dict):
            self.ovo = {"x": _numero(o.get("x"), .5, 0, 1), "nasce": _numero(o.get("nasce"), 0, 0, 1e11),
                        "matiz": _numero(o.get("matiz"), .5, 0, 1), "corpo": o.get("corpo"),
                        "lendario": o.get("lendario") is True, "pais": str(o.get("pais") or "")}

    def salvar(self):
        self.ult_save = self.t
        self.salvou = gravar({
            "versao": 2, "visto": time.time(), "config": self.config,
            "peixes": [p.dados() for p in self.peixes],
            "estado": {"moedas": self.moedas, "contas": self.contas, "conquistas": self.conquistas,
                       "vistos": sorted(self.vistos), "temas": sorted(self.temas),
                       "enfeites": self.enfeites, "sujeira": self.sujeira, "mato": self.mato,
                       "coruja": self.coruja, "ultimo_ovo": self.ultimo_ovo, "ovo": self.ovo}})

    def passar_tempo(self):
        agora = time.time()
        horas = max(0.0, agora - self.relogio_real) / 3600
        self.relogio_real = agora
        self.sujeira = min(100, self.sujeira + horas / 24 / DIAS_ATE_SUJAR * 100)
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
                                "vida": 40.0, "c": random.choice("*+.%"),
                                "h": random.uniform(.04, .14)})

    def carinho(self, p=None):
        p = p or min(self.peixes, key=lambda q: q.humor)
        p.humor = min(100, p.humor + 6)
        p.vy -= 1.2
        self.contas["carinhos"] += 1
        self.efeito(p.x, p.y - 1.2 * p.tam, "<3", .95)

    def limpar(self):
        if self.esponja is None and self.sujeira >= 5:
            self.esponja = 0.0

    def podar(self):
        if self.mato < 5:
            return
        for x, alt, _, h in self.algas:
            if x < LARGURA - 1:
                topo = CHAO - self.altura_alga(alt)
                for _ in range(2):
                    self.efeito(x, topo + random.random(), random.choice("(){}"), h,
                                random.uniform(-1.5, 1.5), random.uniform(.6, 1.6), 2.2)
        self.contas["podas"] += 1
        self.ganhar(3 if self.mato >= 40 else 0)
        self.mato = 0.0
        self.salvar()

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

    def comprar_peixe(self):
        if self.vagas() <= 0 or not self.gastar(PRECO_PEIXE):
            return None
        # escolhe a cor mais distante das que ja existem
        matiz = max((random.random() for _ in range(30)), key=lambda h: min(
            min(abs(h - p.matiz), 1 - abs(h - p.matiz)) for p in self.peixes))
        return self._chegar(Peixe({"nome": self._nome_livre(), "matiz": matiz}))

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
        chance = .25 if a.lendario or b.lendario else .05
        self.ovo = {"x": random.uniform(.15, .85), "nasce": time.time() + HORAS_CHOCAR * 3600,
                    "matiz": (a.matiz + dif * random.uniform(.2, .8) + random.gauss(0, .03)) % 1,
                    "corpo": random.choice((a.corpo, b.corpo)), "lendario": random.random() < chance,
                    "pais": "%s e %s" % (a.nome, b.nome)}
        self.ultimo_ovo = time.time()
        for p in (a, b):
            self.efeito(p.x, p.y - 1.2 * p.tam, "<3", .95)
        self.avisar("%s botaram um ovo!" % self.ovo["pais"])
        self.salvar()

    def chocar(self):
        o, self.ovo = self.ovo, None
        p = Peixe({"nome": self._nome_livre(), "matiz": o["matiz"], "corpo": o["corpo"],
                   "lendario": o["lendario"], "pais": o["pais"]})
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
                    and abs(y - p.y) < .6 * p.tam + folga * .5):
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
        self._visitar(dt)
        self._cardume(dt)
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
            self.prox_bolha = random.uniform(.5, 2.2)
            if random.random() < .5:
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
            self.prox_visita -= dt
            if self.prox_visita <= 0:
                novos = [k for k in VISITANTES if k not in self.vistos]
                self.chamar(random.choice(novos if novos and random.random() < .5 else list(VISITANTES)))
        self.nivel += (fora - self.nivel) * min(1, dt * 1.2)

    def chamar(self, tipo):
        s = random.choice((-1, 1))
        meia = len(VISITANTES[tipo][5][0][0]) / 2
        self.visita = {"tipo": tipo, "x": -meia if s > 0 else LARGURA + meia, "y": 3.0,
                       "v": VISITANTES[tipo][2] * s, "alt": random.uniform(.25, .6)}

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
        meio = p.meio(self.terminal)
        com_fome = p.saciedade < 96
        presa = min(self.comida, key=lambda c: (c["x"] - p.x) ** 2 + 4 * (c["y"] - p.y) ** 2,
                    default=None) if com_fome else None
        v, perigo = self.visita, False
        if v and v["tipo"] == "tubarao":
            perigo = abs(p.x - v["x"]) < 18 + meio
        dormindo = self.noite and not presa and not self.cursor and not perigo
        p.dormindo = dormindo
        if perigo:                            # foge para cima ou para baixo do tubarao
            presa = None
            meio_tub = v["y"] + 3
            espaco_baixo = CHAO - meio_tub > meio_tub - self.nivel
            alvo = (p.x + math.copysign(10, p.x - v["x"]), CHAO - 1 if espaco_baixo else 2 + self.nivel)
            vel = 13.0
        elif presa:
            dx = presa["x"] - p.x
            ax = presa["x"] - math.copysign(meio * .8, dx) if abs(dx) > meio else presa["x"]
            alvo, vel = (ax, presa["y"]), 12.0
        elif self.cursor and p.humor > 40 and not self.noite:
            i = self.peixes.index(p)          # cada um para num lugar em volta do mouse
            alvo = (self.cursor[0] + math.cos(i * 2.4 + self.t * .5) * (meio + 3),
                    self.cursor[1] + math.sin(i * 2.4 + self.t * .7) * 2.2)
            vel = 6.0
        elif self.juntos and not dormindo:
            i = self.peixes.index(p)          # formacao em fileiras atras do alvo comum
            k = min(1.0, LARGURA / 60)
            alvo = (self.alvo_cardume[0] + (i % 3 - 1) * 11 * k,
                    self.alvo_cardume[1] + (i // 3 - .5 * ((len(self.peixes) - 1) // 3)) * 2.6 + i % 3 % 2)
            vel = 5.5
        else:
            p.troca_alvo -= dt
            if p.troca_alvo <= 0 or abs(p.alvo[0] - p.x) + abs(p.alvo[1] - p.y) < 1.5:
                p.alvo = (random.uniform(meio, max(meio + 1, LARGURA - meio)),
                          CHAO - 1.5 if dormindo else random.uniform(3, CHAO - 1.5))
                p.troca_alvo = random.uniform(4, 10)
            alvo, vel = p.alvo, (.9 if dormindo else 2.4 + p.humor * .03)
        dx, dy = alvo[0] - p.x, (alvo[1] - p.y) * 2
        dist = math.hypot(dx, dy) or 1
        vel *= min(1, dist / 3)
        k = min(1, dt * (4 if presa or perigo else 1.6))
        if not presa:                         # peixes nao ficam um em cima do outro
            for q in self.peixes:
                if q is not p:
                    self._afastar(p, p.x - q.x, p.y - q.y, meio + q.meio(self.terminal),
                                  .8 * (p.tam + q.tam), 6, dt, 1 if id(p) > id(q) else -1)
            if v and not perigo:              # e desviam de quem esta de passagem
                quadro = VISITANTES[v["tipo"]][5][0]
                self._afastar(p, p.x - v["x"], p.y - v["y"] - len(quadro) / 2,
                              meio + len(quadro[0]) / 2 + 2, p.tam + len(quadro) / 2 + 1, 14, dt, 1)
        p.vx += (dx / dist * vel - p.vx) * k
        p.vy += (dy / dist * vel * .5 - p.vy) * k
        p.x = limitar(p.x + p.vx * dt, min(meio + .4, LARGURA / 2), max(LARGURA - meio - .4, LARGURA / 2))
        fundo = CHAO - .2 - .5 * p.tam
        p.y = limitar(p.y + p.vy * dt, min(1.6 + self.nivel + .4 * p.tam, fundo), fundo)
        if abs(p.vx) > .5:                    # vira aos poucos, como uma folha girando
            p.virando = math.copysign(1, p.vx)
        p.lado += limitar(p.virando - p.lado, -4.5 * dt, 4.5 * dt)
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

    @staticmethod
    def _afastar(p, ox, oy, lx, ly, forca, dt, empate):
        if abs(ox) < lx and abs(oy) < ly:
            p.vy += math.copysign(forca * (1 - abs(oy) / ly), oy or empate) * dt
            p.vx += math.copysign(forca * .8 * (1 - abs(ox) / lx), ox) * dt

    def _comer(self, p, meio):
        for c in self.comida:
            if abs(c["x"] - p.x) < meio + .5 and abs(c["y"] - p.y) < .5 * p.tam + .35:
                self.comida.remove(c)
                antes = p.fase
                p.saciedade = min(100, p.saciedade + SACIEDADE_POR_FLOCO)
                p.humor = min(100, p.humor + 3)
                p.xp += XP_POR_FLOCO
                self.contas["flocos"] += 1
                self.efeito(c["x"], c["y"] - .5, "+", .33, 0, -1.4, .9)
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
        for i in range(math.ceil(LARGURA)):
            o = math.sin(i * .45 + t * 1.6) + math.sin(i * .21 - t * 1.1)
            y = .75 + self.nivel + o * .14
            if not self.coberto(i + .5, y):
                r.car(i + .5, y, "~" if o > -.6 else "-",
                      cor(.55 + o * .02, .9, (.55 + o * .08) * luz))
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
        for x, alt, f, h in self.algas:
            if x > LARGURA - 1:
                break
            alt = self.altura_alga(alt)
            for j in range(alt):
                o = math.sin(t * 1.3 + f + j * .55)
                ax, ay = x + o * min(.13 * (j + 1), 1.1), CHAO - .4 - j * .92
                if self.coberto(ax, ay):
                    continue
                r.car(ax, ay,
                      ("}" if j % 2 else ")") if o > 0 else ("{" if j % 2 else "("),
                      cor(h, .85, (.32 + .27 * j / alt + .03 * o) * luz))
        for arte, x, y, h in self.figuras:
            self._figura(r, arte, x, y, h, .66 * luz)
        if self.ovo:
            x = 1 + self.ovo["x"] * (LARGURA - 2)
            quase = self.ovo["nasce"] - time.time() < 120
            x += math.sin(t * 12) * .15 if quase else 0
            for i, ch in enumerate("(°)"):
                r.car(x + (i - 1) * .8, CHAO - .45, ch, cor(self.ovo["matiz"], .6, .78 * luz), 1.1, True)
        for c in self.comida:
            r.car(c["x"], c["y"], c["c"], cor(c["h"], .9, .62 * min(1, c["vida"] / 4)))
        for b in self.bolhas:
            r.car(b[0], b[1], "." if b[3] < .5 else "o" if b[3] < .85 else "O",
                  cor(.53, .8, .72 * luz), .8)
        for p in self.peixes:
            self._desenhar_peixe(r, p, luz)
        self._desenhar_sujeira(r, luz)
        for x, y, txt, h, _, _, vida, total in self.efeitos:
            c = cor(h, .95, .25 + .45 * min(1, vida / total * 1.6))
            if len(txt) == 1:
                if y < CHAO:
                    r.car(x, y, txt, c)
            else:
                self._centrado(r, x, max(1.5, y), txt, c)
        for i, (ch, l) in enumerate(self.areia[:math.ceil(LARGURA)]):
            r.car(i + .5, CHAO + .35, ch,
                  cor(.56, .2, l * .6 * luz + .5) if natal else cor(.115, .55, l * luz + .08))
        if self.avisos:
            txt, vida = self.avisos[0]
            self._centrado(r, LARGURA / 2, CHAO * .55, txt, cor(.14, .95, .3 + .4 * min(1, vida * 2)))

    @staticmethod
    def _centrado(r, x, y, txt, c):
        r.txt(limitar(x - len(txt) / 2, .5, max(.5, LARGURA - len(txt) - .5)), y, txt, c)

    def x_enfeite(self, k):
        """Centro do enfeite; a posicao e uma fracao, entao acompanha a largura."""
        larg = len(ENFEITES[k][3][0])
        return larg / 2 + self.enfeites[k]["x"] * max(0, LARGURA - larg)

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

    def _desenhar_sujeira(self, r, luz):
        n = int(max(0, self.sujeira - 20) / 80 * min(len(self.manchas), LARGURA * 1.5))
        for fx, fy, ch, h in self.manchas[:n]:
            x = fx * LARGURA
            if self.esponja is None or x > self.esponja:
                r.car(x, 1.6 + self.nivel + fy * max(1, CHAO - 2.4 - self.nivel), ch, cor(h, .6, .34 * luz))
        if self.esponja is not None:
            y = CHAO / 2 + math.sin(self.t * 9) * CHAO * .3
            self._figura(r, [".---.", "|:.:|", "`---'"], self.esponja, y - 1.5, .13, .7)

    def _desenhar_peixe(self, r, p, luz):
        s = p.desenho(self.terminal)
        n = len(s)
        virado = p.lado < 0
        passo = (1.0 if self.terminal else p.tam) * max(.25, abs(p.lado))
        sat = .35 + .65 * min(1, p.saciedade / 35)      # com fome, a cor desbota
        olho = "-" if p.dormindo or p.pisca < 0 else "°" if p.saciedade > 15 else "."
        if self.terminal:
            passo, virado = 1.0, p.vx < 0 if abs(p.vx) > .5 else virado
        sentido = -1 if virado else 1
        amp = 0 if self.terminal else .2 * p.tam
        matiz, faixa = (p.matiz + self.t * .12, .6) if p.lendario else (p.matiz, .13)
        for i, ch in enumerate(s):                      # i = 0 e o rabo
            rabo = 1 - i / (n - 1)
            onda = math.sin(p.fase_nado * 1.6 + rabo * 3.2) * amp * (.15 + rabo)
            if ch == "°":
                ch = olho
                c = cor(.55, .4, .97)
            else:
                c = cor(matiz + rabo * faixa + .02 * math.sin(self.t * 2 + i),
                        sat, (.60 + .08 * math.sin(self.t * 3 - i * .8)) * luz)
            x = p.x + (i - (n - 1) / 2) * passo * sentido
            r.car(x, p.y + onda, ch.translate(ESPELHO) if virado else ch, c, p.tam, True)
            if p.fase >= 3 and not self.terminal and i == n // 2:
                c2 = cor(matiz + .12, sat, .55 * luz)
                r.car(x, p.y + onda - .55 * p.tam, "\\" if virado else "/", c2, p.tam * .6, True)
                r.car(x, p.y + onda + .6 * p.tam, "/" if virado else "\\", c2, p.tam * .5, True)
        if p.lendario and int(self.t * 2 + p.matiz * 9) % 3 == 0:
            r.car(p.x + math.sin(self.t * 3) * p.meio(self.terminal), p.y - p.tam * .9, "*", cor(.14, .9, .75))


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
        self.montar()
        raiz.deiconify()
        self.camada()
        self.ultimo = time.perf_counter()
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

    def ajustar_painel(self):
        self.plinhas = 4 + bool(self.aq.config["cidade"])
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
        self.arrasto = [e.x_root, e.y_root, self.raiz.winfo_x(), self.raiz.winfo_y(), False,
                        self.borda(e), self.w, self.h]

    def esticar(self, dx, dy):
        """Novo retangulo: o lado oposto ao que o mouse puxa fica parado."""
        _, _, x, y, _, b, w, h = self.arrasto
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
        if a and not self.aq.config["travado"] and (a[4] or abs(e.x_root - a[0]) + abs(e.y_root - a[1]) > 6):
            a[4] = True
            if a[5]:                          # aplicado uma vez por quadro
                return self.esticar(e.x_root - a[0], e.y_root - a[1])
            self.raiz.geometry("+%d+%d" % (a[2] + e.x_root - a[0], a[3] + e.y_root - a[1]))

    def soltou(self, e):
        a = self.arrasto
        if not a:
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
        p = self.aq.perto(x, y)
        if p:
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
        m.add_command(label="><> %s, %s   $%d" % (p.nome, FASES[p.fase][1], aq.moedas), state="disabled")
        m.add_separator()
        item(m, "Alimentar", aq.alimentar)
        item(m, "Fazer carinho", lambda: aq.carinho(p))
        item(m, "Limpar a água (%d%% suja)" % aq.sujeira, aq.limpar, "normal" if aq.sujeira >= 5 else "disabled")
        item(m, "Podar as algas (%d%% altas)" % aq.mato, aq.podar, "normal" if aq.mato >= 5 else "disabled")
        m.add_separator()

        g = grupo(m, "Foco")
        if aq.sessao:
            item(g, "Cancelar " + aq.sessao["tipo"], lambda: setattr(aq, "sessao", None))
            g.add_separator()
        for minutos in (15, 25, 50):
            item(g, "Focar %d min (ganha $%d)" % (minutos, minutos), lambda n=minutos: aq.iniciar_foco(n))

        g = grupo(m, "Peixes")
        for q in aq.peixes:
            escolha(g, "%s, %s%s" % (q.nome, FASES[q.fase][1], " *" if q.lendario else ""), q is p,
                    lambda q=q: setattr(self, "foco", q))
        g.add_separator()
        item(g, "Renomear " + p.nome + "...", lambda: self.renomear(p))
        item(g, "Aumentar " + p.nome, lambda: aq.redimensionar(p, .1))
        item(g, "Diminuir " + p.nome, lambda: aq.redimensionar(p, -.1))
        item(g, "Soltar " + p.nome + " no mar...", lambda: self.soltar_no_mar(p),
             "normal" if len(aq.peixes) > 1 else "disabled")
        g.add_separator()
        preco(g, "Novo peixe, %d de %d" % (len(aq.peixes), MAX_PEIXES), PRECO_PEIXE, self.novo, aq.vagas() > 0)
        if aq.ovo:
            falta = max(1, math.ceil((aq.ovo["nasce"] - time.time()) / 60))
            item(g, "Ovo: nasce em %d min" % falta, None, "disabled")
        else:
            preco(g, "Formar casal, 2 adultos felizes", PRECO_CASAL, aq.formar_casal, bool(aq.casal()))
        preco(g, "Isca para visitantes", PRECO_ISCA, aq.jogar_isca, not aq.visita and aq.prox_visita > 6)
        g.add_separator()
        caixa(g, "Nadar em cardume", cfg["cardume"], liga("cardume"))

        g = grupo(m, "Conquistas (%d de %d)" % (len(aq.conquistas), len(CONQUISTAS)))
        for k, (nome, desc, secreta, _) in CONQUISTAS.items():
            tem = k in aq.conquistas
            caixa(g, "???: conquista secreta" if secreta and not tem else nome + ": " + desc, tem, None)

        m.add_separator()
        g = grupo(m, "Aparência")
        c = grupo(g, "Tema")
        for k, (nome, valor, *_) in TEMAS.items():
            if k in aq.temas:
                escolha(c, nome, cfg["tema"] == k, lambda k=k: self.por_tema(k))
            else:
                preco(c, nome, valor, lambda k=k: self.por_tema(k))
        c = grupo(g, "Enfeites")
        for k, (nome, valor, *_) in ENFEITES.items():
            if k in aq.enfeites:
                caixa(c, nome, aq.enfeites[k]["visivel"], lambda k=k: self.mostrar_enfeite(k))
            else:
                preco(c, nome, valor, lambda k=k: self.por_enfeite(k))
        visiveis = [k for k, v in aq.enfeites.items() if v["visivel"]]
        if visiveis:
            c.add_separator()
            for k in visiveis:
                item(c, "Mover " + ENFEITES[k][0] + " com o mouse", lambda k=k: setattr(self, "movendo", k))
        g.add_separator()
        caixa(g, "Fundo transparente", cfg["fundo"] == "transparente",
              liga("fundo", "transparente", "agua"))
        g.add_separator()
        for nome, v in (("pequeno", .8), ("médio", 1.0), ("grande", 1.4), ("enorme", 1.9)):
            escolha(g, "Zoom " + nome, cfg["escala"] == v, lambda v=v: self.mudar("escala", v))

        g = grupo(m, "Relógio e clima")
        caixa(g, "Mostrar relógio", cfg["relogio"], liga("relogio"))
        item(g, "Mover com o mouse (clique para soltar)", self.mover_relogio)
        c = grupo(g, "Posições prontas")
        for ny, fy in (("Em cima", 0.0), ("No meio", .5), ("Embaixo", 1.0)):
            if fy:
                c.add_separator()
            for nx, fx in (("à esquerda", 0.0), ("no centro", .5), ("à direita", 1.0)):
                escolha(c, ny + ", " + nx, cfg["pos_relogio"] == [fx, fy],
                        lambda v=(fx, fy): self.mudar("pos_relogio", list(v)))
        g.add_separator()
        cidade = cfg["cidade"]
        item(g, "Cidade do clima: %s..." % (cidade["nome"] if cidade else "escolher"), self.escolher_cidade)
        if cidade:
            item(g, "Desligar o clima", lambda: self.mudar("cidade", None))

        g = grupo(m, "Comida automática")
        for h in sorted({"08:00", "12:00", "18:00", "22:00"} | set(cfg["comida_auto"])):
            caixa(g, h, h in cfg["comida_auto"], lambda h=h: self.alternar_refeicao(h))
        g.add_separator()
        item(g, "Outro horário...", self.outro_horario)

        g = grupo(m, "Janela")
        for nome, v in (("Sempre por cima das janelas", True), ("Só na área de trabalho", False)):
            escolha(g, nome, bool(cfg["topo"]) == v, lambda v=v: self.mudar("topo", v))
        g.add_separator()
        caixa(g, "Travar posição e tamanho", cfg["travado"], liga("travado"))
        c = grupo(g, "Canto da tela", solto)
        for nome, l, a in (("Superior esquerdo", "esquerda", "cima"), ("Superior direito", "direita", "cima"),
                           ("Inferior esquerdo", "esquerda", "baixo"), ("Inferior direito", "direita", "baixo")):
            item(c, nome, lambda l=l, a=a: self.ir_para(l, a))
        item(g, "Voltar ao tamanho padrão", self.tamanho_padrao, solto)
        if WINDOWS:
            g.add_separator()
            caixa(g, "Iniciar com o Windows", self.autostart(), self.alternar_autostart)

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

    def mudar(self, chave, valor):
        if chave == "escala":                 # o zoom muda o desenho, nao a janela
            self.guardar_tamanho()
        self.aq.config[chave] = valor
        if chave == "pos_relogio":            # escolher uma posicao implica querer ve-lo
            self.aq.config["relogio"] = True
        if chave in ("escala", "fundo"):
            self.montar()
        self.camada()
        self.aq.salvar()

    def novo(self):
        self.foco = self.aq.comprar_peixe() or self.foco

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
            self.raiz.after(1000, self.quadro)
            return
        self.aplicar_ret()
        mx = self.raiz.winfo_pointerx() - self.raiz.winfo_rootx()
        my = self.raiz.winfo_pointery() - self.raiz.winfo_rooty()
        dentro = bool(self.arrasto) or (0 <= mx < self.w and 0 <= my < self.h)
        x, y = mx / self.tela.cw, my / self.tela.ch
        if self.movendo:
            self.seguir_mouse(x, y)
        livre = dentro and not self.arrasto and my > self.pfim and y < CHAO
        self.aq.cursor = (x, y) if livre else None
        painel = dentro and not self.movendo
        visivel = painel, painel and not self.aq.config["travado"], bool(self.movendo)
        if visivel != self.mouse_dentro:
            self.mouse_dentro = visivel
            for itens, v in zip(([self.painel], self.moldura, [self.placa]), visivel):
                for item in itens:
                    self.cv.itemconfigure(item, state="normal" if v else "hidden")
        if dentro:
            self.foco = self.aq.perto(x, y, 0) or self.foco
        self.aq.passo(dt)
        self.tocar_sino()
        if self.plinhas != 4 + bool(self.aq.config["cidade"]):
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
        gasto = (time.perf_counter() - ini) * 1000
        self.raiz.after(max(4, round(1000 / FPS - gasto)), self.quadro)

    def tocar_sino(self):
        if self.aq.sino:
            self.aq.sino = False
            self.raiz.bell()

    def info(self):
        p, t = self.foco, self.ui
        y0, col = self.py / t.ch, self.pcol
        dias = int((time.time() - p.nasceu) // 86400)
        idade = "%d dia%s" % (dias, "" if dias == 1 else "s")
        titulo = "%s, %s%s" % (p.nome, FASES[p.fase][1], " lendário" if p.lendario else "")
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
        if not self.aq.salvou:
            t.txt(1.5, y0 + 1.2 * self.plinhas + 1.1, "! nao consegui gravar o save", "#ff6b6b")
        for x, nome in self.BOTOES:
            t.txt(x, (self.h - self.barra * .55) / t.ch, nome, "#ffe2a8")

    def sair(self):
        self.aq.salvar()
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
                  " f foco 25 min  n novo peixe ($30)  i isca ($10)\x1b[K\r\n"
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


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "status":
        return status()
    if arg not in ("", "--terminal", "alimentar"):
        return print(__doc__)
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
