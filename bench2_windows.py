import tkinter as tk, time, random
r = tk.Tk(); r.geometry("1000x280+0+300"); c = tk.Canvas(r, bg="#000000", highlightthickness=0); c.pack(fill="both", expand=True)
r.update()
f = ("Consolas", -15)
def teste(nome, itens, mexe):
    for _ in range(10): mexe(); r.update()
    t = 0
    for _ in range(60):
        mexe(); t0 = time.perf_counter(); r.update_idletasks(); t += time.perf_counter() - t0; r.update()
    print("%-40s pintura %.2f ms" % (nome, t / 60 * 1000), flush=True)
    c.delete("all")
# 1000 letras soltas
ids = [c.create_text(random.random()*1000, random.random()*280, text="(", fill="#33ff66", font=f) for _ in range(1000)]
teste("1000 letras soltas, 1 se mexe", ids, lambda: c.move(ids[0], random.choice((-1, 1)), 0))
ids = [c.create_text(random.random()*1000, random.random()*280, text="(", fill="#33ff66", font=f) for _ in range(1000)]
teste("1000 letras soltas, 2 nas pontas se mexem", ids, lambda: (c.move(ids[0], 0, 0), c.coords(ids[1], random.random()*1000, 10), c.coords(ids[2], random.random()*1000, 270)))
cores = ["#%02x%02x%02x" % (random.randrange(256), random.randrange(256), random.randrange(256)) for _ in range(20)]
ids = [c.create_text(random.random()*1000, random.random()*280, text="(", fill=random.choice(cores), font=f) for _ in range(1000)]
teste("1000 letras, 20 cores, tela toda", ids, lambda: (c.coords(ids[1], random.random()*1000, 10), c.coords(ids[2], random.random()*1000, 270)))
ids = [c.create_text(0, y*5, text="".join(random.choice("(){} ") for _ in range(110)), fill="#33ff66", font=f, anchor="w") for y in range(50)]
teste("50 linhas de 110 letras", ids, lambda: (c.coords(ids[1], 0, random.random()*5), c.coords(ids[-1], 0, 270)))
ids = [c.create_text(0, y*5, text="".join(random.choice("(){} ") for _ in range(110)), fill=random.choice(cores), font=f, anchor="w") for y in range(200)]
teste("200 linhas de 110 letras", ids, lambda: (c.coords(ids[1], 0, random.random()*5), c.coords(ids[-1], 0, 270)))
ids = [c.create_text(0, y*5, text="".join(random.choice("(){}          ") for _ in range(110)), fill=random.choice(cores), font=f, anchor="w") for y in range(200)]
teste("200 linhas esparsas de 110", ids, lambda: (c.coords(ids[1], 0, random.random()*5), c.coords(ids[-1], 0, 270)))
img = tk.PhotoImage(width=1000, height=280)
img.put("#203040", to=(0, 0, 1000, 280))
ids = [c.create_image(0, 0, image=img, anchor="nw")] + [c.create_text(10, 10, text="x", fill="#fff", font=f), c.create_text(990, 270, text="x", fill="#fff", font=f)]
teste("1 imagem 1000x280 + 2 letras", ids, lambda: (c.coords(ids[1], random.random()*1000, 10), c.coords(ids[2], random.random()*1000, 270)))
r.destroy()
