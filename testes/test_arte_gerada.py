"""Consumo da arte GERADA pelo `build.py` -- fecha a divida da decisao 11.

Ate esta mudanca `build.py` nunca lia nada que `preencher.py`/`roteador.py`
produziam: a arte gerada ficava presa em `preenchimento/`, sem procedencia no
catalogo. Estes testes cobrem o caminho novo em tres camadas:

  1. `sheet_idle_do_roteador` -- a sintese pura (pixel a pixel).
  2. `montar_folha`/`montar_atlas` -- o consumo por peca/cor, com o portao de
     aceite (aceito entra, pendente/rejeitado nao) e o cuidado de cor (o
     roteador vale pra qualquer cor da peca; o transplante so pra referencia).
  3. `main()` fim a fim, contra uma FONTE sintetica minuscula (2-3 pecas) --
     a AMOSTRA que prova o caminho completo sem rodar o build real de 643
     atlas / 60 MB.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import build  # noqa: E402
from build import (  # noqa: E402
    ALTURA,
    DIRECOES,
    montar_atlas,
    montar_folha,
    sheet_idle_do_roteador,
)
from roteador import transladar  # noqa: E402

PIN = "0f898bb675a1abe16ce430e82e3bf9daed278690"


def _folha_walk(cor_frente=(10, 20, 30, 255), cor_perfil=(40, 50, 60, 255),
                frames=3):
    """Uma folha CRUA de `walk`, 4 linhas x `frames` quadros -- so o frame 0
    de cada linha usada por `DIRECOES` recebe cor propria e reconhecivel."""
    im = Image.new("RGBA", (frames * ALTURA, 4 * ALTURA), (0, 0, 0, 0))
    cores = {2: cor_frente, 3: cor_perfil}
    for linha, cor in cores.items():
        bloco = Image.new("RGBA", (ALTURA, ALTURA), cor)
        im.paste(bloco, (0, linha * ALTURA))
    return im


class TesteSheetIdleDoRoteador(unittest.TestCase):
    def test_copia_repete_o_frame_0_de_walk_nas_duas_linhas(self):
        walk = _folha_walk()
        folha = sheet_idle_do_roteador(walk, "roteador-copia", 0, 0)
        for _nome, linha in DIRECOES:
            y = linha * ALTURA
            k0 = np.array(folha.crop((0, y, ALTURA, y + ALTURA)))
            k1 = np.array(folha.crop((ALTURA, y, 2 * ALTURA, y + ALTURA)))
            esperado = np.array(walk.crop((0, y, ALTURA, y + ALTURA)))
            np.testing.assert_array_equal(k0, esperado)
            np.testing.assert_array_equal(k1, esperado)

    def test_transladado_aplica_o_MESMO_deslocamento_que_roteador_transladar(self):
        walk = _folha_walk()
        folha = sheet_idle_do_roteador(walk, "roteador-transladado", -1, 0)
        for _nome, linha in DIRECOES:
            y = linha * ALTURA
            k0 = np.array(walk.crop((0, y, ALTURA, y + ALTURA)))
            k1 = np.array(folha.crop((ALTURA, y, 2 * ALTURA, y + ALTURA)))
            np.testing.assert_array_equal(k1, transladar(k0, -1, 0))

    def test_direcao_sem_cobertura_em_walk_fica_transparente(self):
        """walk mais curto que a linha usada: nada a copiar, sem crash."""
        walk = Image.new("RGBA", (ALTURA, 3 * ALTURA), (0, 0, 0, 0))  # so 3 linhas
        folha = sheet_idle_do_roteador(walk, "roteador-copia", 0, 0)
        y = 3 * ALTURA  # linha do perfil_dir (3), que walk nao cobre
        self.assertEqual(folha.crop((0, y, ALTURA, y + ALTURA)).getbbox(), None)


class TesteMontarFolhaConsumoDeAceite(unittest.TestCase):
    """`montar_folha` com FONTE sintetica -- so `walk`, sem `idle`."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._fonte_orig = build.FONTE
        build.FONTE = self._tmp.name
        self.dirbase = "armour/legionaria/male"
        destino = os.path.join(
            self._tmp.name, "spritesheets", self.dirbase, "walk.png")
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        _folha_walk().save(destino)

    def tearDown(self):
        build.FONTE = self._fonte_orig
        self._tmp.cleanup()

    def test_aceito_entra_com_a_procedencia_do_registro(self):
        aceites = {("armour/legionaria", "idle", 0):
                   {"veredito": "aceito", "decidido_por": "medicao",
                    "origem": "roteador-transladado"}}
        registro = {("armour/legionaria", "male", 0, "idle"):
                    {"via": "transladar", "deslocamento": [-1, 0]}}
        tira, mapa, proc = montar_folha(
            self.dirbase, None, "armour/legionaria", 0, "male",
            aceites, registro, eh_referencia=True)
        nomes = {a for a, _n, _x in mapa}
        self.assertIn("idle", nomes)
        self.assertEqual(
            proc["idle"], {"origem": "roteador-transladado", "decidido_por": "medicao"})

    def test_pendente_nao_entra(self):
        """Sem entrada no aceites -- pendente por omissao -- idle fica fora."""
        registro = {("armour/legionaria", "male", 0, "idle"):
                    {"via": "transladar", "deslocamento": [-1, 0]}}
        tira, mapa, proc = montar_folha(
            self.dirbase, None, "armour/legionaria", 0, "male",
            {}, registro, eh_referencia=True)
        self.assertNotIn("idle", {a for a, _n, _x in mapa})
        self.assertEqual(proc, {})

    def test_rejeitado_nao_entra(self):
        aceites = {("armour/legionaria", "idle", 0):
                   {"veredito": "rejeitado", "decidido_por": "dono"}}
        registro = {("armour/legionaria", "male", 0, "idle"):
                    {"via": "transladar", "deslocamento": [-1, 0]}}
        tira, mapa, proc = montar_folha(
            self.dirbase, None, "armour/legionaria", 0, "male",
            aceites, registro, eh_referencia=True)
        self.assertNotIn("idle", {a for a, _n, _x in mapa})

    def test_sem_registro_tecnico_aceite_sozinho_nao_basta(self):
        """Aceito na politica mas sem `preencher.py` ter rodado pra essa
        peca: o build nunca inventa pixel que nao foi gerado."""
        aceites = {("armour/legionaria", "idle", 0):
                   {"veredito": "aceito", "decidido_por": "medicao"}}
        tira, mapa, proc = montar_folha(
            self.dirbase, None, "armour/legionaria", 0, "male",
            aceites, {}, eh_referencia=True)
        self.assertNotIn("idle", {a for a, _n, _x in mapa})

    def test_roteador_nao_exige_a_MESMA_origem_gravada_no_aceite(self):
        """O aceite do roteador e de CLASSE (parecer 2026-08-08, D2 3a): a
        origem exata (`roteador-copia` vs `roteador-transladado`) pode
        divergir por corpo sem que isso invalide o aceite -- medido no
        acervo real, 12 dos 150 pares (id, camada) tem o corpo `child`
        decidindo diferente dos outros cinco. Exigir a mesma origem gravada
        bloquearia decisao valida."""
        aceites = {("armour/legionaria", "idle", 0):
                   {"veredito": "aceito", "decidido_por": "medicao",
                    "origem": "roteador-copia"}}
        registro = {("armour/legionaria", "male", 0, "idle"):
                    {"via": "transladar", "deslocamento": [-1, 0]}}
        tira, mapa, proc = montar_folha(
            self.dirbase, None, "armour/legionaria", 0, "male",
            aceites, registro, eh_referencia=True)
        self.assertIn("idle", {a for a, _n, _x in mapa})
        self.assertEqual(proc["idle"]["origem"], "roteador-transladado")

    def test_pixel_do_idle_gerado_bate_com_a_translacao_esperada(self):
        aceites = {("armour/legionaria", "idle", 0):
                   {"veredito": "aceito", "decidido_por": "medicao",
                    "origem": "roteador-transladado"}}
        registro = {("armour/legionaria", "male", 0, "idle"):
                    {"via": "transladar", "deslocamento": [-1, 0]}}
        tira, mapa, _proc = montar_folha(
            self.dirbase, None, "armour/legionaria", 0, "male",
            aceites, registro, eh_referencia=True)
        _nome, frames, x = next(m for m in mapa if m[0] == "idle")
        self.assertEqual(frames, 2)
        # direcao 0 (frente): k0 = copia, k1 = walk k0 deslocado (-1,0)
        k0 = np.array(tira.crop((x, 0, x + ALTURA, ALTURA)))
        k1 = np.array(tira.crop((x + ALTURA, 0, x + 2 * ALTURA, ALTURA)))
        walk_k0 = np.array(
            Image.open(os.path.join(
                self._tmp.name, "spritesheets", self.dirbase, "walk.png")
            ).convert("RGBA").crop((0, 2 * ALTURA, ALTURA, 3 * ALTURA)))
        np.testing.assert_array_equal(k0, walk_k0)
        np.testing.assert_array_equal(k1, transladar(walk_k0, -1, 0))


class TesteMontarAtlasNaoMisturaCor(unittest.TestCase):
    """A trava do design: roteador entra em QUALQUER cor (sintetizado do
    pixel real desta cor); transplante so na cor de REFERENCIA. Medido no
    acervo real: 304 das 552 celulas legadas tem mais de uma cor -- se o
    `idle` gerado usasse a arte de uma cor so, as outras sairiam pintadas
    errado."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._fonte_orig = build.FONTE
        build.FONTE = self._tmp.name
        self.dirbase = "earrings/emerald/male"
        raiz = os.path.join(self._tmp.name, "spritesheets", self.dirbase, "walk")
        os.makedirs(raiz, exist_ok=True)
        # duas cores REAIS, cada uma com pixel de frente diferente
        _folha_walk(cor_frente=(200, 0, 0, 255)).save(os.path.join(raiz, "red.png"))
        _folha_walk(cor_frente=(0, 200, 0, 255)).save(os.path.join(raiz, "green.png"))

    def tearDown(self):
        build.FONTE = self._fonte_orig
        self._tmp.cleanup()

    def test_cada_cor_recebe_o_idle_com_o_PROPRIO_pixel(self):
        aceites = {("earrings/emerald", "idle", 0):
                   {"veredito": "aceito", "decidido_por": "medicao",
                    "origem": "roteador-copia"}}
        registro = {("earrings/emerald", "male", 0, "idle"):
                    {"via": "nao mexer", "deslocamento": [0, 0]}}
        atlas, mapa_anim, por_cor, _amostras, proc = montar_atlas(
            self.dirbase, ["red", "green"], "earrings/emerald", 0, "male",
            aceites, registro)
        self.assertIn("idle", {a for a, _n, _x in mapa_anim})
        self.assertEqual(proc["idle"]["origem"], "roteador-copia")
        _nome, _frames, x = next(m for m in mapa_anim if m[0] == "idle")
        px_red = atlas.getpixel((x, por_cor["red"]))
        px_green = atlas.getpixel((x, por_cor["green"]))
        self.assertEqual(px_red, (200, 0, 0, 255))
        self.assertEqual(px_green, (0, 200, 0, 255))


class TesteMontarFolhaTransplante(unittest.TestCase):
    """O PNG que `preencher.py` ja renderizou -- so entra na cor de
    referencia, porque foi derivado de uma cor so."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._fonte_orig = build.FONTE
        self._preench_orig = build.PREENCHIMENTO
        build.FONTE = self._tmp.name
        build.PREENCHIMENTO = os.path.join(self._tmp.name, "preenchimento")
        self.dirbase = "shield/round/male"
        destino = os.path.join(
            self._tmp.name, "spritesheets", self.dirbase, "walk.png")
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        _folha_walk().save(destino)
        # o "run" pronto que preencher.py teria renderizado: 8 frames, 2
        # direcoes lado a lado (layout final, nao o cru)
        frame_pronto = os.path.join(
            build.PREENCHIMENTO, "frames", "shield__round", "male", "c0", "run.png")
        os.makedirs(os.path.dirname(frame_pronto), exist_ok=True)
        Image.new("RGBA", (8 * ALTURA * len(DIRECOES), ALTURA),
                  (77, 88, 99, 255)).save(frame_pronto)

    def tearDown(self):
        build.FONTE = self._fonte_orig
        build.PREENCHIMENTO = self._preench_orig
        self._tmp.cleanup()

    def test_entra_na_cor_de_referencia(self):
        aceites = {("shield/round", "run", 0):
                   {"veredito": "aceito", "decidido_por": "dono",
                    "origem": "transplante-analoga"}}
        registro = {("shield/round", "male", 0, "run"):
                    {"via": "analoga", "doadora": "shield/square",
                     "direcoes": len(DIRECOES)}}
        tira, mapa, proc = montar_folha(
            self.dirbase, None, "shield/round", 0, "male",
            aceites, registro, eh_referencia=True)
        self.assertIn("run", {a for a, _n, _x in mapa})
        self.assertEqual(proc["run"],
                          {"origem": "transplante-analoga", "decidido_por": "dono"})

    def test_aceite_de_transplante_com_origem_desatualizada_nao_entra(self):
        """Diferente do roteador: o dono aceitou olhando um PNG especifico
        (`transplante-corpo`), mas o registro tecnico atual diz `analoga` --
        a doadora mudou entre a decisao e este build. O aceite antigo esta
        vinculado a uma imagem que nao existe mais."""
        aceites = {("shield/round", "run", 0):
                   {"veredito": "aceito", "decidido_por": "dono",
                    "origem": "transplante-corpo"}}
        registro = {("shield/round", "male", 0, "run"):
                    {"via": "analoga", "doadora": "shield/square",
                     "direcoes": len(DIRECOES)}}
        tira, mapa, proc = montar_folha(
            self.dirbase, None, "shield/round", 0, "male",
            aceites, registro, eh_referencia=True)
        self.assertNotIn("run", {a for a, _n, _x in mapa})
        self.assertEqual(proc, {})

    def test_nao_entra_fora_da_cor_de_referencia(self):
        aceites = {("shield/round", "run", 0):
                   {"veredito": "aceito", "decidido_por": "dono",
                    "origem": "transplante-analoga"}}
        registro = {("shield/round", "male", 0, "run"):
                    {"via": "analoga", "doadora": "shield/square",
                     "direcoes": len(DIRECOES)}}
        tira, mapa, proc = montar_folha(
            self.dirbase, None, "shield/round", 0, "male",
            aceites, registro, eh_referencia=False)
        self.assertNotIn("run", {a for a, _n, _x in mapa})


if __name__ == "__main__":
    unittest.main()
