"""O arquivo de aceites e o registro de geracao -- fecha a divida da decisao
11: hoje as animacoes GERADAS nao entravam no acervo, e a decisao de revisao
vivia so em localStorage/clipboard (perdia a cada sessao).

Dois arquivos, dois papeis:

  `aceites/aceites-<pin curto>.json` -- a POLITICA (aceito/pendente/rejeitado
  por peca/animacao/camada), versionada no repo.
  `preenchimento/preenchimento.json` -- a TECNICA (via, deslocamento, doadora
  por peca/corpo/camada/animacao), derivada, escrita por `preencher.py`.

Os testes aqui cobrem os dois carregadores e o gatilho de recuo do parecer
2026-08-08 (secao 6). O consumo de fato (build.py aplicando as decisoes na
folha) esta em `test_arte_gerada.py`.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from build import (  # noqa: E402
    ACEITES,
    ORIGENS_DO_ROTEADOR,
    ORIGENS_DO_TRANSPLANTE,
    carregar_aceites,
    carregar_registro_geracao,
    carregar_frame_gerado,
    origem_de,
)

PIN = "0f898bb675a1abe16ce430e82e3bf9daed278690"

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIN_REAL = os.path.join(RAIZ, "PIN")
SEED = os.path.join(ACEITES, "aceites-0f898bb6.json")


def _escrever_json(caminho: str, conteudo: dict) -> None:
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(conteudo, f)


class TestOrigemDe(unittest.TestCase):
    """Traduz o `via` tecnico na ORIGEM que o catalogo declara."""

    def test_idle_transladar_e_roteador_transladado(self):
        self.assertEqual(origem_de("idle", "transladar"), "roteador-transladado")

    def test_idle_nao_mexer_e_roteador_copia(self):
        self.assertEqual(origem_de("idle", "nao mexer"), "roteador-copia")

    def test_analoga_e_transplante_analoga_em_qualquer_animacao(self):
        self.assertEqual(origem_de("run", "analoga"), "transplante-analoga")
        self.assertEqual(origem_de("combat_idle", "analoga"), "transplante-analoga")

    def test_corpo_e_transplante_corpo(self):
        self.assertEqual(origem_de("run", "corpo"), "transplante-corpo")

    def test_via_desconhecido_nao_tem_origem(self):
        """"sem saida" e outros vias tecnicos sem rota de entrada."""
        self.assertIsNone(origem_de("run", "sem saida"))
        self.assertIsNone(origem_de("idle", None))


class TestCarregarAceites(unittest.TestCase):
    def test_carrega_e_indexa_por_id_animacao_camada(self):
        with tempfile.TemporaryDirectory() as raiz:
            _escrever_json(os.path.join(raiz, "aceites-0f898bb6.json"), {
                "pin": PIN,
                "aceites": [
                    {"id": "hat/tiara", "animacao": "idle", "camada": 0,
                     "origem": "roteador-transladado", "veredito": "aceito",
                     "decidido_por": "medicao"},
                ],
            })
            aceites = carregar_aceites(PIN, raiz)
        self.assertEqual(
            aceites[("hat/tiara", "idle", 0)]["veredito"], "aceito")

    def test_arquivo_ausente_devolve_vazio(self):
        with tempfile.TemporaryDirectory() as raiz:
            self.assertEqual(carregar_aceites(PIN, raiz), {})

    def test_pin_diferente_do_arquivo_e_ignorado(self):
        """Aceite de acervo antigo nao pode vazar pra um acervo novo sem
        re-conferencia -- parecer 2026-08-08, secao 7."""
        with tempfile.TemporaryDirectory() as raiz:
            _escrever_json(os.path.join(raiz, "aceites-0f898bb6.json"), {
                "pin": "outro-pin-completamente-diferente",
                "aceites": [
                    {"id": "hat/tiara", "animacao": "idle", "camada": 0,
                     "origem": "roteador-copia", "veredito": "aceito",
                     "decidido_por": "medicao"},
                ],
            })
            self.assertEqual(carregar_aceites(PIN, raiz), {})

    def test_json_corrompido_nao_derruba_o_build(self):
        with tempfile.TemporaryDirectory() as raiz:
            caminho = os.path.join(raiz, "aceites-0f898bb6.json")
            with open(caminho, "w", encoding="utf-8") as f:
                f.write("{ isso nao e json")
            self.assertEqual(carregar_aceites(PIN, raiz), {})


class TestGatilhoDeRecuo(unittest.TestCase):
    """Parecer 2026-08-08, secao 6: uma rejeicao do DONO numa peca
    `transladar` suspende a classe `medicao` inteira ate recalibrar."""

    def _aceites_com(self, extra: list[dict]) -> dict:
        with tempfile.TemporaryDirectory() as raiz:
            _escrever_json(os.path.join(raiz, "aceites-0f898bb6.json"), {
                "pin": PIN,
                "aceites": [
                    {"id": "hat/tiara", "animacao": "idle", "camada": 0,
                     "origem": "roteador-transladado", "veredito": "aceito",
                     "decidido_por": "medicao"},
                    {"id": "hat/tricorne", "animacao": "idle", "camada": 0,
                     "origem": "roteador-copia", "veredito": "aceito",
                     "decidido_por": "medicao"},
                ] + extra,
            })
            return carregar_aceites(PIN, raiz)

    def test_sem_rejeicao_do_dono_nada_muda(self):
        aceites = self._aceites_com([])
        self.assertEqual(aceites[("hat/tiara", "idle", 0)]["veredito"], "aceito")
        self.assertEqual(aceites[("hat/tricorne", "idle", 0)]["veredito"], "aceito")

    def test_rejeicao_do_dono_em_transladar_suspende_as_decisoes_de_medicao(self):
        aceites = self._aceites_com([
            {"id": "armour/legionaria", "animacao": "idle", "camada": 0,
             "origem": "roteador-transladado", "veredito": "rejeitado",
             "decidido_por": "dono"},
        ])
        # a peca rejeitada continua rejeitada (nunca entraria mesmo)
        self.assertEqual(
            aceites[("armour/legionaria", "idle", 0)]["veredito"], "rejeitado")
        # mas as outras duas, decididas por MEDICAO, caem pra pendente --
        # nao entram mais ate a classe ser recalibrada
        self.assertEqual(aceites[("hat/tiara", "idle", 0)]["veredito"], "pendente")
        self.assertEqual(aceites[("hat/tricorne", "idle", 0)]["veredito"], "pendente")

    def test_rejeicao_do_dono_de_um_ITEM_nao_derruba_decisao_do_proprio_dono(self):
        """O gatilho suspende MEDICAO, nunca sobrescreve o que o dono decidiu."""
        aceites = self._aceites_com([
            {"id": "armour/legionaria", "animacao": "idle", "camada": 0,
             "origem": "roteador-transladado", "veredito": "rejeitado",
             "decidido_por": "dono"},
            {"id": "shield/round", "animacao": "combat_idle", "camada": 0,
             "origem": "transplante-analoga", "veredito": "aceito",
             "decidido_por": "dono"},
        ])
        self.assertEqual(aceites[("shield/round", "combat_idle", 0)]["veredito"], "aceito")

    def test_rejeicao_em_roteador_copia_nao_dispara_o_gatilho(self):
        """O parecer e especifico: o gatilho e de peca `transladar`, nao de
        `idle` em geral. `roteador-copia` (nao mexer) nem aparece na fila de
        revisao do dono -- rejeitar isso nao e um cenario real, mas o codigo
        nao deve generalizar o gatilho alem do que foi medido."""
        aceites = self._aceites_com([
            {"id": "armour/legionaria", "animacao": "idle", "camada": 0,
             "origem": "roteador-copia", "veredito": "rejeitado",
             "decidido_por": "dono"},
        ])
        self.assertEqual(aceites[("hat/tiara", "idle", 0)]["veredito"], "aceito")


class TestCarregarRegistroGeracao(unittest.TestCase):
    def test_le_e_indexa_por_id_corpo_camada_animacao(self):
        with tempfile.TemporaryDirectory() as raiz:
            _escrever_json(os.path.join(raiz, "preenchimento.json"), {
                "lacunas": [
                    {"id": "hat/tiara", "corpo": "male", "camada": 0,
                     "animacao": "idle", "via": "transladar",
                     "deslocamento": [-1, 0]},
                ],
                "resumo": {},
            })
            registro = carregar_registro_geracao(raiz)
        linha = registro[("hat/tiara", "male", 0, "idle")]
        self.assertEqual(linha["via"], "transladar")
        self.assertEqual(linha["deslocamento"], [-1, 0])

    def test_arquivo_ausente_devolve_vazio(self):
        with tempfile.TemporaryDirectory() as raiz:
            self.assertEqual(carregar_registro_geracao(raiz), {})


class TestCarregarFrameGerado(unittest.TestCase):
    def test_carrega_do_caminho_que_preencher_py_escreve(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as raiz:
            destino = os.path.join(
                raiz, "frames", "armour__legionaria", "male", "c0", "run.png")
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            Image.new("RGBA", (128, 64), (10, 20, 30, 255)).save(destino)
            im = carregar_frame_gerado("armour/legionaria", "male", 0, "run", raiz)
        self.assertIsNotNone(im)
        self.assertEqual(im.size, (128, 64))

    def test_arquivo_ausente_devolve_none(self):
        with tempfile.TemporaryDirectory() as raiz:
            self.assertIsNone(
                carregar_frame_gerado("nada/aqui", "male", 0, "run", raiz))


@unittest.skipUnless(os.path.isfile(SEED), "precisa de aceites/aceites-0f898bb6.json")
class TestSementeDaClasseAutoAceita(unittest.TestCase):
    """A semente que este trabalho gravou: SO a classe que o parecer
    2026-08-08 (D2, 3a) auto-aceitou -- a rota do roteador em `idle`. Nada de
    transplante deve aparecer aqui; aquele so entra com o olho do dono."""

    @classmethod
    def setUpClass(cls):
        with open(SEED, encoding="utf-8") as f:
            cls.dados = json.load(f)
        with open(PIN_REAL, encoding="utf-8") as f:
            cls.pin_atual = f.read().strip()

    def test_pin_da_semente_bate_com_o_pin_do_acervo_vivo(self):
        self.assertEqual(self.dados["pin"], self.pin_atual)

    def test_toda_entrada_e_aceito_por_medicao(self):
        for e in self.dados["aceites"]:
            self.assertEqual(e["veredito"], "aceito", e)
            self.assertEqual(e["decidido_por"], "medicao", e)

    def test_so_a_classe_roteador_foi_semeada_nunca_transplante(self):
        for e in self.dados["aceites"]:
            self.assertIn(e["origem"], ORIGENS_DO_ROTEADOR, e)
            self.assertNotIn(e["origem"], ORIGENS_DO_TRANSPLANTE, e)

    def test_so_animacao_idle_foi_semeada(self):
        self.assertEqual({e["animacao"] for e in self.dados["aceites"]}, {"idle"})

    def test_nao_ha_chave_duplicada(self):
        chaves = [(e["id"], e["animacao"], e["camada"]) for e in self.dados["aceites"]]
        self.assertEqual(len(chaves), len(set(chaves)))

    def test_carrega_via_carregar_aceites_sem_disparar_o_gatilho(self):
        """Semente limpa: nenhuma rejeicao do dono ainda existe, entao nada
        deveria cair pra pendente ao carregar."""
        aceites = carregar_aceites(self.pin_atual)
        vereditos = {e["veredito"] for e in aceites.values()}
        self.assertEqual(vereditos, {"aceito"})


if __name__ == "__main__":
    unittest.main()
