"""Testes da simulação, sem abrir janela:  python -m unittest"""
import importlib.machinery
import importlib.util
import json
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
        random.seed(1)
        shutil.rmtree(aq.PASTA, ignore_errors=True)
        self.a = aq.Aquario()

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
        self.a.alimentar(n=40)
        self.rodar(40)
        self.assertTrue(all(p.saciedade > 50 for p in self.a.peixes), [(p.especie, p.saciedade) for p in self.a.peixes])
        self.a.salvar()
        self.assertEqual([p.especie for p in aq.Aquario().peixes], list(aq.ESPECIES))

    def test_boca_mastiga(self):
        p = aq.Peixe({"xp": 300, "saciedade": 50})
        self.a.peixes, p.x, p.y = [p], 20, 8
        self.a.comida = [{"x": 21, "y": 8, "f": 0, "vida": 40, "c": "o", "h": .1}]
        self.a._comer(p, p.meio())
        self.assertGreater(p.mastiga, 0)
        self.assertTrue(any(e[2] in aq.MASTIGAR for e in self.a.efeitos))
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
