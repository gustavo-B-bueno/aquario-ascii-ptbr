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
MAX_PEIXES = 6
HORA_DORMIR, HORA_ACORDAR = 23, 6

PASTA = Path(os.environ.get("AQUARIO_PASTA") or Path.home() / ".aquario-ascii")
NOMES = ["Bolha", "Pixel", "Byte", "Coral", "Escama", "Ping", "Netuno", "Sushi"]
CORPOS = ["(", "{", "=", "["]
ESPELHO = str.maketrans("<>(){}[]/\\", "><)(}{][\\/")
WINDOWS = sys.platform == "win32"


def limitar(v, a, b):
    return a if v < a else b if v > b else v


@lru_cache(maxsize=8192)
def _hex(h, s, l):
    r, g, b = colorsys.hls_to_rgb((h % 120) / 120, l / 40, s / 20)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def cor(h, s=1.0, l=0.6):
    """h, s, l de 0 a 1. Arredonda para reaproveitar cores ja calculadas."""
    return _hex(round(h * 120), round(limitar(s, 0, 1) * 20),
                round(limitar(l, 0, 1) * 40))


def barra(v, n=10):
    cheio = round(limitar(v, 0, 100) / 100 * n)
    return "#" * cheio + "-" * (n - cheio)


# --------------------------------------------------------------------- save
CONFIG_PADRAO = {"pos": None, "escala": 1.0, "fundo": "transparente",
                 "topo": True, "relogio": True, "tam": None,
                 "pos_relogio": [.5, 0.0], "travado": False}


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
        self.x, self.y = random.uniform(8, LARGURA - 8), random.uniform(6, CHAO - 3)
        self.vx, self.vy = random.choice((-3, 3)), 0.0
        self.lado = math.copysign(1, self.vx)   # -1 esquerda, 1 direita
        self.fase_nado = random.random() * 6
        self.alvo, self.troca_alvo = (self.x, self.y), 0.0
        self.pisca = random.uniform(1, 5)
        self.tam = self.tamanho_alvo()

    def dados(self):
        return {k: getattr(self, k) for k in
                ("nome", "matiz", "corpo", "xp", "saciedade", "humor", "ajuste", "nasceu")}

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


# ----------------------------------------------------------------- simulacao
class Aquario:
    """Toda a vida do aquario. Nao sabe se vai para a tela ou para o terminal."""

    def __init__(self, terminal=False):
        self.terminal = terminal
        d = carregar()
        cfg = d.get("config") if isinstance(d.get("config"), dict) else {}
        self.config = {k: cfg.get(k, v) for k, v in CONFIG_PADRAO.items()}
        self.config["escala"] = _numero(self.config["escala"], 1.0, 0.6, 2.5)
        for chave in ("pos", "tam"):
            v = self.config[chave]
            if not (isinstance(v, list) and len(v) == 2 and all(type(n) is int for n in v)):
                self.config[chave] = None
        v = self.config["pos_relogio"]        # fracao da largura e da altura, de 0 a 1
        v = v if isinstance(v, list) and len(v) == 2 else [.5, 0.0]
        self.config["pos_relogio"] = [_numero(v[0], .5, 0, 1), _numero(v[1], 0.0, 0, 1)]
        self.peixes = [Peixe(p) for p in d["peixes"][:MAX_PEIXES]] if d else []
        if not self.peixes:
            self.peixes = [Peixe({"nome": "Bolha", "matiz": 0.08, "corpo": "("})]
        self.relogio_real = _numero(d.get("visto"), time.time(), 0, 1e11)
        self.comida, self.bolhas, self.efeitos = [], [], []
        self.t = 0.0
        self.cursor = None            # (x, y) do mouse, em caracteres
        self.prox_bolha = 1.0
        self.visita, self.prox_visita = None, random.uniform(60, 180)
        self.ult_save = 0.0
        self.salvou = True
        rnd = random.Random(7)        # cenario sempre igual entre execucoes
        self.algas = [(x + rnd.uniform(-.4, .4), rnd.randint(3, 7), rnd.random() * 6,
                       rnd.uniform(.28, .42))
                      for base in range(0, MAX_COLUNAS, 46)
                      for x in (base + d for d in (3, 5.5, 8, 17, 19.5, 30, 37, 39.5, 42.5))]
        self.areia = [(rnd.choice(".,:;.'\"`"), rnd.uniform(.3, .55))
                      for _ in range(MAX_COLUNAS)]
        self.passar_tempo()           # fome acumulada enquanto estava fechado

    # -- persistencia
    def salvar(self):
        self.ult_save = self.t
        self.salvou = gravar({"versao": 1, "visto": time.time(), "config": self.config,
                              "peixes": [p.dados() for p in self.peixes]})

    def passar_tempo(self):
        agora = time.time()
        horas = max(0.0, agora - self.relogio_real) / 3600
        self.relogio_real = agora
        for p in self.peixes:
            p.saciedade = max(0.0, p.saciedade - 100 / HORAS_ATE_FOME * horas)
            # o humor caminha devagar para a saciedade; o peixe nunca morre
            p.humor += (max(p.saciedade, 15) - p.humor) * (1 - math.exp(-horas / 4))

    # -- acoes
    def alimentar(self, x=None, n=5):
        x = LARGURA * random.uniform(.2, .8) if x is None else x
        for _ in range(min(n, 40 - len(self.comida))):
            self.comida.append({"x": limitar(x + random.uniform(-2.5, 2.5), 1, LARGURA - 1),
                                "y": random.uniform(.6, 1.8), "f": random.random() * 6,
                                "vida": 40.0, "c": random.choice("*+.%"),
                                "h": random.uniform(.04, .14)})

    def carinho(self, p=None):
        p = p or min(self.peixes, key=lambda q: q.humor)
        p.humor = min(100, p.humor + 6)
        p.vy -= 1.2
        self.efeito(p.x, p.y - 1.2 * p.tam, "<3", .95)

    def redimensionar(self, p, delta):
        p.ajuste = round(limitar(p.ajuste + delta, .6, 1.6), 2)
        self.salvar()

    def novo_peixe(self):
        if len(self.peixes) >= MAX_PEIXES:
            return None
        usados = {p.nome for p in self.peixes}
        livres = [n for n in NOMES if n not in usados] or NOMES
        # escolhe a cor mais distante das que ja existem
        matiz = max((random.random() for _ in range(30)), key=lambda h: min(
            min(abs(h - p.matiz), 1 - abs(h - p.matiz)) for p in self.peixes))
        p = Peixe({"nome": random.choice(livres), "matiz": matiz})
        p.y = 2.5
        self.peixes.append(p)
        self.salvar()
        return p

    def efeito(self, x, y, txt, h, vx=0.0, vy=-1.1, vida=1.6):
        self.efeitos.append([x, y, txt, h, vx, vy, vida, vida])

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
        self.bolhas = [b for b in self.bolhas if b[1] > .7]

        for e in self.efeitos:
            e[0] += e[4] * dt
            e[1] += e[5] * dt
            e[6] -= dt
        self.efeitos = [e for e in self.efeitos if e[6] > 0]

        if self.visita:
            v = self.visita
            v["x"] += v["v"] * (1 + .8 * math.sin(self.t * 2.5)) * dt
            if not -6 < v["x"] < LARGURA + 6:
                self.visita, self.prox_visita = None, random.uniform(150, 400)
        else:
            self.prox_visita -= dt
            if self.prox_visita <= 0:
                s = random.choice((-1, 1))
                self.visita = {"x": -5 if s > 0 else LARGURA + 5, "v": 2.2 * s,
                               "y": random.uniform(6, CHAO - 5), "h": random.choice((.83, .75, .02))}
        if self.t - self.ult_save > 30:
            self.salvar()

    def _nadar(self, p, dt):
        p.tam += (p.tamanho_alvo() - p.tam) * min(1, dt * 2)
        meio = p.meio(self.terminal)
        com_fome = p.saciedade < 96
        presa = min(self.comida, key=lambda c: (c["x"] - p.x) ** 2 + 4 * (c["y"] - p.y) ** 2,
                    default=None) if com_fome else None
        dormindo = self.noite and not presa and not self.cursor
        p.dormindo = dormindo
        if presa:
            dx = presa["x"] - p.x
            ax = presa["x"] - math.copysign(meio * .8, dx) if abs(dx) > meio else presa["x"]
            alvo, vel = (ax, presa["y"]), 12.0
        elif self.cursor and p.humor > 40 and not self.noite:
            i = self.peixes.index(p)          # cada um para num lugar em volta do mouse
            alvo = (self.cursor[0] + math.cos(i * 2.4 + self.t * .5) * (meio + 3),
                    self.cursor[1] + math.sin(i * 2.4 + self.t * .7) * 2.2)
            vel = 6.0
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
        k = min(1, dt * (4 if presa else 1.6))
        if not presa:                         # peixes nao ficam um em cima do outro
            for q in self.peixes:
                if q is not p:
                    ox, oy = p.x - q.x, p.y - q.y
                    lx, ly = meio + q.meio(self.terminal), .8 * (p.tam + q.tam)
                    if abs(ox) < lx and abs(oy) < ly:
                        lado = oy or (1 if id(p) > id(q) else -1)
                        p.vy += math.copysign(6 * (1 - abs(oy) / ly), lado) * dt
                        p.vx += math.copysign(5 * (1 - abs(ox) / lx), ox) * dt
        p.vx += (dx / dist * vel - p.vx) * k
        p.vy += (dy / dist * vel * .5 - p.vy) * k
        p.x = limitar(p.x + p.vx * dt, min(meio + .4, LARGURA / 2), max(LARGURA - meio - .4, LARGURA / 2))
        p.y = limitar(p.y + p.vy * dt, 1.6 + .4 * p.tam, CHAO - .2 - .5 * p.tam)
        if abs(p.vx) > .5:                    # vira aos poucos, como uma folha girando
            p.virando = math.copysign(1, p.vx)
        p.lado += limitar(getattr(p, "virando", p.lado) - p.lado, -4.5 * dt, 4.5 * dt)
        p.fase_nado += dt * (2.5 + math.hypot(p.vx, p.vy) * 1.1)
        p.pisca -= dt
        if p.pisca < -.15:
            p.pisca = random.uniform(2, 6)
        if dormindo and random.random() < dt * .35:
            self.efeito(p.x + meio * p.lado, p.y - .8, "z", .6, .4, -.7, 2.5)

        if com_fome:
            for c in self.comida:
                if abs(c["x"] - p.x) < meio + .5 and abs(c["y"] - p.y) < .5 * p.tam + .35:
                    self.comida.remove(c)
                    antes = p.fase
                    p.saciedade = min(100, p.saciedade + SACIEDADE_POR_FLOCO)
                    p.humor = min(100, p.humor + 3)
                    p.xp += XP_POR_FLOCO
                    self.efeito(c["x"], c["y"] - .5, "+", .33, 0, -1.4, .9)
                    if p.fase > antes:
                        self.efeito(p.x, p.y - 1.8, p.nome + " cresceu!", .15, 0, -.8, 3.0)
                        for a in range(10):
                            self.efeito(p.x, p.y, "*", a / 10, math.cos(a * .628) * 7,
                                        math.sin(a * .628) * 3.5, 1.2)
                        self.salvar()
                    break

    # -- desenho: so chama r.car (um caractere) e r.txt (uma linha)
    def desenhar(self, r, relogio=True):
        t = self.t
        luz = .72 if self.noite else 1.0
        for i in range(math.ceil(LARGURA)):
            o = math.sin(i * .45 + t * 1.6) + math.sin(i * .21 - t * 1.1)
            r.car(i + .5, .75 + o * .14, "~" if o > -.6 else "-",
                  cor(.55 + o * .02, .9, (.55 + o * .08) * luz))
        if relogio and self.config["relogio"]:
            r.relogio(time.strftime("%H:%M"), t, luz, *self.config["pos_relogio"])
        if self.visita:
            v = self.visita
            y = min(v["y"], CHAO - 2) + math.sin(t * 2.5) * .5
            c = cor(v["h"], .7, .66 * luz)
            for i, ch in enumerate("(o_o)"):
                r.car(v["x"] + i - 2, y, ch, c)
            for i in range(4):
                r.car(v["x"] - 1.5 + i + math.sin(t * 5 + i) * .25, y + .95,
                      "/|\\"[int(t * 5 + i) % 3], cor(v["h"], .6, .55 * luz))
        for x, alt, f, h in self.algas:
            if x > LARGURA - 1:
                break
            alt = max(2, round(alt * limitar(CHAO / 16, .4, 1.8)))
            for j in range(alt):
                o = math.sin(t * 1.3 + f + j * .55)
                r.car(x + o * .13 * (j + 1), CHAO - .4 - j * .92,
                      ("}" if j % 2 else ")") if o > 0 else ("{" if j % 2 else "("),
                      cor(h, .85, (.32 + .27 * j / alt + .03 * o) * luz))
        for c in self.comida:
            r.car(c["x"], c["y"], c["c"], cor(c["h"], .9, .62 * min(1, c["vida"] / 4)))
        for b in self.bolhas:
            r.car(b[0], b[1], "." if b[3] < .5 else "o" if b[3] < .85 else "O",
                  cor(.53, .8, .72 * luz), .8)
        for p in self.peixes:
            self._desenhar_peixe(r, p, luz)
        for x, y, txt, h, _, _, vida, total in self.efeitos:
            c = cor(h, .95, .25 + .45 * min(1, vida / total * 1.6))
            if len(txt) == 1:
                r.car(x, y, txt, c)
            else:
                x = limitar(x - len(txt) / 2, .5, max(.5, LARGURA - len(txt) - .5))
                r.txt(x, max(1.5, y), txt, c)
        for i, (ch, l) in enumerate(self.areia[:math.ceil(LARGURA)]):
            r.car(i + .5, CHAO + .35, ch, cor(.115, .55, l * luz + .08))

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
        for i, ch in enumerate(s):                      # i = 0 e o rabo
            rabo = 1 - i / (n - 1)
            onda = math.sin(p.fase_nado * 1.6 + rabo * 3.2) * amp * (.15 + rabo)
            if ch == "°":
                ch = olho
                c = "#f4faff"
            else:
                c = cor(p.matiz + rabo * .13 + .02 * math.sin(self.t * 2 + i),
                        sat, (.60 + .08 * math.sin(self.t * 3 - i * .8)) * luz)
            x = p.x + (i - (n - 1) / 2) * passo * sentido
            r.car(x, p.y + onda, ch.translate(ESPELHO) if virado else ch, c, p.tam, True)
            if p.fase >= 3 and not self.terminal and i == n // 2:
                c2 = cor(p.matiz + .12, sat, .55 * luz)
                r.car(x, p.y + onda - .55 * p.tam, "\\" if virado else "/", c2, p.tam * .6, True)
                r.car(x, p.y + onda + .6 * p.tam, "/" if virado else "\\", c2, p.tam * .5, True)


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
        self.px = px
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

    REL_L, REL_A = 19, 2.5                # tamanho do relogio, em caracteres

    def canto_relogio(self, fx, fy):
        """Onde comeca o relogio; por ser fracao, acompanha o tamanho do aquario."""
        return (1 + fx * max(0, LARGURA - 2 - self.REL_L),
                2.5 + fy * max(0, CHAO - 3.2 - self.REL_A))

    def relogio(self, hhmm, t, luz, fx, fy):
        x0, y0 = self.canto_relogio(fx, fy)
        for k, d in enumerate(hhmm):
            if d == ":":
                for y in (.6, 1.8):
                    self.car(x0 + 9.5, y0 + y, "•", cor(.55, .3, .8 * luz))
                continue
            px = x0 + (0, 4.6, 0, 11.4, 16)[k]
            for i, b in enumerate(DIGITOS[d]):
                if b == "1":
                    cx = px + i % 3 * 1.2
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
        self.movendo_relogio = False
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
        self.agua = [] if transparente else [
            ret(0, 0, 1, 1, width=0, fill="#%02x%02x%02x" % (10 - i // 4, 44 - i, 82 - i * 2))
            for i in range(24)]
        self.chao = ret(0, 0, 1, 1, width=0, fill="#1a1710")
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
        self.pfim = self.py + 3.9 * self.ui.ch
        cv.coords(self.painel, 0, self.py, self.pcol * self.ui.cw, self.pfim)
        g, k = round(4 * self.dpi), round(12 * self.dpi)
        for item, r in zip(self.moldura, (
                (0, 0, w, g), (0, h - g, w, h), (0, 0, g, h), (w - g, 0, w, h),
                (0, 0, k, k), (w - k, 0, w, k), (0, h - k, k, h), (w - k, h - k, w, h))):
            cv.coords(item, *r)
        self.raiz.geometry("%dx%d+%d+%d" % (w, h, x, y))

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
        self.aq.config["relogio"] = self.movendo_relogio = True

    def relogio_no_mouse(self, x, y):
        """O relogio segue o mouse (x, y em caracteres) ate o proximo clique."""
        t = self.tela
        fx = (x - t.REL_L / 2 - 1) / max(.1, LARGURA - 2 - t.REL_L)
        fy = (y - t.REL_A / 2 - 2.5) / max(.1, CHAO - 3.2 - t.REL_A)
        self.aq.config["pos_relogio"] = [round(limitar(fx, 0, 1), 3), round(limitar(fy, 0, 1), 3)]
        a, b = t.canto_relogio(*self.aq.config["pos_relogio"])
        self.cv.coords(self.placa, (a - 1) * t.cw, (b - .7) * t.ch,
                       (a + t.REL_L) * t.cw, (b + t.REL_A + .7) * t.ch)

    def relogio_coberto(self):
        """O painel de status esta na frente do relogio?"""
        x, y = self.tela.canto_relogio(*self.aq.config["pos_relogio"])
        return ((y - .5) * self.tela.ch < self.pfim
                and (x - .5) * self.tela.cw < self.pcol * self.ui.cw)

    def apertou(self, e):
        if self.movendo_relogio:              # este clique larga o relogio
            self.movendo_relogio = False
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
            menu.add_command(label="    " + texto, command=acao, state=estado)

        def caixa(menu, texto, ligado, acao):
            menu.add_command(label=("[x] " if ligado else "[ ] ") + texto, command=acao)

        def escolha(menu, texto, atual, acao):
            menu.add_command(label=("(o) " if atual else "( ) ") + texto, command=acao)

        solto = "disabled" if cfg["travado"] else "normal"
        m = grupo(self.raiz)
        m.add_command(label="><> %s, %s" % (p.nome, FASES[p.fase][1]), state="disabled")
        m.add_separator()
        item(m, "Alimentar", aq.alimentar)
        item(m, "Fazer carinho", lambda: aq.carinho(p))
        m.add_separator()

        g = grupo(m, "Peixes")
        for q in aq.peixes:
            escolha(g, "%s, %s" % (q.nome, FASES[q.fase][1]), q is p,
                    lambda q=q: setattr(self, "foco", q))
        g.add_separator()
        item(g, "Renomear " + p.nome + "...", lambda: self.renomear(p))
        item(g, "Aumentar " + p.nome, lambda: aq.redimensionar(p, .1))
        item(g, "Diminuir " + p.nome, lambda: aq.redimensionar(p, -.1))
        g.add_separator()
        item(g, "Novo peixe (%d de %d)" % (len(aq.peixes), MAX_PEIXES), self.novo,
             "normal" if len(aq.peixes) < MAX_PEIXES else "disabled")

        g = grupo(m, "Aparência")
        caixa(g, "Fundo transparente", cfg["fundo"] == "transparente",
              liga("fundo", "transparente", "agua"))
        g.add_separator()
        for nome, v in (("pequeno", .8), ("médio", 1.0), ("grande", 1.4), ("enorme", 1.9)):
            escolha(g, "Zoom " + nome, cfg["escala"] == v, lambda v=v: self.mudar("escala", v))

        g = grupo(m, "Relógio")
        caixa(g, "Mostrar relógio", cfg["relogio"], liga("relogio"))
        item(g, "Mover com o mouse (clique para soltar)", self.mover_relogio)
        for ny, fy in (("Em cima", 0.0), ("No meio", .5), ("Embaixo", 1.0)):
            g.add_separator()
            for nx, fx in (("à esquerda", 0.0), ("no centro", .5), ("à direita", 1.0)):
                escolha(g, ny + ", " + nx, cfg["pos_relogio"] == [fx, fy],
                        lambda v=(fx, fy): self.mudar("pos_relogio", list(v)))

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
        self.foco = self.aq.novo_peixe() or self.foco

    def renomear(self, p):
        from tkinter import simpledialog
        n = simpledialog.askstring("Renomear", "Novo nome:", initialvalue=p.nome, parent=self.raiz)
        if n and n.strip():
            p.nome = n.strip()[:14]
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
            self.raiz.after(1000, self.quadro)
            return
        self.aplicar_ret()
        mx = self.raiz.winfo_pointerx() - self.raiz.winfo_rootx()
        my = self.raiz.winfo_pointery() - self.raiz.winfo_rooty()
        dentro = bool(self.arrasto) or (0 <= mx < self.w and 0 <= my < self.h)
        x, y = mx / self.tela.cw, my / self.tela.ch
        if self.movendo_relogio:
            self.relogio_no_mouse(x, y)
        livre = dentro and not self.arrasto and my > self.pfim and y < CHAO
        self.aq.cursor = (x, y) if livre else None
        painel = dentro and not self.movendo_relogio
        visivel = painel, painel and not self.aq.config["travado"], self.movendo_relogio
        if visivel != self.mouse_dentro:
            self.mouse_dentro = visivel
            for itens, v in zip(([self.painel], self.moldura, [self.placa]), visivel):
                for item in itens:
                    self.cv.itemconfigure(item, state="normal" if v else "hidden")
        if dentro:
            self.foco = self.aq.perto(x, y, 0) or self.foco
        self.aq.passo(dt)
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

    def info(self):
        p, t = self.foco, self.ui
        y0, col = self.py / t.ch, self.pcol
        dias = int((time.time() - p.nasceu) // 86400)
        t.txt(1.5, y0 + .75, "%s, %s" % (p.nome, FASES[p.fase][1]), cor(p.matiz, .9, .7))
        idade = "%d dia%s" % (dias, "" if dias == 1 else "s")
        t.txt(col - 2 - len(idade), y0 + .75, idade, "#7f9bb8")
        t.txt(1.5, y0 + 1.95, "comida " + barra(p.saciedade), cor(.1, .85, .68))
        t.txt(20.5, y0 + 1.95, "humor " + barra(p.humor), cor(.9, .85, .68))
        t.txt(1.5, y0 + 3.15, "cresce " + barra(p.progresso(), int(col) - 11), cor(.35, .7, .62))
        if not self.aq.salvou:
            t.txt(1.5, y0 + 4.6, "! nao consegui gravar o save", "#ff6b6b")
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
        i, j = int(x), int(y)
        if 0 <= i < LARGURA and 0 <= j < ALTURA:
            self.g[j][i] = (ch, c)

    def txt(self, x, y, s, c):
        for k, ch in enumerate(s):
            self.car(int(x) + k, y, ch, c)

    def relogio(self, hhmm, t, luz, fx, fy):
        x0, y0 = 1 + round(fx * (LARGURA - 11)), 2 + round(fy * (CHAO - 4))
        for k, ch in enumerate(hhmm):
            self.car(x0 + k * 2, y0, ch, cor(k / 6 - t * .02, .75, .68 * luz))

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
                aq.novo_peixe()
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
            g.limpar()
            aq.desenhar(g)
            sys.stdout.write(
                g.ansi() + "\x1b[0m %s, %s  comida %s  humor %s\x1b[K\r\n"
                % (p.nome, FASES[p.fase][1], barra(p.saciedade, 6), barra(p.humor, 6))
                + " a alimentar  c carinho  +/- tamanho  n novo\x1b[K\r\n"
                  " tab troca peixe  r relógio  q sair\x1b[K")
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
