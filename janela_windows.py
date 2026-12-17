"""Teste de fumaca no Windows: abre o aquario de verdade por alguns segundos.

Exercita o que so existe no Windows (bandeja, atalhos, leitura de CPU,
captura de tela, GIF) e grava o resultado em saida/. Uso: py janela_windows.py
"""
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

os.environ["AQUARIO_PASTA"] = tempfile.mkdtemp(prefix="aquario-janela-")
SAIDA = Path(__file__).with_name("saida")
SAIDA.mkdir(exist_ok=True)
_l = importlib.machinery.SourceFileLoader("aquario", str(Path(__file__).with_name("aquario.pyw")))
aq = importlib.util.module_from_spec(importlib.util.spec_from_loader("aquario", _l))
_l.exec_module(aq)
aq.Atualizador.procurar = lambda *a: False   # sem internet no teste
aq.Clima.manter = lambda *a: None

resultado, falhas = {}, []
import tkinter.messagebox as caixas           # uma caixa de dialogo travaria o teste
for nome in ("showinfo", "showwarning", "showerror"):
    setattr(caixas, nome, lambda *a, n=nome, **k: falhas.append("dialogo %s: %s" % (n, a)))


def medir(nome, f):
    try:
        resultado[nome] = repr(f())[:300]
    except Exception:
        resultado[nome] = "ERRO: " + traceback.format_exc()[-600:]
        falhas.append(nome)


j = aq.Janela()
a = j.aq
a.moedas = 999
for e in ("palhaco", "baiacu", "espada"):
    a.comprar_peixe(e).xp = 300
a.comprar_brinquedo("anel")
a.config["fundo"] = "agua"
j.montar()
a.alimentar()


def testar():
    m = j.maquina
    medir("maquina", lambda: m is not None)
    if m:
        m.cpu()
        time.sleep(.3)
        medir("cpu", m.cpu)
        medir("memoria", m.mem)
        medir("ocioso", m.ocioso)
        medir("online", m.online)
        medir("som", m.som)
        medir("clicou", m.clicou)
    medir("bandeja", lambda: j.bandeja is not None)
    if j.bandeja:
        medir("atalhos", lambda: dict(j.bandeja.atalhos_ok))
        medir("notificar", lambda: j.bandeja.notificar("Aquário ASCII", "teste"))
    medir("tela_cheia", j.tela_cheia)
    medir("area", j.area)
    medir("fps", lambda: (j.fps, round(j.custo * 1000, 2)))

    def foto():
        x, y, w, h = j.retangulo()
        dados = aq.capturar_tela(x, y, w, h)
        (SAIDA / "janela.png").write_bytes(aq.fazer_png(w, h, dados))
        return (x, y, w, h, len(dados), len(set(dados[::97])))
    medir("captura", foto)

    def autostart():
        antes = j.autostart()
        j.alternar_autostart()
        depois = j.autostart()
        if depois != antes:
            j.alternar_autostart()
        return antes, depois, j.autostart()
    medir("iniciar_com_windows", autostart)
    medir("so_area_de_trabalho", lambda: (j.mudar("topo", False), j.so_area_de_trabalho(), j.mudar("topo", True)))
    medir("esconder", lambda: (j.mostrar_esconder(), j.oculto, j.mostrar_esconder(), j.oculto))
    j.mostrar_arquivo = lambda c: None
    medir("gif", j.gravar_gif)


def acha(menu, *nomes):
    return next(i for i, x in enumerate(menu.itens) if any(n in x[1] for n in nomes))


def menu():
    """O menu novo: abre dois niveis, marca uma opcao e precisa continuar aberto."""
    baixo = j.raiz.winfo_screenheight() - 120  # perto da barra de tarefas, como no PC do usuario
    j.menu(type("Clique", (), {"x": 0, "y": 0, "x_root": 150, "y_root": baixo})())
    antes_xy = j.menu_colunas[0][3]
    j.menu_janela.update()                    # como ao passar o mouse: o principal ja esta na tela
    j.menu_abrir(0, acha(j.menu_raiz, "Aquário", "Aquarium"))
    j.menu_abrir(1, acha(j.menu_colunas[1][0], "Efeitos", "Effects"))
    efeitos = j.menu_colunas[2][0]
    i = acha(efeitos, "Bolhas", "Bubbles")
    antes = efeitos.itens[i][1]
    j.menu_clicou(2, i)
    if j.menu_janela is None or len(j.menu_colunas) != 3:
        falhas.append("menu fechou depois do clique")
        return antes
    j.menu_janela.update()
    depois_xy = j.menu_colunas[0][3]
    if antes_xy != depois_xy:
        falhas.append("menu principal mudou de lugar: %s -> %s" % (antes_xy, depois_xy))
    return antes, j.menu_colunas[2][0].itens[i][1], antes_xy, depois_xy, [c[3] for c in j.menu_colunas]


def foto_menu():
    if j.menu_janela is None:
        return falhas.append("menu sumiu sozinho")
    caixas = [(q.winfo_rootx(), q.winfo_rooty(), q.winfo_width(), q.winfo_height()) for q in j.menu_janelas]
    for real, col in zip(caixas, j.menu_colunas):
        if real[:2] != col[3][:2]:
            falhas.append("submenu fora do lugar: %s em vez de %s" % (real[:2], col[3][:2]))
    x, y = min(c[0] for c in caixas), min(c[1] for c in caixas)
    w = max(c[0] + c[2] for c in caixas) - x
    h = max(c[1] + c[3] for c in caixas) - y
    (SAIDA / "menu.png").write_bytes(aq.fazer_png(w, h, aq.capturar_tela(x, y, w, h)))
    j.fechar_menu()
    return x, y, w, h, j.menu_janela is None


def letras():
    """Com letras nitidas, um texto preto sobre branco so pode ter as duas cores."""
    t = j.tk.Toplevel(j.raiz)
    t.overrideredirect(True)
    t.attributes("-topmost", True)
    t.geometry("260x60+300+40")
    c = j.tk.Canvas(t, bg="#ffffff", highlightthickness=0, bd=0)
    c.pack(fill="both", expand=True)
    c.create_text(10, 30, text="><(((°> ~", fill="#000000", font=(j.familia, -30, "bold"), anchor="w")
    t.update()
    t.after(200)
    t.update()
    dados = aq.capturar_tela(t.winfo_rootx(), t.winfo_rooty(), 260, 60)
    cores = {dados[i:i + 3] for i in range(0, len(dados), 4)}
    t.destroy()
    if j.nitidas and len(cores) > 3:
        falhas.append("letras ainda suavizadas: %d cores" % len(cores))
    return j.nitidas, len(cores)


def painel():
    """As tres vistas do painel, o clique nos botoes dele e o tamanho com Ctrl + roda."""
    j.mouse_dentro = (True, True, False)
    vistas = []
    for v in ("aquario", "lista", "peixe"):
        j.ir_vista(v, j.aq.peixes[0] if v == "peixe" else None)
        j.info()                          # o mouse do CI nao esta no aquario: desenha direto
        j.pui.fim()
        j.raiz.update()
        vistas.append((v, j.plinhas, len(j.zonas)))
    j.ir_vista("aquario")
    j.info()
    x0, x1, y, _ = j.zonas[0]
    ev = type("E", (), {"x": (x0 + 1) * j.pui.cw, "y": y * j.pui.ch, "delta": 120})()
    j.mouse_dentro = (True, True, False)
    j.clicar_painel(ev)
    if j.vista != "lista":
        falhas.append("o botao [Peixes] nao abriu a lista")
    antes = j.pui.px
    j.ajustar_tamanho_painel(ev)
    if j.aq.config["painel_tam"] <= 1.0:
        falhas.append("Ctrl + roda nao mudou o tamanho do painel")
    j.mudar("painel_tam", 1.0)
    return vistas, antes, j.pui.px


def compra():
    """A janelinha de escolher o peixe: abre, mostra a previa e compra."""
    j.aq.moedas = 500
    antes = len(j.aq.peixes)
    jan = j.escolher_peixe("comum")
    jan.update()
    pilha, botao = [jan], None
    while pilha:
        w = pilha.pop()
        pilha += w.winfo_children()
        if w.winfo_class() == "Label" and "$" in str(w.cget("text")):
            botao = w
    x, y, larg, alt = jan.winfo_rootx(), jan.winfo_rooty(), jan.winfo_width(), jan.winfo_height()
    (SAIDA / "compra.png").write_bytes(aq.fazer_png(larg, alt, aq.capturar_tela(x, y, larg, alt)))
    botao.event_generate("<Button-1>")
    j.raiz.update()
    if len(j.aq.peixes) != antes + 1:
        falhas.append("a janelinha nao comprou o peixe")
    return antes, len(j.aq.peixes)


def sobre():
    """A janela Sobre: autor e licenca aparecem; Esc fecha."""
    jan = j.sobre()
    jan.lift()
    for _ in range(5):                        # da tempo para a janela aparecer antes da foto
        jan.update()
        time.sleep(.1)
    textos, pilha = [], [jan]
    while pilha:
        w = pilha.pop()
        pilha += w.winfo_children()
        if w.winfo_class() == "Label":
            textos.append(str(w.cget("text")))
    x, y, larg, alt = jan.winfo_rootx(), jan.winfo_rooty(), jan.winfo_width(), jan.winfo_height()
    (SAIDA / "sobre.png").write_bytes(aq.fazer_png(larg, alt, aq.capturar_tela(x, y, larg, alt)))
    if not any(aq.AUTOR in t for t in textos) or not any("PolyForm" in t for t in textos):
        falhas.append("sobre sem autor ou licenca")
    jan.event_generate("<Escape>")
    j.raiz.update()
    return len(textos)


def album():
    """O album abre com as fotos e GIFs ja tirados, e as setas trocam a imagem."""
    fotos = j.album()
    if not fotos:
        return "sem fotos"
    ini = time.perf_counter()
    jan = j.ver_album()
    resultado["album_abriu_ms"] = round((time.perf_counter() - ini) * 1000)
    jan.lift()
    for _ in range(5):
        jan.update()
        time.sleep(.1)
    x, y, larg, alt = jan.winfo_rootx(), jan.winfo_rooty(), jan.winfo_width(), jan.winfo_height()
    (SAIDA / "album.png").write_bytes(aq.fazer_png(larg, alt, aq.capturar_tela(x, y, larg, alt)))
    jan.event_generate("<Left>")
    jan.update()
    jan.event_generate("<Escape>")
    j.raiz.update()
    return len(fotos)


def cartao():
    """O cartao do peixe abre com nome, momentos e o desenho."""
    p = j.aq.peixes[0]
    j.aq.lembrar(p, "teste: momento marcante")
    jan = j.cartao(p)
    jan.lift()
    for _ in range(5):
        jan.update()
        time.sleep(.1)
    x, y, larg, alt = jan.winfo_rootx(), jan.winfo_rooty(), jan.winfo_width(), jan.winfo_height()
    (SAIDA / "cartao.png").write_bytes(aq.fazer_png(larg, alt, aq.capturar_tela(x, y, larg, alt)))
    jan.event_generate("<Escape>")
    j.raiz.update()
    return p.nome


def terminar():
    quadros = list(Path(aq.pasta_imagens()).glob("*.gif"))
    resultado["gif_salvo"] = [q.stat().st_size for q in quadros]
    if not quadros:
        falhas.append("gif_salvo")
    log = aq.PASTA / "erro.log"
    resultado["erro_log"] = log.read_text("utf-8")[-1500:] if log.exists() else ""
    if resultado["erro_log"]:
        falhas.append("erro_log")
    lento = aq.PASTA / "lentidao.log"
    resultado["chave"] = (j.chave, j.transparente)
    resultado["lentidao"] = lento.read_text("utf-8")[-1500:] if lento.exists() else ""
    resultado["falhas"] = falhas
    (SAIDA / "resultado.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False), "utf-8")
    j.sair()
    import base64                             # as imagens vao no registro, em base64
    for nome in ("janela", "menu", "compra", "sobre", "album", "cartao"):
        foto = SAIDA / (nome + ".png")
        if foto.exists():
            print("FOTO-%s-INICIO" % nome + base64.b64encode(foto.read_bytes()).decode() + "FOTO-FIM")


j.raiz.after(2500, testar)
j.raiz.after(7000, lambda: medir("menu", menu))
j.raiz.after(7800, lambda: medir("foto_menu", foto_menu))
j.raiz.after(8400, lambda: medir("letras", letras))
j.raiz.after(8700, lambda: medir("painel", painel))
j.raiz.after(8850, lambda: medir("compra", compra))
j.raiz.after(8950, lambda: medir("sobre", sobre))
j.raiz.after(9700, lambda: medir("album", album))
j.raiz.after(11500, lambda: medir("cartao", cartao))
j.raiz.after(14000, terminar)
j.raiz.mainloop()
print(json.dumps(resultado, indent=2, ensure_ascii=False))
sys.exit(1 if falhas else 0)
