"""Aquario pesado como o do Gustavo (1920x367, 12 peixes, todas as estruturas): pintura real no Windows."""
import importlib.machinery, importlib.util, os, sys, tempfile, time, random
from pathlib import Path
arq = sys.argv[1]
os.environ["AQUARIO_PASTA"] = tempfile.mkdtemp(prefix="aquario-pesado-")
_l = importlib.machinery.SourceFileLoader("aquario", arq)
aq = importlib.util.module_from_spec(importlib.util.spec_from_loader("aquario", _l))
_l.exec_module(aq)
aq.Atualizador.procurar = lambda *a: False
aq.Clima.manter = lambda *a: None
random.seed(3)
j = aq.Janela()
j.agendar = lambda ini: None
a = j.aq
sw, sh = j.raiz.winfo_screenwidth(), j.raiz.winfo_screenheight()
a.config.update(tam=[min(1920, sw), 367], pos=[0, sh - 367 - 40], fundo="transparente", painel_tam=.85)
a.peixes = [aq.Peixe({"especie": e, "xp": 300, "saciedade": 90, "humor": 90})
            for e in ["comum"] * 5 + ["palhaco"] * 2 + ["baiacu"] * 2 + ["espada"] * 2 + ["cascudo"]]
for k in aq.ENFEITES:
    a.enfeites[k] = {"x": random.random(), "visivel": True}
for k in aq.BRINQUEDOS:
    a.brinquedos[k] = {"visivel": True}
j.montar()
for _ in range(60):
    j.quadro(); j.raiz.update()
q = p = 0.0; n = 200; tempos = []
for _ in range(n):
    t0 = time.perf_counter(); j.ultimo = t0 - 1 / 30
    j.quadro(); t1 = time.perf_counter()
    j.raiz.update_idletasks(); t2 = time.perf_counter()
    j.raiz.update()
    q += t1 - t0; p += t2 - t1; tempos.append(t2 - t0)
tempos.sort()
ativos = sum(sum(1 for e in s[1] if e[2]) for s in j.tela.secoes.values())
print("%-14s quadro %5.1f ms  pintura %5.1f ms  total %5.1f ms  p95 %5.1f ms  itens %d  largura %d" % (
    Path(arq).stem, q / n * 1000, p / n * 1000, (q + p) / n * 1000, tempos[int(n * .95)] * 1000, ativos, aq.LARGURA),
    flush=True)
j.raiz.destroy()
