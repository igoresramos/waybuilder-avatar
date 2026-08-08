"""Medicao de leitura para o parecer do PO de 2026-08-08.

Nada aqui gera acervo nem roda build: le `saida/` e reproduz duas contagens.
1. Lacunas de idle e quantas sao barradas SO pelo n_min=2 (treino == 1).
2. LOO do roteador na direcao PERFIL (direcao=1), populacao verificavel
   (legadas com idle no male), mesmo desenho da calibracao de 2026-08-02.
"""
import sys, json
sys.path.insert(0, "/home/igor0/waybuilder-avatar")
import numpy as np
from collections import Counter
from preencher import variante, animacoes, quadro, RAIZ
from roteador import (decidir, deslocamento_otimo, eh_referencia, transladar,
                      N_MIN_TREINO, FRACAO_MIN_CONCORDANCIA)
from transplante import pixels_diferentes

cat = json.load(open(RAIZ + "catalogo.json"))
recorte = cat["recorte"]["animacoes"]
corpos = cat["recorte"]["corpos"]
dirs = cat["recorte"].get("direcoes") or ["frente"]
print("direcoes do recorte:", dirs)

# ---------- treino por (slot, corpo, direcao) ----------
def treino_do_slot_dir(presentes, slot, corpo, camada, direcao):
    medidos = {}
    for outro in presentes:
        if outro.get("slot") != slot:
            continue
        vo = variante(outro, corpo, camada)
        if vo is None:
            continue
        if not eh_referencia(animacoes(vo), recorte):
            continue
        base = quadro(vo, "walk", 0, direcao)
        if base is None:
            continue
        chave = base.tobytes()
        if chave in medidos:
            continue
        d = deslocamento_otimo(base, quadro(vo, "idle", 1, direcao))
        if d is not None:
            medidos[chave] = (outro["id"], d)
    return medidos

# ---------- 1. lacunas de idle e tamanho do treino ----------
lac_total = 0
lac_por_treino = Counter()   # tamanho do treino -> n lacunas
decisao_atual = Counter()
decisao_nmin1 = Counter()
cache_treino = {}
for corpo in corpos:
    presentes = [i for i in cat["itens"] if variante(i, corpo)]
    for alvo in presentes:
        for c in range(len(alvo["camadas"])):
            av = variante(alvo, corpo, c)
            if av is None:
                continue
            tem = animacoes(av)
            if not tem or "idle" in tem or "walk" not in tem:
                continue
            lac_total += 1
            k = (alvo.get("slot"), corpo, c)
            if k not in cache_treino:
                cache_treino[k] = treino_do_slot_dir(presentes, alvo.get("slot"), corpo, c, 0)
            treino = [d for ident, d in cache_treino[k].values() if ident != alvo["id"]]
            lac_por_treino[len(treino)] += 1
            acao, _ = decidir(treino)
            decisao_atual[acao] += 1
            # simulando n_min=1: unico voto vira moda com concordancia 1.0
            if len(treino) >= 1:
                cont = Counter(treino)
                mais = max(cont.values())
                cands = [d for d, n in cont.items() if n == mais]
                moda = min(cands, key=lambda p: (p[0]*p[0]+p[1]*p[1], p[0], p[1]))
                if cont[moda]/len(treino) >= FRACAO_MIN_CONCORDANCIA:
                    decisao_nmin1["transladar"] += 1
                else:
                    decisao_nmin1["nao mexer"] += 1
            else:
                decisao_nmin1["nao mexer"] += 1

print("\n== 1. lacunas de idle (walk presente, idle ausente), unidade item x corpo x camada ==")
print("total:", lac_total)
print("decisao com (2, 0.70):", dict(decisao_atual))
print("decisao com (1, 0.70):", dict(decisao_nmin1))
so_nmin = sum(v for t, v in lac_por_treino.items() if t == 1)
print("lacunas com treino EXATAMENTE 1 (barradas so pelo n_min):", so_nmin)
print("distribuicao do tamanho do treino:",
      dict(sorted(lac_por_treino.items())))
# das com treino==1, qual o deslocamento do voto unico? (0,0) e no-op
noop = 0; efetivo = Counter()
for corpo in corpos:
    presentes = [i for i in cat["itens"] if variante(i, corpo)]
    for alvo in presentes:
        for c in range(len(alvo["camadas"])):
            av = variante(alvo, corpo, c)
            if av is None: continue
            tem = animacoes(av)
            if not tem or "idle" in tem or "walk" not in tem: continue
            k = (alvo.get("slot"), corpo, c)
            treino = [d for ident, d in cache_treino[k].values() if ident != alvo["id"]]
            if len(treino) == 1:
                if treino[0] == (0, 0): noop += 1
                else: efetivo[treino[0]] += 1
print("dessas, voto unico == (0,0) [no-op mesmo se liberado]:", noop)
print("voto unico != (0,0) [mudariam de fato]:", sum(efetivo.values()),
      dict(efetivo.most_common(6)))

# ---------- 2. LOO na direcao PERFIL, populacao verificavel ----------
def loo(corpo, direcao):
    presentes = [i for i in cat["itens"] if variante(i, corpo)]
    testaveis = []
    for alvo in presentes:
        for c in range(len(alvo["camadas"])):
            av = variante(alvo, corpo, c)
            if av is None: continue
            an = animacoes(av)
            if not an: continue
            if eh_referencia(an, recorte):
                continue  # legada = incompleta
            if "walk" not in an or "idle" not in an:
                continue
            a_idle = next((x for x in av["animacoes"] if x["nome"] == "idle"), None)
            if a_idle is None or a_idle["frames"] < 2:
                continue
            testaveis.append((alvo, c, av))
    res = Counter(); detal = []
    tcache = {}
    for alvo, c, av in testaveis:
        k = (alvo.get("slot"), corpo, c)
        if k not in tcache:
            tcache[k] = treino_do_slot_dir(presentes, alvo.get("slot"), corpo, c, direcao)
        treino = [d for ident, d in tcache[k].values() if ident != alvo["id"]]
        acao, (dy, dx) = decidir(treino)
        base = quadro(av, "walk", 0, direcao)
        real = quadro(av, "idle", 1, direcao)
        if base is None or real is None:
            continue
        erro_nao_mexer = pixels_diferentes(base, real)
        gerado = transladar(base, dy, dx) if acao == "transladar" else base
        erro = pixels_diferentes(gerado, real)
        res["n"] += 1
        if acao == "transladar":
            res["aplicar"] += 1
            if erro < erro_nao_mexer: res["melhorou"] += 1
            elif erro == erro_nao_mexer: res["igual"] += 1
            else:
                res["PIOROU"] += 1
                detal.append((alvo["id"], c, erro_nao_mexer, erro, (dy, dx)))
        else:
            res["nao mexer"] += 1
        if erro == 0: res["exato"] += 1
        if erro_nao_mexer == 0: res["exato_sem_mexer"] += 1
    return res, detal

for d, nome in enumerate(dirs):
    r, det = loo("male", d)
    print(f"\n== 2. LOO male, direcao {d} ({nome}) ==")
    print(dict(r))
    if det:
        print("regressoes:", det)
"""Variante: decisao treinada na FRENTE (o que preencher.py faz hoje),
erro medido no PERFIL. E o comportamento real do codigo em producao."""
import sys, json
sys.path.insert(0, "/home/igor0/waybuilder-avatar")
from collections import Counter
from preencher import variante, animacoes, quadro, RAIZ
from roteador import decidir, deslocamento_otimo, eh_referencia, transladar
from transplante import pixels_diferentes

cat = json.load(open(RAIZ + "catalogo.json"))
recorte = cat["recorte"]["animacoes"]

def treino_frente(presentes, slot, corpo, camada):
    medidos = {}
    for outro in presentes:
        if outro.get("slot") != slot: continue
        vo = variante(outro, corpo, camada)
        if vo is None: continue
        if not eh_referencia(animacoes(vo), recorte): continue
        base = quadro(vo, "walk", 0, 0)
        if base is None: continue
        chave = base.tobytes()
        if chave in medidos: continue
        d = deslocamento_otimo(base, quadro(vo, "idle", 1, 0))
        if d is not None:
            medidos[chave] = (outro["id"], d)
    return medidos

corpo = "male"
presentes = [i for i in cat["itens"] if variante(i, corpo)]
res = Counter(); det = []
tcache = {}
for alvo in presentes:
    for c in range(len(alvo["camadas"])):
        av = variante(alvo, corpo, c)
        if av is None: continue
        an = animacoes(av)
        if not an or eh_referencia(an, recorte): continue
        if "walk" not in an or "idle" not in an: continue
        a_idle = next((x for x in av["animacoes"] if x["nome"] == "idle"), None)
        if a_idle is None or a_idle["frames"] < 2: continue
        k = (alvo.get("slot"), corpo, c)
        if k not in tcache:
            tcache[k] = treino_frente(presentes, alvo.get("slot"), corpo, c)
        treino = [d for ident, d in tcache[k].values() if ident != alvo["id"]]
        acao, (dy, dx) = decidir(treino)  # decisao da FRENTE
        base = quadro(av, "walk", 0, 1)   # arte do PERFIL
        real = quadro(av, "idle", 1, 1)
        if base is None or real is None: continue
        e0 = pixels_diferentes(base, real)
        ger = transladar(base, dy, dx) if acao == "transladar" else base
        e1 = pixels_diferentes(ger, real)
        res["n"] += 1
        if acao == "transladar":
            res["aplicar"] += 1
            if e1 < e0: res["melhorou"] += 1
            elif e1 == e0: res["igual"] += 1
            else:
                res["PIOROU"] += 1
                det.append((alvo["id"], c, e0, e1, (dy, dx)))
        else:
            res["nao mexer"] += 1
        if e1 == 0: res["exato"] += 1
        if e0 == 0: res["exato_sem_mexer"] += 1
print("decisao da FRENTE aplicada ao PERFIL (= codigo de hoje), male:")
print(dict(res))
for x in det: print("  REGRESSAO:", x)
