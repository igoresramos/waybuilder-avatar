"""`build.main()` fim a fim, contra uma FONTE sintetica de 2-3 pecas.

NAO roda o build real (643 atlas / 60 MB, minutos de trabalho) -- roda o
MESMO caminho de codigo contra um acervo de mentira, minusculo e isolado em
diretorio temporario, pra provar que a divida da decisao 11 fechou de ponta a
ponta: definitions -> atlas -> `catalogo.json`, com o aceite decidindo o que
entra e a procedencia saindo correta.

`FONTE`, `SAIDA`, `AQUI`, `ACEITES` e `PREENCHIMENTO` sao module-level em
`build.py`, lidos por nome dentro das funcoes -- por isso da pra apontar
todos pra um diretorio temporario so reatribuindo o atributo do modulo, sem
tocar em nada do repo real. `setUp`/`tearDown` restauram sempre.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

import build  # noqa: E402

PIN = "amostra00" + "0" * 31  # 40 caracteres, so pra parecer um sha1


def _json(caminho: str, conteudo) -> None:
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(conteudo, f)


def _walk_png(caminho: str) -> None:
    """Uma folha `walk` real e minima: 3 frames, 4 linhas, tudo opaco."""
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    im = Image.new("RGBA", (3 * 64, 4 * 64), (0, 0, 0, 0))
    for linha in range(4):
        bloco = Image.new("RGBA", (64, 64), (10 + linha, 20, 30, 255))
        im.paste(bloco, (0, linha * 64))
    im.save(caminho)


def _definition(caminho: str, nome: str, type_name: str, dirbase: str) -> None:
    _json(caminho, {
        "name": nome,
        "type_name": type_name,
        "layer_1": {"zPos": 100, "male": dirbase},
    })


class TestBuildAmostraFimAFim(unittest.TestCase):
    """Tres pecas legadas (walk, sem idle): uma aceita, uma pendente (sem
    entrada no aceites), uma rejeitada pelo dono. So a primeira deve sair do
    build com `idle` no catalogo -- e com a procedencia certa."""

    def setUp(self):
        self._raiz = tempfile.TemporaryDirectory()
        raiz = self._raiz.name

        self._orig = {
            "AQUI": build.AQUI, "FONTE": build.FONTE, "SAIDA": build.SAIDA,
            "ACEITES": build.ACEITES, "PREENCHIMENTO": build.PREENCHIMENTO,
        }
        build.AQUI = raiz
        build.FONTE = os.path.join(raiz, "fontes", "lpc")
        build.SAIDA = os.path.join(raiz, "saida")
        build.ACEITES = os.path.join(raiz, "aceites")
        build.PREENCHIMENTO = os.path.join(raiz, "preenchimento")

        with open(os.path.join(raiz, "PIN"), "w", encoding="utf-8") as f:
            f.write(PIN)

        for nome, tn in (("aceita", "armour_a"), ("pendente", "armour_b"),
                         ("rejeitada", "armour_c")):
            _definition(
                os.path.join(build.FONTE, "sheet_definitions", "armour", f"{nome}.json"),
                f"Peca {nome.title()}", tn, f"armour/{nome}/male/")
            _walk_png(os.path.join(
                build.FONTE, "spritesheets", "armour", nome, "male", "walk.png"))

        _json(os.path.join(build.ACEITES, f"aceites-{PIN[:8]}.json"), {
            "pin": PIN,
            "aceites": [
                {"id": f"armour_a/peca-{'aceita'}", "animacao": "idle", "camada": 0,
                 "origem": "roteador-transladado", "veredito": "aceito",
                 "decidido_por": "medicao"},
                {"id": f"armour_c/peca-{'rejeitada'}", "animacao": "idle", "camada": 0,
                 "origem": "roteador-copia", "veredito": "rejeitado",
                 "decidido_por": "dono"},
            ],
        })
        _json(os.path.join(build.PREENCHIMENTO, "preenchimento.json"), {
            "lacunas": [
                {"id": "armour_a/peca-aceita", "corpo": "male", "camada": 0,
                 "animacao": "idle", "via": "transladar", "deslocamento": [-1, 0]},
                {"id": "armour_b/peca-pendente", "corpo": "male", "camada": 0,
                 "animacao": "idle", "via": "transladar", "deslocamento": [-1, 0]},
                {"id": "armour_c/peca-rejeitada", "corpo": "male", "camada": 0,
                 "animacao": "idle", "via": "nao mexer", "deslocamento": [0, 0]},
            ],
            "resumo": {},
        })

    def tearDown(self):
        for k, v in self._orig.items():
            setattr(build, k, v)
        self._raiz.cleanup()

    def _rodar(self):
        cod = build.main()
        self.assertEqual(cod, 0)
        with open(os.path.join(build.SAIDA, "catalogo.json"), encoding="utf-8") as f:
            return json.load(f)

    def _item(self, cat, item_id):
        return next(i for i in cat["itens"] if i["id"] == item_id)

    def _animacoes(self, item, nome_corpo="male", camada=0):
        v = item["camadas"][camada]["corpos"][nome_corpo]
        return {a["nome"]: a for a in v["animacoes"]}

    def test_peca_aceita_ganha_idle_com_procedencia(self):
        cat = self._rodar()
        item = self._item(cat, "armour_a/peca-aceita")
        anims = self._animacoes(item)
        self.assertIn("idle", anims)
        self.assertEqual(anims["idle"]["gerado"],
                          {"origem": "roteador-transladado", "decidido_por": "medicao"})

    def test_peca_pendente_nao_ganha_idle(self):
        cat = self._rodar()
        item = self._item(cat, "armour_b/peca-pendente")
        anims = self._animacoes(item)
        self.assertNotIn("idle", anims)
        # walk continua presente e SEM procedencia -- e arte original
        self.assertIn("walk", anims)
        self.assertNotIn("gerado", anims["walk"])

    def test_peca_rejeitada_nao_ganha_idle(self):
        cat = self._rodar()
        item = self._item(cat, "armour_c/peca-rejeitada")
        anims = self._animacoes(item)
        self.assertNotIn("idle", anims)

    def test_atlas_em_disco_contem_de_fato_o_pixel_do_idle_gerado(self):
        """Nao basta o catalogo dizer que existe -- o PNG tem de ter o pixel
        no endereco declarado (a mesma prova que `test_atlas.py` exige de
        arte real)."""
        cat = self._rodar()
        item = self._item(cat, "armour_a/peca-aceita")
        v = item["camadas"][0]["corpos"]["male"]
        anim = next(a for a in v["animacoes"] if a["nome"] == "idle")
        y = v["cores"].get("base", next(iter(v["cores"].values())))
        with Image.open(os.path.join(build.SAIDA, v["arq"])) as im:
            px = im.convert("RGBA").getpixel((anim["x"], y))
        self.assertEqual(px, (12, 20, 30, 255))  # cor da linha 2 (frente) em _walk_png

    def test_relatorio_conta_a_arte_gerada_por_origem(self):
        self._rodar()
        with open(os.path.join(build.SAIDA, "relatorio.md"), encoding="utf-8") as f:
            texto = f.read()
        self.assertIn("roteador-transladado", texto)
        self.assertIn("Arte gerada", texto)


if __name__ == "__main__":
    unittest.main()
