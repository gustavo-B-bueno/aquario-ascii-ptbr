"""Mede no Windows real quanto custa cada camada num aquario largo (1920 px)."""
import importlib.machinery, importlib.util, json, os, sys, tempfile, time
from pathlib import Path
os.environ["AQUARIO_PASTA"] = tempfile.mkdtemp(prefix="aquario-bench-")
_l = importlib.machinery.SourceFileLoader("aquario", str(Path(__file__).with_name("aquario.pyw")))
aq = importlib.util.module_from_spec(importlib.util.spec_from_loader("aquario", _l))
_l.exec_module(aq)
aq.Atualizador.procurar = lambda *a: False
aq.Clima.manter = lambda *a: None
aq.Aquario.chovendo = lambda self: True
j = aq.Janela()
j.agendar = lambda ini: None                 # o laco e controlado aqui
a = j.aq
sw, sh = j.raiz.winfo_screenwidth(), j.raiz.winfo_screenheight()
a.config.update(tam=[min(1920, sw), 279], pos=[0, sh - 279 - 40], fundo="transparente")
for _ in range(5):
    a.novo("comum") if hasattr(a, "novo") else None
j.montar()
pular = set()
for metodo in ("car", "car_fixo", "txt"):
    def embrulho(self, *a, _f=getattr(aq.Tela, metodo), **k):
        if self.nome not in pular:
            return _f(self, *a, **k)
    setattr(aq.Tela, metodo, embrulho)

def medir(nome, n=120):
    for c in j.tela.secoes.values():          # some com o que ficou da variante anterior
        c[2] = 0
    for _ in range(30):
        j.quadro(); j.raiz.update()
    q = p = 0.0
    pior = 0.0
    for _ in range(n):
        t0 = time.perf_counter(); j.ultimo = t0 - 1 / 30
        j.quadro()
        t1 = time.perf_counter()
        j.raiz.update_idletasks()             # aqui o Tk redesenha a janela
        t2 = time.perf_counter()
        j.raiz.update()
        q += t1 - t0; p += t2 - t1; pior = max(pior, t2 - t0)
    r = "%-34s quadro %5.1f ms  pintura %5.1f ms  pior %5.0f ms  itens %d" % (
        nome, q / n * 1000, p / n * 1000, pior * 1000, sum(sum(1 for e in s[1] if e[2]) for s in j.tela.secoes.values()))
    print(r, flush=True)

print("tela", sw, sh, "largura em letras", aq.LARGURA)
medir("tudo")
for camada in ("algas", "superficie", "chao", "chuva", "figuras", "raios", "epoca", "particulas", "relogio"):
    pular.add(camada); medir("sem " + camada); pular.discard(camada)
pular.update(("algas", "superficie", "chao", "chuva", "figuras", "raios", "epoca", "particulas", "relogio", "sujeira"))
medir("so peixes")
pular.clear()
a.config["fundo"] = "agua"; j.montar(); medir("fundo de agua")
j.raiz.destroy()
