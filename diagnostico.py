import importlib.machinery, importlib.util, json, os, sys, tempfile, time, statistics as st
from pathlib import Path
os.environ["AQUARIO_PASTA"] = tempfile.mkdtemp()
l = importlib.machinery.SourceFileLoader("aquario", str(Path(__file__).with_name("aquario.pyw")))
aq = importlib.util.module_from_spec(importlib.util.spec_from_loader("aquario", l)); l.exec_module(aq)
aq.Atualizador.procurar = lambda *a: False; aq.Clima.manter = lambda *a: None
j = aq.Janela(); a = j.aq; r = j.raiz
a.moedas = 9999
for e in ("palhaco", "baiacu", "espada", "medusa", "cavalo"):
    a.comprar_peixe(e).xp = 300
a.comprar_brinquedo("anel"); a.comprar_brinquedo("bola"); a.comprar_enfeite("coral")
res = {}
# mede o intervalo real entre quadros e o tempo de redesenho
orig = j.quadro
marcas, redesenho = [], []
def quadro():
    marcas.append(time.perf_counter())
    orig()
    t = time.perf_counter(); r.update_idletasks(); redesenho.append(time.perf_counter() - t)
j.quadro = quadro
cenarios = [
    ("tudo_60fps_transp_620", dict(fps=60, fundo="transparente", tam=[620, 350])),
    ("tudo_60fps_transp_386", dict(fps=60, fundo="transparente", tam=None)),
    ("tudo_60fps_agua_620", dict(fps=60, fundo="agua", tam=[620, 350])),
    ("sem_brilho", dict(efeitos={**a.config["efeitos"], "brilho": False})),
    ("sem_brilho_raios_part", dict(efeitos={**a.config["efeitos"], "brilho": False, "raios": False, "particulas": False})),
    ("30fps_tudo", dict(fps=30, efeitos={k: True for k in a.config["efeitos"]})),
]
fila = list(cenarios)
def proximo():
    if res.get("_atual"):
        nome = res.pop("_atual")
        iv = [b - a_ for a_, b in zip(marcas, marcas[1:])]
        res[nome] = {"quadros": len(marcas), "intervalo_ms": round(st.mean(iv) * 1000, 1),
                     "p95_ms": round(sorted(iv)[int(len(iv) * .95)] * 1000, 1),
                     "redesenho_ms": round(st.mean(redesenho) * 1000, 1), "custo_py_ms": round(j.custo * 1000, 1),
                     "fps_escolhido": j.fps, "itens": len(r.nametowidget('.') and j.cv.find_all())}
    if not fila:
        return menu()
    nome, cfg = fila.pop(0)
    a.config.update(cfg); j.fps = a.config["fps"]; j.montar()
    marcas.clear(); redesenho.clear(); res["_atual"] = nome
    r.after(6000, proximo)
def menu():
    import tkinter as tk
    j.fotografando = False
    class E: x = y = 0; x_root = 300; y_root = 300
    tempos = []
    antes = len(r.winfo_children())
    tk.Menu.tk_popup = lambda self, x, y, entry="": None
    for _ in range(5):
        t = time.perf_counter(); j.menu(E()); tempos.append(round((time.perf_counter() - t) * 1000, 1))
    res["menu_montar_ms"] = tempos
    res["menus_acumulados"] = len(r.winfo_children()) - antes
    res["erro_log"] = (aq.PASTA / "erro.log").read_text("utf-8")[-800:] if (aq.PASTA / "erro.log").exists() else ""
    print(json.dumps(res, indent=1))
    j.sair()
import cProfile, pstats, io
perfil = cProfile.Profile()
fila[:] = []
a.config.update(fps=60, fundo="transparente", tam=[620, 350]); j.montar()
def fim():
    perfil.disable()
    sio = io.StringIO()
    pstats.Stats(perfil, stream=sio).sort_stats("tottime").print_stats(28)
    print(sio.getvalue()[-6000:])
    menu()
perfil.enable()
r.after(6000, fim)
r.mainloop()
