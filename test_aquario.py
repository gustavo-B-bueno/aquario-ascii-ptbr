"""Testes da simulação, sem abrir janela:  python -m unittest"""
import importlib.machinery
import importlib.util
import json
import math
import os
import random
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ["AQUARIO_PASTA"] = tempfile.mkdtemp(prefix="aquario-teste-")
_l = importlib.machinery.SourceFileLoader("aquario", str(Path(__file__).with_name("aquario.pyw")))
aq = importlib.util.module_from_spec(importlib.util.spec_from_loader("aquario", _l))
_l.exec_module(aq)


def tearDownModule():
    shutil.rmtree(os.environ["AQUARIO_PASTA"], ignore_errors=True)


class Base(unittest.TestCase):
    def setUp(self):
        sem_rede = mock.patch.object(aq.Clima, "manter", lambda *a: None)   # testes nunca usam a internet
        sem_rede.start()
        self.addCleanup(sem_rede.stop)
        # os testes nao dependem da hora em que rodam: sempre de dia, ninguem com sono
        # (os testes de sono e de noite trocam isso por conta propria)
        for alvo, valor in ((aq, ("HORA_DORMIR", 25)), (aq, ("HORA_ACORDAR", 0))):
            trava = mock.patch.object(alvo, *valor)
            trava.start()
            self.addCleanup(trava.stop)
        random.seed(1)
        shutil.rmtree(aq.PASTA, ignore_errors=True)
        self.a = aq.Aquario()
        self.a.diario["dia"] = self.a.hoje()  # a visita diaria nao entra nas contas dos outros testes

    def rodar(self, segundos):
        for _ in range(int(segundos * 30)):
            self.a.passo(1 / 30)

    def adultos(self, n=2):
        self.a.peixes = [aq.Peixe({"nome": "P%d" % i, "matiz": .1 * i, "corpo": "(", "xp": 300,
                                   "saciedade": 90, "humor": 90}) for i in range(n)]


class Save(Base):
    def test_ida_e_volta(self):
        self.a.moedas = 500
        self.a.comprar_tema("natal")
        self.a.comprar_enfeite("bau")
        self.a.comprar_peixe()
        self.a.config["comida_auto"] = ["08:00"]
        self.a.salvar()
        b = aq.Aquario()
        self.assertEqual(b.moedas, 500 - 40 - 35 - 30)
        self.assertEqual(b.config, self.a.config)
        self.assertEqual(b.enfeites, self.a.enfeites)
        self.assertEqual([p.nome for p in b.peixes], [p.nome for p in self.a.peixes])

    def test_save_da_versao_1(self):
        aq.gravar({"versao": 1, "visto": time.time(), "config": {"escala": 1.4, "topo": False},
                   "peixes": [{"nome": "Bolha", "matiz": .08, "corpo": "(", "xp": 545}]})
        b = aq.Aquario()
        self.assertEqual((b.peixes[0].nome, b.peixes[0].xp, b.config["escala"]), ("Bolha", 545, 1.4))
        self.assertEqual(b.moedas, aq.MOEDAS_INICIAIS)

    def test_valores_estranhos_nao_quebram(self):
        aq.gravar({"visto": "x", "peixes": [None, {"matiz": "azul", "corpo": 3}],
                   "config": {"tema": ["a"] and "nada", "comida_auto": ["25:00", 7, None], "cidade": {"nome": 1},
                              "pos_relogio": "z", "pos": [1.5, 2]},
                   "estado": {"moedas": -5, "enfeites": {"bau": None, "ufo": {}}, "ovo": 3, "vistos": [[]],
                              "contas": [], "temas": 9}})
        self.a = aq.Aquario()
        self.assertEqual(self.a.config["tema"], "recife")
        self.assertEqual(self.a.config["comida_auto"], ["07:00"])
        self.rodar(2)

    def test_corrompido_usa_copia(self):
        self.a.moedas = 77
        self.a.salvar()
        self.a.salvar()
        (aq.PASTA / "save.json").write_text("{quebrado")
        self.assertEqual(aq.Aquario().moedas, 77)


class Cuidados(Base):
    def test_fome_e_sujeira_com_programa_fechado(self):
        self.a.peixes[0].saciedade = 80
        self.a.salvar()
        d = json.loads((aq.PASTA / "save.json").read_text("utf-8"))
        d["visto"] -= 4 * 3600
        aq.gravar(d)
        b = aq.Aquario()
        self.assertAlmostEqual(b.peixes[0].saciedade, 30, delta=.5)
        self.assertGreater(b.sujeira, 5)

    @mock.patch.object(aq, "CHANCE_TESOURO", 0)    # o tesouro e sorte: fora desta conta
    def test_limpar_e_podar(self):
        self.a.sujeira = self.a.mato = 80
        antes = self.a.moedas
        self.a.limpar()
        self.a.podar()
        self.rodar(3)
        self.assertLess(self.a.sujeira + self.a.mato, 1)
        self.assertEqual(self.a.moedas, antes + 6)
        self.a.limpar()
        self.assertIsNone(self.a.esponja)     # limpar agua limpa nao rende moedas

    def test_refeicao_vencida(self):
        self.a.config["comida_auto"] = ["12:00"]
        meio_dia = time.mktime((2026, 12, 8, 12, 0, 0, 0, 0, -1))
        v = self.a._refeicao_vencida
        self.assertTrue(v(meio_dia - 1, meio_dia))
        self.assertFalse(v(meio_dia, meio_dia + 1))
        self.assertTrue(v(meio_dia - 60, meio_dia + 15 * 3600))   # passou fechado ate o dia seguinte
        self.assertFalse(v(meio_dia + 60, meio_dia + 15 * 3600))

    def test_horarios(self):
        for texto, certo in (("8", "08:00"), ("8h30", "08:30"), ("22h", "22:00"), ("23:59", "23:59"),
                             ("24:00", None), ("oi", None), ("", None), ("1:2:3", None)):
            self.assertEqual(aq.ler_horario(texto), certo, texto)


class Progresso(Base):
    def test_foco_paga_uma_vez_e_vira_pausa(self):
        antes = self.a.moedas
        self.a.iniciar_foco(25)
        self.a._sessao()
        self.assertEqual(self.a.moedas, antes)
        self.a.sessao["fim"] = time.time() - 1
        self.a._sessao()
        self.a._sessao()
        self.assertEqual(self.a.moedas, antes + 25)
        self.assertEqual(self.a.sessao["tipo"], "pausa")
        self.assertTrue(self.a.sino)

    def test_sem_moedas_nao_compra(self):
        self.a.moedas = 5
        self.assertIsNone(self.a.comprar_peixe())
        self.assertFalse(self.a.comprar_tema("natal"))
        self.assertFalse(self.a.comprar_enfeite("bau"))
        self.assertEqual((self.a.moedas, len(self.a.peixes)), (5, 1))

    def test_conquista_so_conta_uma_vez(self):
        self.a.contas["flocos"] = 1
        self.a._a_cada_segundo()
        m = self.a.moedas
        self.a._a_cada_segundo()
        self.assertEqual((self.a.conquistas, self.a.moedas), (["refeicao"], m))

    def test_filhote_herda_dos_pais(self):
        self.adultos()
        self.a.formar_casal()
        self.assertIsNotNone(self.a.ovo)
        self.a.salvar()
        b = aq.Aquario()
        b.ovo["nasce"] = 0
        b._a_cada_segundo()
        f = b.peixes[-1]
        self.assertEqual((len(b.peixes), f.fase, f.corpo), (3, 0, "("))
        self.assertIn(" e ", f.pais)
        self.assertLess(min(f.matiz, 1 - f.matiz), .25)
        self.assertIn("familia", b.conquistas)

    def test_casal_exige_vaga(self):
        self.adultos(aq.MAX_PEIXES)
        self.assertIsNone(self.a.casal())


class Vida(Base):
    def dormir_todos(self):
        self.adultos(3)
        self.a.ocioso = 999                   # dono longe do PC
        for p in self.a.peixes:
            p.saciedade = 100
        self.rodar(3)
        self.assertTrue(all(p.dormindo for p in self.a.peixes))

    @mock.patch.object(aq, "HORA_DORMIR", 25)     # o teste nao pode depender da hora (de noite dormem)
    @mock.patch.object(aq, "HORA_ACORDAR", 0)
    def test_passar_o_mouse_nao_acorda(self):
        self.dormir_todos()
        self.a.cursor = (self.a.peixes[0].x, self.a.peixes[0].y)
        self.a.ocioso = 0                     # mexeu o mouse
        self.rodar(10)
        self.assertTrue(all(p.dormindo for p in self.a.peixes))
        self.a.cursor = None
        self.rodar(160)                       # mas usando o PC por um tempo, acordam aos poucos
        self.assertFalse(any(p.dormindo for p in self.a.peixes))

    def test_amizade_territorio_e_filhote(self):
        self.adultos(3)
        a, b, c = self.a.peixes
        for p in self.a.peixes:
            p.saciedade, p.jeito = 100, "curioso"
        self.a.ocioso = 0
        for _ in range(200):                  # a e b passam 200 s lado a lado
            a.x, a.y, b.x, b.y, c.x = 20, 8, 22, 8, aq.LARGURA - 3
            self.a.relacoes()
        self.assertIs(self.a.melhor_amigo(a), b)
        self.assertIsNone(self.a.melhor_amigo(c))
        self.a.carinho(a)                     # ciume: b vem junto
        self.assertIsNotNone(b.ciume)
        self.a.enfeites["castelo"] = {"x": .5, "visivel": True}
        self.a.territorios = {"castelo": c.id}
        ex = self.a.x_enfeite("castelo")
        c.x, c.y, a.x, a.y, b.x = ex + 6, aq.CHAO - 3, ex, aq.CHAO - 2, 1
        self.a.relacoes()
        self.assertEqual(c.persegue[0], a.id)
        self.assertTrue(any(e[2] == ">:(" for e in self.a.efeitos))
        filho = aq.Peixe({"xp": 0, "pais_id": [a.id, b.id]})
        self.a.peixes.append(filho)
        filho.segue_pais = self.a.t + 10
        alvo = self.a.social(filho, filho.meio())
        self.assertIsNotNone(alvo)
        self.assertEqual(aq.Peixe(filho.dados()).pais_id, [a.id, b.id])
        self.assertIn(b.id, aq.Peixe(a.dados()).amigos)
        self.rodar(20)                        # tudo junto rodando sem erro

    @mock.patch.object(aq, "HORA_DORMIR", 25)     # de noite eles ignoram o mouse
    @mock.patch.object(aq, "HORA_ACORDAR", 0)
    @mock.patch.object(aq.Aquario, "luz", lambda self, *a: 1.0)   # dia claro: sem plancton nem farol
    def test_mouse_e_confianca(self):
        self.adultos(3)
        manso, medio, arisco = self.a.peixes
        manso.confianca, medio.confianca, arisco.confianca = 90, 50, 10
        for p in self.a.peixes:
            p.saciedade, p.humor, p.jeito = 100, 90, "guloso"
            p.x, p.y = 30, 8
        self.a.cursor = (34, 8)
        self.rodar(2)                         # mouse parado: o manso fica mais perto que o medio

        def raio(p):                          # o maior afastamento do lugar escolhido em volta do mouse
            t0, r = self.a.t, 0
            for k in range(40):
                self.a.t = t0 + k * .4
                alvo = self.a.com_mouse(p, p.meio())
                r = max(r, abs(alvo[0][0] - 34)) if alvo else 99
            self.a.t = t0
            return r
        self.assertLess(raio(manso), raio(medio))
        self.assertGreater(abs(arisco.x - 34), abs(manso.x - 34))
        x = 34                                # sacode: todos se espalham e confiam menos
        for k in range(20):
            x += 6 if k % 2 else -6
            self.a.cursor = (x, 8)
            self.a.passo(1 / 30)
        self.assertGreater(self.a.espanto, self.a.t)
        self.assertLess(manso.confianca, 90)
        self.assertTrue(any(e[2] == "!!" for e in self.a.efeitos))
        antes = arisco.confianca
        self.a.carinho(arisco)
        self.assertGreater(arisco.confianca, antes)
        self.assertEqual(aq.Peixe(arisco.dados()).confianca, arisco.confianca)

    def test_rotina(self):
        self.assertEqual(self.a.horarios_comida(), [])
        self.a.refeicoes = [[12 * 60 + 30, .3, 100], [12 * 60 + 35, .3, 101], [12 * 60 + 25, .4, 102],
                            [19 * 60, .7, 101]]
        self.assertEqual(self.a.horarios_comida(), [12 * 60 + 30])   # 3 dias na mesma meia hora
        falso = time.struct_time((2026, 12, 16, 12, 24, 0, 2, 350, 0))
        with mock.patch.object(aq.time, "localtime", return_value=falso):
            x = self.a.esperando_comida()      # 6 min antes: esperam no lugar de sempre
            self.assertAlmostEqual(x / aq.LARGURA, (.3 + .3 + .4) / 3, places=3)
            self.a.comida.append({"x": 1})
            self.assertIsNone(self.a.esperando_comida())
            self.a.comida.clear()
        self.a.refeicoes = []                 # alimentar a mao entra na memoria (uma vez por refeicao)
        self.a.alimentar(10)
        self.a.alimentar(12)
        self.assertEqual(len(self.a.refeicoes), 1)
        self.a.alimentar(manual=False)
        self.assertEqual(len(self.a.refeicoes), 1)
        self.a.comida.clear()
        self.adultos(1)                       # cochilo: acorda sozinho, mesmo com o dono ativo
        p = self.a.peixes[0]
        p.sono, p.soneca, self.a.ocioso = .01, self.a.t + 2, 0
        self.rodar(1)
        self.assertTrue(p.dormindo)
        self.rodar(4)
        self.assertFalse(p.dormindo)

    def test_etapa_a(self):
        a = self.a
        p = aq.Peixe({"nome": "Vovo", "prefere": "camarao", "nasceu": time.time() - 100 * 86400})
        self.assertAlmostEqual(p.velhice(), 100 / 60 - 1, places=2)     # idoso
        self.assertEqual(aq.Peixe(p.dados()).prefere, "camarao")
        self.assertEqual(aq.Peixe({"nome": "Novo"}).velhice(), 0)
        with mock.patch.object(aq, "CHANCE_TESOURO", 1):               # tesouro ao limpar
            a.sujeira, antes = 50, a.moedas
            a.limpar()
            self.rodar(4)
            self.assertEqual(sum(a.tesouros.values()), 1)
            self.assertGreater(a.moedas, antes + 3)
        a.salvar()
        self.assertEqual(aq.Aquario().tesouros, a.tesouros)
        self.assertIn("migracao", aq.VISITANTES)

    @mock.patch.object(aq, "HORA_DORMIR", 25)
    @mock.patch.object(aq, "HORA_ACORDAR", 0)
    def test_estruturas_bolhas_farol_plancton_corrida(self):
        a = self.a
        a.ocioso, a.moedas = 0, 500
        a.peixes = [aq.Peixe({"especie": e, "xp": 300, "saciedade": 99, "humor": 80, "jeito": "brincalhao"})
                    for e in ("comum", "espada", "palhaco")]
        self.assertFalse(a.comprar_brinquedo("roda"))         # a roda precisa da pedra
        self.assertTrue(a.comprar_enfeite("pedra"))
        self.assertTrue(a.comprar_brinquedo("roda"))
        self.assertIsNotNone(a.roda())
        a.peixes[0].corrente = [0, a.t + 60]
        for _ in range(30 * 20):
            a.passo(1 / 30)
        self.assertGreaterEqual(a.contas["correntes"], 1)      # subiu na coluna de bolhas
        a.soltar_plancton()
        n = len(a.plancton)
        for _ in range(30 * 30):
            a.passo(1 / 30)
        self.assertLess(len(a.plancton), n)                     # cacaram o plancton
        self.assertEqual(a.plancton_dia, a.hoje())
        self.assertTrue(a.comprar_brinquedo("pista"))
        moedas = a.moedas
        alvo = a.peixes[0]
        self.assertTrue(a.iniciar_corrida(alvo.id))
        self.assertEqual(a.moedas, moedas - aq.APOSTA)
        for _ in range(30 * 60):
            a.passo(1 / 30)
            if not a.corrida:
                break
        self.assertIsNone(a.corrida)
        self.assertEqual(a.contas["corridas"], 1)
        venceu = max(a.peixes, key=lambda q: q.coroa)
        self.assertEqual(a.contas["apostas"], 1 if venceu is alvo else 0)
        # cancelada (o peixe foi solto): a aposta volta
        a.moedas = 100
        self.assertTrue(a.iniciar_corrida(a.peixes[1].id))
        a.peixes.pop(1)
        a.passo(1 / 30)
        self.assertIsNone(a.corrida)
        self.assertEqual(a.moedas, 100)

    def test_tunel_ostra_sino_comedouro_moradores_plantas(self):
        a = self.a
        a.ocioso, a.moedas = 0, 1000
        a.peixes = [aq.Peixe({"especie": "comum", "xp": 300, "saciedade": 99, "humor": 80, "jeito": "timido"})]
        p = a.peixes[0]
        for k in ("tunel", "ostra", "sino"):
            self.assertTrue(a.comprar_enfeite(k))
        a.enfeites["tunel"]["x"], a.enfeites["ostra"]["x"], a.enfeites["sino"]["x"] = .2, .6, .9
        p.tunel = [1, 0, a.t + 60]
        p.x = a.x_enfeite("tunel") - 15
        dentro = False
        for _ in range(30 * 30):
            a.passo(1 / 30)
            dentro = dentro or a.no_tunel(p)
        self.assertTrue(dentro)
        self.assertGreaterEqual(a.contas["tuneis"], 1)
        a.t += 45 - a.t % 45 + 34                 # ostra aberta, com perola
        a.perola = True
        self.assertTrue(a.ostra_aberta())
        self.assertTrue(a.pegar_perola(a.x_enfeite("ostra"), aq.CHAO - 1.2))
        self.assertEqual(a.tesouros["perola"], 1)
        a.badalar()
        self.assertEqual(a.contas["badaladas"], 1)
        self.assertTrue(a.comprar_brinquedo("comedouro"))
        a.comida = []
        a.alimentar(manual=False)
        self.assertTrue(all(abs(c["x"] - a.x_comedouro()) <= 2.6 for c in a.comida))
        self.assertTrue(a.comprar_brinquedo("caracol"))
        a.sujeira = 10
        a._estruturas_por_segundo()
        self.assertLess(a.sujeira, 10)
        self.assertTrue(a.comprar_semente())
        self.assertTrue(a.plantar(20))
        a.plantas[0]["plantou"] -= 5 * 86400
        self.assertEqual(a.crescimento(a.plantas[0]), 1)
        a.salvar()
        b = aq.Aquario()
        self.assertEqual(len(b.plantas), 1)

    def test_datas_aniversarios_pascoa_tema_claro(self):
        a = self.a
        dia = 86400
        agora = time.mktime((2027, 3, 15, 12, 0, 0, 0, 0, -1))
        f = aq.Aquario.completa_hoje
        self.assertEqual(f(time.mktime((2027, 2, 15, 9, 0, 0, 0, 0, -1)), agora), 1)     # 1 mes
        self.assertEqual(f(time.mktime((2026, 7, 15, 9, 0, 0, 0, 0, -1)), agora), 8)
        self.assertEqual(f(time.mktime((2025, 7, 15, 9, 0, 0, 0, 0, -1)), agora), 0)     # 20 meses: so todo ano
        self.assertEqual(f(time.mktime((2025, 3, 15, 9, 0, 0, 0, 0, -1)), agora), 24)
        self.assertEqual(f(time.mktime((2027, 1, 31, 9, 0, 0, 0, 0, -1)),
                           time.mktime((2027, 2, 28, 12, 0, 0, 0, 0, -1))), 1)            # dia 31 vira o ultimo do mes
        self.assertEqual(f(agora - 3 * dia, agora), 0)
        p = a.peixes[0]
        p.nasceu = time.time() - 400 * dia
        hoje = time.localtime()
        p.nasceu = time.mktime((hoje.tm_year - 1, hoje.tm_mon, min(hoje.tm_mday, 28), 10, 0, 0, 0, 0, -1))
        if hoje.tm_mday <= 28:
            a.noite = False
            a._aniversarios()
            self.assertIsNotNone(a.bolo)
            self.assertEqual(p.festa, a.hoje())
            a.bolo = None
            a._aniversarios()
            self.assertIsNone(a.bolo)                 # so uma festa por dia
        self.assertTrue(a.resumo())
        with mock.patch.object(aq.Aquario, "pascoa_agora", return_value=True):
            lugares = a.lugares_ovinhos()
            for ox, _ in lugares:
                self.assertTrue(a.pegar_ovinho(ox, aq.CHAO - .45))
            self.assertEqual(a.contas["ovinhos"], 5)
            self.assertFalse(a.pegar_ovinho(lugares[0][0], aq.CHAO - .45))
        self.assertIn("claro", a.temas)
        aq.usar_tema("claro")
        try:                                      # o que era claro vira escuro
            self.assertLess(sum(int(aq.cor(.5, .5, .9)[i:i + 2], 16) for i in (1, 3, 5)),
                            sum(int(aq.cor(.5, .5, .2)[i:i + 2], 16) for i in (1, 3, 5)))
        finally:
            aq.usar_tema("recife")

    def test_truques_e_momentos(self):
        a = self.a
        a.ocioso = 0
        a.peixes = [aq.Peixe({"especie": "comum", "xp": 300, "saciedade": 99, "humor": 90, "confianca": 80}),
                    aq.Peixe({"especie": "comum", "xp": 300, "saciedade": 99, "humor": 90, "confianca": 20})]
        manso, arisco = a.peixes
        manso.x, manso.y = aq.LARGURA / 2, aq.CHAO / 2
        arisco.x, arisco.y = 3, aq.CHAO - 2
        self.assertFalse(a.truque(arisco, "salto"))           # arisco nao aprende
        for vez in range(aq.VEZES_TRUQUE):
            cx, cy = manso.x, manso.y                          # desenha um circulo em volta do peixe
            for k in range(40):
                ang = k / 40 * 2 * math.pi * 1.1
                a.cursor = (cx + math.cos(ang) * 6, cy + math.sin(ang) * 3)
                a.passo(1 / 30)
            a._ver_truques()
            self.assertIsNotNone(manso.truque, vez)
            y0, menor = manso.y, manso.y
            for _ in range(60):
                a.passo(1 / 30)
                menor = min(menor, manso.y)
            self.assertIsNone(manso.truque)
            self.assertLess(menor, y0 - 1)                    # subiu no looping
            a.cursor = None
            a.passo(1 / 30)
        self.assertEqual(manso.truques["volta"], aq.VEZES_TRUQUE)
        self.assertTrue(any("aprendeu" in m[1] for m in manso.momentos))
        self.assertTrue(a.truque(manso, "salto"))
        self.assertEqual(manso.truques["salto"], 1)
        # um vai e volta rapido e horizontal continua sendo sacudida, nao circulo
        a.cursor = (10, 5)
        for k in range(20):
            a.cursor = (10 + (6 if k % 2 else -6), 5)
            a.passo(1 / 30)
        self.assertGreater(a.espanto, a.t)
        a.salvar()
        b = aq.Aquario()
        q = next(x for x in b.peixes if x.id == manso.id)
        self.assertEqual(q.truques.get("volta"), aq.VEZES_TRUQUE)
        self.assertEqual(len(q.momentos), len(manso.momentos))

    def test_paleta_plesiossauro_e_sementes(self):
        a = self.a
        a.moedas, a.ocioso = 500, 0
        arte = aq.arte_peixe("plesio", "(", 3, False, 0)
        self.assertEqual(len(arte), 3)
        self.assertEqual(len({len(x) for x in arte}), 1)          # todas as linhas da mesma largura
        self.assertIn("°", arte[0])                               # a cabeca fica na ponta do pescoco
        self.assertNotEqual(arte[2], aq.arte_peixe("plesio", "(", 3, False, 1)[2])   # as nadadeiras remam
        p = a.comprar_peixe("comum", .3, None, "Tinta", "pastel", .8)
        self.assertEqual((p.tom, p.matiz2), ("pastel", .8))
        h0, s0, l0 = p.cor_de(0)
        h1, _, _ = p.cor_de(1)
        self.assertEqual((round(h0, 3), s0, l0), (.3, .55, .76))
        self.assertAlmostEqual(h1 % 1, .8)                        # degrade ate a cor da cauda
        d = aq.ler_codigo_peixe(aq.codigo_peixe(p))
        self.assertEqual((d["tom"], d["matiz2"]), ("pastel", .8))
        q = a.comprar_peixe("comum", .1, None, "Ouro", "dourado")
        self.assertEqual(q.cor_de(0)[1:], aq.CORES_ESPECIAIS["dourado"][2:])
        self.assertEqual(aq.Peixe({"tom": "xadrez"}).tom, "vivo")  # tom desconhecido volta ao vivo
        a.salvar()
        b = aq.Aquario()
        t = next(x for x in b.peixes if x.nome == "Tinta")
        self.assertEqual((t.tom, t.matiz2), ("pastel", .8))
        # sementes: cai ate a areia antes de brotar, e da para achar e arrancar a planta
        self.assertTrue(a.plantar(20, 4))
        pl = a.plantas[-1]
        self.assertEqual(a.altura_planta(pl), 0)                  # ainda afundando
        pl["plantou"] -= 10
        self.assertEqual(a.altura_planta(pl), 1)
        self.assertIs(a.planta_em(a.x_planta(pl), aq.CHAO - .5), pl)
        pl["plantou"] -= 5 * 86400
        self.assertGreater(a.altura_planta(pl), 2)
        a.arrancar_planta(pl)
        self.assertNotIn(pl, a.plantas)

    def test_coberto_igual_ao_calculo_direto(self):
        a = self.a
        for k in aq.ENFEITES:
            a.enfeites[k] = {"x": random.random(), "visivel": True}
        a.visita = None
        a._recortar()

        def direto(x, y):
            for x0, y0, _, linhas in a.silhuetas:
                j = math.floor(y - y0)
                if 0 <= j < len(linhas) and linhas[j][0] - .3 <= x - x0 <= linhas[j][1] + .3:
                    return True
            return False
        pontos = [(random.uniform(0, aq.LARGURA), random.uniform(0, aq.CHAO + 1)) for _ in range(5000)]
        self.assertTrue(any(direto(*q) for q in pontos))
        for q in pontos:
            self.assertEqual(a.coberto(*q), direto(*q), q)

    def test_autostart_rapido(self):
        raiz = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, raiz, True)
        lento, rapido = raiz / "lento", raiz / "rapido"
        for p, dll in ((lento, "tcl9tk90.dll"), (rapido, "tk86t.dll")):
            (p / "DLLs").mkdir(parents=True)
            (p / "DLLs" / dll).touch()
            (p / "pythonw.exe").touch()
        cmd = '"%s" "%s"'
        novo = cmd % (rapido / "pythonw.exe", "C:/a/aquario.pyw")
        self.assertEqual(aq.autostart_rapido(cmd % (lento / "pythonw.exe", "C:/A/aquario.pyw"),
                                             rapido / "python.exe", "C:/a/aquario.pyw"), novo)
        self.assertIsNone(aq.autostart_rapido(novo, rapido / "python.exe", "C:/a/aquario.pyw"))   # ja e o rapido
        self.assertIsNone(aq.autostart_rapido(cmd % (lento / "pythonw.exe", "C:/outro/aquario.pyw"),
                                              rapido / "python.exe", "C:/a/aquario.pyw"))         # outra copia
        self.assertIsNone(aq.autostart_rapido('"C:/AquarioASCII.exe"', rapido / "python.exe", "C:/a/aquario.pyw"))

    def test_especies_novas(self):
        a = self.a
        a.ocioso = 0
        a.peixes = [aq.Peixe({"especie": e, "xp": 300, "saciedade": 95, "humor": 90})
                    for e in ("voador", "moreia", "celacanto", "tiktaalik", "nautilo", "plesio")]
        voador, moreia, cel, tik, nau, ples = a.peixes
        self.assertEqual(aq.Peixe({"especie": "axolote"}).confianca, 80)      # ja nasce manso
        a.enfeites["navio"] = {"x": .3, "visivel": True}
        voador.salto = a.t + 4
        altura_min = 99
        for _ in range(30 * 6):               # salta: a agua baixa e ele passa acima da superficie
            a.passo(1 / 30)
            if voador.voo:
                altura_min = min(altura_min, voador.y - (.5 + a.nivel))
        self.assertLess(altura_min, -.8)
        self.rodar(25)                        # a moreia vai para a toca no navio
        self.assertTrue(moreia.em_casa)
        cel.de_ponta = a.t + 5
        x = cel.x
        self.rodar(2)
        self.assertAlmostEqual(cel.x, x, delta=1.5)   # parado de cabeca para baixo
        self.assertIn("museu", [k for k, v in aq.CONQUISTAS.items() if v[3](a)])

    def test_comprar_escolhendo(self):
        a = self.a
        a.moedas = 200
        p = a.comprar_peixe("comum", .42, "{", "  Bolinha ")
        self.assertEqual((p.matiz, p.corpo, p.nome), (.42, "{", "Bolinha"))
        q = a.comprar_peixe("betta")          # surpresa: tudo sorteado
        self.assertEqual(q.especie, "betta")
        self.assertTrue(q.nome)

    def test_moedas_do_dia(self):
        a, d = self.a, self.a.diario
        a.peixes = [aq.Peixe({"nome": "A", "xp": 300, "humor": 90}), aq.Peixe({"nome": "B", "xp": 300, "humor": 30})]
        ontem = time.localtime(time.time() - 86400)     # (na virada do ano, ontem nao e hoje - 1)
        d["dia"], d["seq"] = ontem.tm_yday + 400 * ontem.tm_year, 3     # ontem tambem abriu: quarto dia seguido
        antes = a.moedas
        a.cuidar_do_dia()
        self.assertEqual(d["seq"], 4)
        self.assertEqual(a.moedas, antes + 10)  # 5 + 3 dias a mais
        self.assertEqual(len(d["missoes"]), 3)
        # missoes: forca tres conhecidas e cumpre
        d["missoes"] = [["carinho_todos", 0, False], ["passeio", 0, False], ["camarao", a.contas["camaroes"], False]]
        a.moedas = 100
        for p in a.peixes:
            a.carinho(p)
        a.marcar_feito("passeio")
        a.dar_camarao()
        a.cuidar_do_dia()
        self.assertTrue(all(m[2] for m in d["missoes"]) and d["bonus"])
        self.assertEqual(a.moedas, 100 - aq.PRECO_CAMARAO + 10 + 5 + 8 + aq.BONUS_MISSOES)
        # gorjeta: uma hora aberto, so o peixe feliz paga
        antes = a.moedas
        a.gorjeta(3600)
        self.assertEqual(a.moedas, antes + 1)
        # moeda afundando: clicar pega
        a.soltar_moeda(20, 5)
        antes = a.moedas
        self.assertTrue(a.pegar_moeda(20.5, 5.2))
        self.assertEqual(a.moedas, antes + 3)
        a.salvar()
        self.assertEqual(aq.Aquario().diario["seq"], 4)   # tudo isso fica salvo

    def test_clique_acorda_quem_esta_perto(self):
        self.dormir_todos()
        perto, longe = self.a.peixes[0], self.a.peixes[1]
        perto.x, longe.x = 10, aq.LARGURA - 5
        self.a.susto(perto.x, perto.y)
        self.assertFalse(perto.dormindo)
        self.assertTrue(longe.dormindo)
        self.assertTrue(any(e[2] == "?" for e in self.a.efeitos))
        self.rodar(30)                        # e fica acordado mesmo com o dono longe
        self.assertFalse(perto.dormindo)

    def test_visitantes_passam_e_vao_embora(self):
        self.adultos(4)
        for tipo in aq.VISITANTES:
            self.a.chamar(tipo)
            for _ in range(60 * 30):
                self.a.passo(1 / 30)
                for p in self.a.peixes:
                    self.assertTrue(0 <= p.x <= aq.LARGURA and 0 < p.y < aq.CHAO)
                if not self.a.visita:
                    break
            self.assertIn(tipo, self.a.vistos)
        self.assertEqual(len(self.a.peixes), 4)

    def test_sorteio_respeita_hora_e_epoca(self):
        def sorteados(mes, noite):
            self.a.noite = noite
            with mock.patch.object(time, "localtime", return_value=time.struct_time((2026, mes, 1, 12, 0, 0, 0, 1, 0))):
                return {self.a.sortear_visita() for _ in range(3000)}
        especiais = {"lanterna", "treno", "fantasma"}
        self.assertEqual(sorteados(5, False), set(aq.VISITANTES) - especiais)
        self.assertEqual(sorteados(12, True), set(aq.VISITANTES) - {"fantasma"})
        self.assertIn("fantasma", sorteados(10, False))

    def test_garrafa_paga_uma_vez(self):
        self.a.chamar("garrafa")
        antes = self.a.moedas
        self.a.abrir_garrafa()
        self.a.abrir_garrafa()
        self.assertEqual(self.a.moedas, antes + 15)

    def test_todas_as_especies(self):
        for k in aq.ESPECIES:
            for n in range(9):
                for inflado in (False, True):
                    for q in (0, 1):
                        larguras = set(map(len, aq.arte_peixe(k, "(", n, inflado, q)))
                        self.assertEqual(len(larguras), 1, (k, n, inflado))
        self.a.peixes = [aq.Peixe({"especie": k, "xp": 300, "saciedade": 50}) for k in aq.ESPECIES]
        for _ in range(4):                    # 15 especies disputando: comida em varias rodadas
            self.a.alimentar(n=40)
            self.rodar(20)
        self.assertTrue(all(p.saciedade > 50 for p in self.a.peixes), [(p.especie, p.saciedade) for p in self.a.peixes])
        self.a.salvar()
        self.assertEqual([p.especie for p in aq.Aquario().peixes], list(aq.ESPECIES)[:aq.MAX_PEIXES])

    def test_boca_mastiga(self):
        p = aq.Peixe({"xp": 300, "saciedade": 50})
        self.a.peixes, p.x, p.y = [p], 20, 8
        self.a.comida = [{"x": 21, "y": 8, "f": 0, "vida": 40, "c": "o", "h": .1}]
        self.a._comer(p, p.meio())
        self.assertGreater(p.mastiga, 0)
        self.assertTrue(any(e[2] in ".:" for e in self.a.efeitos))      # migalhas
        class Tela:
            def __init__(s): s.ch = []
            def car(s, x, y, ch, *a): s.ch.append(ch)
        vistos = set()
        for _ in range(10):
            t = Tela()
            self.a._desenhar_peixe(t, p, 1)
            vistos.add(t.ch[-1])
            p.mastiga -= .11
        self.assertEqual(len(vistos), 2, vistos)
        self.assertIn("=", vistos)

    def test_baiacu_infla_e_cascudo_fica_no_fundo(self):
        self.a.peixes = [aq.Peixe({"especie": "baiacu"}), aq.Peixe({"especie": "cascudo"})]
        self.a.carinho(self.a.peixes[0])
        self.assertEqual(len(self.a.peixes[0].linhas()), 3)
        self.rodar(15)
        self.assertEqual(len(self.a.peixes[0].linhas()), 1)
        self.assertGreater(self.a.peixes[1].y, aq.CHAO - 2)

    def test_cardume_aproxima(self):
        self.adultos(6)
        self.a.juntos, self.a.prox_cardume = True, 99
        self.a.alvo_cardume = (aq.LARGURA / 2, 8)
        with mock.patch.object(time, "localtime", return_value=time.struct_time((2026, 1, 1, 12, 0, 0, 0, 1, 0))):
            self.rodar(12)
        ys = [p.y for p in self.a.peixes]
        self.assertLess(max(ys) - min(ys), 9)


class ReacoesTeste(Base):
    def test_susto_afasta_e_infla(self):
        p = aq.Peixe({"especie": "baiacu"})
        self.a.peixes, p.x, p.y, p.vx = [p], 20, 8, 0
        self.a.susto(17, 8)
        self.assertGreater(p.vx, 5)
        self.assertGreater(p.inflado, 0)
        self.rodar(2)
        self.assertEqual(self.a.ondas, [])

    def test_queda_de_internet_avisa_uma_vez(self):
        for estado in (False, False, True, True):
            self.a.sentir(online=estado)
        self.assertEqual([x[0] for x in self.a.avisos], ["A internet caiu", "A internet voltou!"])

    def test_cpu_aquece_e_ocioso_cochila(self):
        self.a.sentir(cpu=1.0, mem=.5, ocioso=600)
        with mock.patch.object(time, "localtime", return_value=time.struct_time((2026, 1, 1, 12, 0, 0, 0, 1, 0))):
            self.rodar(15)
        self.assertGreater(self.a.calor, .9)
        self.assertLess(self.a.ritmo, .1)
        self.assertTrue(self.a.peixes[0].dormindo)


class Novidades(Base):
    def test_corpo_segue_a_cabeca(self):
        p = aq.Peixe({"xp": 300})
        self.a.peixes = [p]
        for k in range(30):                   # sobe rapido: a cabeca vai na frente
            self.a.t += 1 / 30
            p.y = 10 - k * .2
            self.a._rastrear(p)
        self.assertGreater(self.a.altura_passada(p, .3), p.y + 1)
        self.assertEqual(self.a.altura_passada(p, 0), p.y)

    def test_camarao_rende_mais(self):
        p = aq.Peixe({"xp": 0, "saciedade": 10})
        self.a.peixes, p.x, p.y = [p], 20, 8
        self.assertTrue(self.a.dar_camarao())
        self.a.comida[-1].update(x=21, y=8)
        self.a._comer(p, p.meio())
        self.assertEqual(p.xp, aq.XP_POR_FLOCO * 6)
        self.assertTrue(any(e[2] == ":P" for e in self.a.efeitos))
        self.a.moedas = 0
        self.assertFalse(self.a.dar_camarao())

    def test_jeito_salvo_e_herdado(self):
        self.adultos()
        self.a.peixes[0].jeito = self.a.peixes[1].jeito = "timido"
        self.a.formar_casal()
        self.a.ovo["nasce"] = 0
        self.a._a_cada_segundo()
        self.assertEqual(self.a.peixes[-1].jeito, "timido")
        self.a.salvar()
        self.assertEqual({p.jeito for p in aq.Aquario().peixes}, {"timido"})

    def test_pega_pega_troca_quem_pega(self):
        self.adultos(3)
        self.a.prox_brinca = 0
        with mock.patch.object(time, "localtime", return_value=time.struct_time((2026, 1, 1, 12, 0, 0, 0, 1, 0))):
            self.a.passo(1 / 30)
            b = self.a.brincadeira
            self.assertIsNotNone(b)
            primeiro = b["pega"]
            for _ in range(30 * 8):
                self.a.passo(1 / 30)
                if self.a.brincadeira and self.a.brincadeira["pega"] is not primeiro:
                    break
        self.assertIsNot(self.a.brincadeira["pega"], primeiro)
        self.assertEqual(self.a.contas["pegas"], 1)

    def test_brinquedos(self):
        self.adultos(4)
        for p in self.a.peixes:
            p.jeito = "brincalhao"
        self.a.moedas = 100
        self.assertTrue(self.a.comprar_brinquedo("anel"))
        self.assertTrue(self.a.comprar_brinquedo("bola"))
        self.assertEqual(self.a.moedas, 60)
        x0 = self.a.bola["x"]
        with mock.patch.object(time, "localtime", return_value=time.struct_time((2026, 1, 1, 12, 0, 0, 0, 1, 0))):
            self.rodar(120)
        self.assertGreater(self.a.contas["aneis"], 0)
        self.assertNotAlmostEqual(self.a.bola["x"], x0, places=1)
        self.a.salvar()
        self.assertEqual(set(aq.Aquario().brinquedos), {"anel", "bola"})

    def test_curioso_olha_e_timido_foge(self):
        c, t = aq.Peixe({"jeito": "curioso"}), aq.Peixe({"jeito": "timido"})
        self.a.peixes = [c, t]
        for p in (c, t):
            p.x, p.y, p.vx, p.vy = 20, 8, 0, 0
        self.a.susto(26, 8)
        self.assertEqual(c.vx, 0)
        self.assertLess(t.vx, -5)
        with mock.patch.object(time, "localtime", return_value=time.struct_time((2026, 1, 1, 12, 0, 0, 0, 1, 0))):
            self.rodar(2)
        self.assertGreater(c.x, 21)
        self.assertEqual(c.lado, 1)

    def test_ambiente_e_opcoes(self):
        class Tela:
            n = 0
            def car(s, *a, **k): s.n += 1
            def txt(s, *a): s.n += 1
            def relogio(s, *a): pass
        quantos = {}
        for d in aq.DENSIDADES:
            self.a.config["algas"] = d
            quantos[d] = len(self.a.alguns_algas())
        self.assertEqual(quantos["nenhuma"], 0)
        self.assertLess(quantos["poucas"], quantos["medias"])
        self.assertLess(quantos["medias"], quantos["muitas"])
        for agua in aq.AGUAS:
            for chao in aq.CHAOS:
                for tipos in (["fita"], ["arbusto"], ["folha"], list(aq.TIPOS_ALGA)):
                    self.a.config.update(agua=agua, chao=chao, tipos_alga=tipos)
                    t = Tela()
                    self.a.desenhar(t)
                    self.assertGreater(t.n, 100)
        aq.gravar({"peixes": [{}], "config": {"fps": 45, "agua": "lava", "tipos_alga": ["x"], "efeitos": {"raios": 1}}})
        c = aq.Aquario().config
        self.assertEqual((c["fps"], c["agua"], c["tipos_alga"], c["efeitos"]["raios"]),
                         (30, "salgada", list(aq.TIPOS_ALGA), True))


class Atualizacao(Base):
    def setUp(self):
        super().setUp()
        self.pasta = Path(tempfile.mkdtemp())
        self.prog = self.pasta / "aquario.pyw"
        self.prog.write_text(Path(__file__).with_name("aquario.pyw").read_text("utf-8"), "utf-8")

    def tearDown(self):
        shutil.rmtree(self.pasta, ignore_errors=True)

    def versao(self, v):
        return self.prog.read_text("utf-8").replace('VERSAO = "%s"' % aq.VERSAO, 'VERSAO = "%s"' % v)

    def test_le_e_compara_versoes(self):
        self.assertEqual(aq.ler_versao('x\nVERSAO = "1.10.2"\n'), (1, 10, 2))
        self.assertIsNone(aq.ler_versao("nada aqui"))
        self.assertGreater((1, 10, 0), (1, 9, 9))

    def test_procura_sem_baixar_de_verdade(self):
        at = aq.Atualizador()
        commit = json.dumps([{"commit": {"message": "Peixes voadores\n\ndetalhes"}}])
        with mock.patch.object(aq.Atualizador, "_baixar", side_effect=[self.versao("99.0.0"), commit]):
            at._procurar()
        self.assertEqual(at.resposta[:2], ("nova", (99, 0, 0)))
        self.assertEqual(at.resposta[3], "Peixes voadores")
        with mock.patch.object(aq.Atualizador, "_baixar", return_value=self.versao(aq.VERSAO)):
            at._procurar()
        self.assertEqual(at.resposta, ("em_dia",))
        with mock.patch.object(aq.Atualizador, "_baixar", side_effect=OSError()):
            at._procurar()
        self.assertEqual(at.resposta[0], "erro")

    def test_instala_e_guarda_a_anterior(self):
        antigo = self.prog.read_text("utf-8")
        anterior = aq.instalar_codigo(self.versao("99.0.0"), self.prog)
        self.assertEqual(aq.ler_versao(self.prog.read_text("utf-8")), (99, 0, 0))
        self.assertEqual(anterior.read_text("utf-8"), antigo)
        self.assertEqual(sorted(x.name for x in self.pasta.iterdir()), ["aquario.pyw", "aquario.pyw.anterior"])

    def test_recusa_arquivo_ruim(self):
        antigo = self.prog.read_text("utf-8")
        for ruim in ("<html>erro 404</html>", self.versao("99.0.0") + "\ndef (:\n"):
            with self.assertRaises((ValueError, SyntaxError)):
                aq.instalar_codigo(ruim, self.prog)
        self.assertEqual(self.prog.read_text("utf-8"), antigo)
        self.assertEqual([x.name for x in self.pasta.iterdir()], ["aquario.pyw"])


class Colecao(Base):
    def test_codigo_de_peixe(self):
        p = aq.Peixe({"nome": "Marola", "especie": "baiacu", "jeito": "guloso"})
        c = aq.codigo_peixe(p)
        self.assertTrue(c.startswith("AQ1."))
        self.assertEqual(aq.ler_codigo_peixe(" %s\n" % c)["especie"], "baiacu")
        self.assertIsNone(aq.ler_codigo_peixe(c[:-2] + "zz"))
        self.assertIsNone(aq.ler_codigo_peixe("oi"))
        novo = self.a.receber_peixe(c)
        self.assertEqual((novo.nome, novo.especie, novo.fase), ("Marola", "baiacu", 0))
        self.assertEqual(self.a.historico[novo.id]["origem"], "amigo")
        self.assertEqual(self.a.contas["presentes"], 1)
        self.assertIsInstance(self.a.receber_peixe("errado"), str)
        self.adultos(aq.MAX_PEIXES)
        self.assertIsInstance(self.a.receber_peixe(c), str)

    def test_geracoes(self):
        self.adultos()
        for p in self.a.peixes:
            self.a.registrar(p, "inicio")
        for _ in range(2):
            self.a.formar_casal()
            self.a.ovo["nasce"] = 0
            self.a._a_cada_segundo()
            filho = self.a.peixes[-1]
            filho.xp, filho.saciedade, filho.humor = 300, 90, 90
            self.a.peixes = [self.a.peixes[0], filho]
        self.assertEqual(self.a.historico[filho.id]["geracao"], 3)
        self.a._a_cada_segundo()
        self.assertIn("geracao", self.a.conquistas)
        self.a.salvar()
        self.assertEqual(aq.Aquario().historico[filho.id]["geracao"], 3)

    def test_soltar_fica_no_historico(self):
        self.adultos()
        p = self.a.peixes[1]
        self.a.registrar(p, "loja")
        self.a.soltar(p)
        self.assertTrue(self.a.historico[p.id]["saiu"])


class Mundo(Base):
    def hora(self, h, m=0):
        return time.mktime((2026, 12, 9, h, m, 0, 0, 0, -1))

    def test_luz_do_dia(self):
        self.assertEqual(self.a.luz(self.hora(12)), 1.0)
        self.assertAlmostEqual(self.a.luz(self.hora(2)), .62)
        self.assertTrue(.62 < self.a.luz(self.hora(6)) < 1)
        self.a.config["cidade"] = {"nome": "X", "lat": -23, "lon": -52}
        self.a.clima.sol = (self.hora(5, 30), self.hora(19, 10))
        self.assertEqual(self.a.luz(self.hora(18, 40)), 1.0)
        self.assertAlmostEqual(self.a.luz(self.hora(21)), .62)

    def test_lembretes(self):
        self.a.config["lembretes"] = [["Beber água", 60, True], ["Reunião", "14:30", True], ["Nada", 30, False]]
        t0 = self.hora(14)
        self.a._lembrar(t0)
        self.assertIsNone(self.a.placa)
        self.a._lembrar(t0 + 29 * 60)
        self.assertIsNone(self.a.placa)
        self.a._lembrar(t0 + 31 * 60)
        self.assertEqual(self.a.placa["texto"], "Reunião")
        self.a.placa = None
        self.a._lembrar(t0 + 61 * 60)
        self.assertEqual(self.a.placa["texto"], "Beber água")
        self.assertTrue(self.a.sino)

    def test_lembretes_invalidos_saem(self):
        aq.gravar({"peixes": [{}], "config": {"lembretes": [["a", 3, True], ["b", "25:00", True], ["c", 90, 1], 5]}})
        self.assertEqual(aq.Aquario().config["lembretes"], [["c", 90, True]])

    def test_chuva(self):
        self.assertFalse(self.a.chovendo())
        self.a.config["cidade"] = {"nome": "X", "lat": -23, "lon": -52}
        self.a.clima.chuva, self.a.clima.dados, self.a.clima.em = True, (20, 90, 5), time.time()
        self.assertTrue(self.a.chovendo())
        self.rodar(2)
        self.assertGreater(len(self.a.gotas), 5)
        self.a.config["efeitos"]["chuva"] = False
        self.assertFalse(self.a.chovendo())

    def test_epocas(self):
        def dia(m, d):
            return time.mktime((2026, m, d, 12, 0, 0, 0, 0, -1))
        self.assertEqual(aq.pascoa(2026), (2026, 4, 5))
        self.assertEqual(aq.epoca(dia(2, 17)), "carnaval")
        self.assertEqual(aq.epoca(dia(4, 20)), "outono")
        self.assertIsNone(aq.epoca(dia(4, 20), sul=False))
        self.assertEqual(aq.epoca(dia(6, 24)), "junina")
        self.assertEqual(aq.epoca(dia(12, 24)), "natal")
        self.assertIsNone(aq.epoca(dia(8, 10)))


class Imagens(unittest.TestCase):
    def test_png(self):
        png = aq.fazer_png(3, 2, bytes(range(24)))
        self.assertTrue(png.startswith(b"\x89PNG"))
        self.assertIn(b"IEND", png)

    def test_gif(self):
        g = aq.fazer_gif(5, 4, [bytes(80), bytes([255]) * 80], 8)
        self.assertTrue(g.startswith(b"GIF89a") and g.endswith(b"\x3B"))
        self.assertEqual(g.count(b"\x21\xF9"), 2)

    def test_icone(self):
        ico = aq.icone_ico()
        self.assertEqual(ico[:6], b"\0\0\1\0\7\0")      # 7 tamanhos, de 16 a 256
        self.assertIn(b"\x89PNG", ico)               # o de 256 em PNG com transparencia


class Ingles(unittest.TestCase):
    """Carrega uma copia separada do programa, para o ingles nao vazar nos outros testes."""
    def setUp(self):
        l = importlib.machinery.SourceFileLoader("aquario_en", str(Path(__file__).with_name("aquario.pyw")))
        self.en = importlib.util.module_from_spec(importlib.util.spec_from_loader("aquario_en", l))
        l.exec_module(self.en)
        self.en.aplicar_idioma("en")
        self.en.aplicar_idioma("en")          # aplicar duas vezes nao traduz duas vezes

    def test_catalogos(self):
        en = self.en
        self.assertEqual(en.ESPECIES["palhaco"][0], "Clownfish")
        self.assertEqual(en.CONQUISTAS["refeicao"][:2], ("First meal", "a fish ate"))
        self.assertEqual(en.FASES[0][1], "fry")
        self.assertEqual(en.tr("Limpar a água (%d%% suja)") % 30, "Clean the water (30% dirty)")
        self.assertEqual([b[1] for b in en.Janela.BOTOES][:2], ["[feed]", "[pet]"])
        p = en.Peixe({"nome": "Bubble", "especie": "palhaco", "jeito": "curioso", "xp": 300})
        self.assertEqual(en.descrever(p, jeito=True), "Bubble, curious adult clownfish")

    def test_modelos_tem_os_mesmos_campos(self):
        import re
        campos = re.compile(r"%[-\d.]*[sd%]")
        for pt, ingles in self.en.EN.items():
            self.assertEqual(campos.findall(pt), campos.findall(ingles), pt)

    def test_nada_sem_traducao(self):
        import re
        texto = Path(__file__).with_name("aquario.pyw").read_text("utf-8")
        usados = set(re.findall(r'tr\("((?:[^"\\]|\\.)*)"\)', texto))
        faltando = [u for u in usados if bytes(u, "utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8")
                    not in self.en.EN and re.search(r"[a-zà-ú]{3}", u)]
        self.assertEqual(faltando, [])


class ClimaTeste(Base):
    def responder(self, *respostas):
        return mock.patch.object(aq.Clima, "_json", staticmethod(mock.Mock(side_effect=respostas)))

    def test_cidade_e_clima(self):
        c = self.a.clima
        with self.responder({}, {"results": [{"name": "Cianorte", "admin1": "Paraná", "latitude": -23.6, "longitude": -52.6}]}):
            c._procurar("Cianorte, PR")
        self.a._receber_cidade()
        self.assertEqual(self.a.config["cidade"]["nome"], "Cianorte")
        with self.responder({"current": {"temperature_2m": 24.4, "relative_humidity_2m": 60, "wind_speed_10m": 11.6}}):
            c._consultar(self.a.config["cidade"])
        self.assertEqual(c.atual(), (24, 60, 12))
        self.assertEqual(self.a.linhas_relogio(), ["24°C  60%"])
        c.em -= 4 * 3600
        self.assertIsNone(c.atual())

    def test_sem_internet(self):
        with self.responder(OSError(), OSError()):
            self.a.clima._procurar("X")
            self.a.clima._consultar({"lat": 0, "lon": 0})
        self.a._receber_cidade()
        self.assertIsNone(self.a.config["cidade"])

    def test_sem_cidade_nao_acessa_a_rede(self):
        with self.responder() as m:
            self.a.clima.manter(None)
        self.assertFalse(self.a.clima.ocupado)


if __name__ == "__main__":
    unittest.main()
