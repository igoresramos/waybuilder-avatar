# Parecer do PO -- n_min, entrada das animacoes geradas, e os passos 4/5/6

Papel delegado pelo dono em 2026-08-08, mesmo mandato do parecer de 2026-08-02
(`docs/2026-08-02_PO-direcoes-e-entrega.md`). As tres decisoes abaixo sao
finais, salvo os gatilhos da secao 6. Antes de decidir, re-medi os numeros de
sustentacao contra o acervo ATUAL (0.3.0, duas direcoes) -- e um deles nao
sobreviveu. Script da medicao: `docs/2026-08-08_medicao-po.py`, roda por
leitura de `saida/`, sem rebuild.

## 1. A decisao

- **D1: `n_min` FICA em 2.** A premissa da pergunta ("baixar libera ~50% das
  lacunas") caiu na re-medicao: contra o acervo atual, baixar para 1 muda
  **8** celulas, nao 280.
- **D2: entrada por CLASSE, com consumo incremental.** A rota do roteador
  (`idle` copia + transladar) entra no acervo **sem revisao peca a peca** --
  zero regressao medida em tres populacoes, incluindo o perfil, medido hoje.
  Transplante (`analoga`/`corpo`) **so entra com o olho do dono**, em lotes,
  com o build consumindo aceites parciais. Corte automatico por nota do
  ranking: **NAO** -- e reconstruir o gate que a pesquisa acabou de derrubar.
- **D3: passo 4 AGORA, passo 6 em seguida, passo 5 por ultimo e gated no 6.**
  A migracao @2 -> @3 do avatar vai ANTES da posicao 13 da fila do motor, de
  proposito: esperar e o que cria a colisao, nao o contrario.

## 2. D1 -- por que o `n_min` fica, com o numero de hoje

O item 144 registra "280 das 521 lacunas barradas so pelo n_min". **Esse numero
nao se reproduz contra o acervo atual.** Ele e da rodada que leu a copia
congelada do acervo (bug registrado no LOG de 2026-08-02, sessao 20:35) e/ou
anterior a correcao adversarial de `eh_referencia` (que restringiu referencia a
peca COMPLETA -- a mesma correcao que sustenta o zero-regressao). Medido hoje
sobre `saida/catalogo.json`, unidade item x corpo x camada, mesma regra do
`preencher.py`:

| tamanho do treino do slot | lacunas de `idle` | o que o n_min=2 faz |
|---|--:|---|
| 0 (slot sem peca completa) | **446** | barra -- e n_min NENHUM resolve |
| 1 | 45 | barra -- e so aqui o limiar decide |
| 2 | 30 | translada (todas passam na concordancia) |
| 3 | 31 | translada (idem) |
| **total** | **552** | 61 transladadas, 491 nao mexidas |

Das 45 barradas so pelo limiar, **37 tem voto unico (0,0)** -- libera-las seria
no-op byte a byte. Sobram **8** que mudariam de fato (todas com (-1,0)).
Baixar `n_min` para 1 compraria 8 translacoes **nao verificaveis** (lacuna real
nao tem gabarito) ao preco de reabrir o caminho do `hat/tiara` como precedente
de regra. Nao ha trade-off aqui: o gargalo real e **treino = 0** -- 446 de 491
(90,8%) estao em slot sem nenhuma peca completa (`shield_pattern`, `weapon`,
`charm`...), e isso so arte de verdade ou revisao humana resolve, como a spec
ja declara (11c: "~77% das lacunas ficam sem arte gerada").

Registro de passagem: o filtro de concordancia hoje **nao barra nada** (61 de
61 slots com treino >= 2 concordam). O `n_min` e o unico gate ativo do
roteador -- mais uma razao para nao afrouxa-lo com base em numero defasado.

**Terceiro desenho: rejeitado.** Qualquer condicao para liberar treino=1
(similaridade de silhueta via `sobreposicao`, area minima, etc.) seria limiar
novo sem varredura -- exatamente o "chute" que a calibracao de 2026-08-02
existiu para matar. Para 8 celulas, nem a varredura se paga.

`testes/test_roteador.py:191-192` segue travando (2, 0,70). O item 144 do TODO
precisa de adendo com os numeros de hoje, senao o proximo leitor reabre esta
mesma discussao com o 280 defasado.

## 3. D2 -- a politica de entrada das geradas

Primeiro o custo de cada opcao:

| opcao | o que ganha | o que custa |
|---|---|---|
| (a) tudo espera revisao total | risco zero | 504 decisoes nunca acontecem de uma vez; trabalho parado; a rota ja aprovada em spec fica refem da fila |
| (b) aceitar prefixo do ranking por nota | destrava volume | a nota "so ordena a fila -- nao decide nada" (`revisao.py:102-106`); o unico preditor testado com gabarito FALHOU (h5: 50,5% contra criterio de 70%, teto de 69,7% por construcao); seria gate automatico sem medicao |
| (c) aceitar por classe medida | destrava o que tem zero regressao provada | transplante segue esperando |
| (d) so infra, nada entra | -- | igual a (a) com mais passos |

**Veredito: (c), com a revisao virando incremental -- e a infra e o primeiro
passo, nao um detalhe.**

**3a. O que entra sem revisao: a rota do roteador, e mais nada.**
`idle` k=0 copia de `walk` k=0 e `idle` k=1 por transladar/nao-mexer (61
celulas transladadas no acervo atual). Tres razoes, cada uma com numero:

1. **Ja e decisao aprovada do dono.** Spec @11/@12, decisoes 11b e 11c, status
   `aprovada`. A fila de revisao incluiu `transladar` por zelo, nao por
   exigencia -- a exigencia de olho nasceu do transplante sem gate.
2. **Zero regressao em todas as populacoes verificaveis.** Calibracao
   2026-08-02: 0 em 76 (male) e 0 em 392 (5 corpos). Hoje, contra o acervo
   0.3.0 (n=80, drift declarado -- eram 76): frente, 13 aplicar -> 7 melhoram,
   6 iguais, **0 pioram**.
3. **O gatilho POR DIRECAO do parecer @10 esta cumprido para `idle`.** Era o
   furo que impedia o auto-aceite: o `preencher.py` aplica a moda treinada NA
   FRENTE as duas direcoes, e ninguem tinha medido o perfil. Medido hoje
   (`docs/2026-08-08_medicao-po.py`), populacao verificavel do male, duas
   variantes: decisao da frente aplicada a arte do perfil (o que o codigo
   faz): 13 aplicar -> 7 melhoram, 6 iguais, **0 pioram**; roteador treinado
   no proprio perfil: 9 aplicar -> 7 melhoram, 2 iguais, **0 pioram**.

O pior caso residual de um transladar errado e um frame de respiracao 1 px
fora do lugar em metade do ciclo do `idle` -- defeito mais barato que o
fallback parado que ele substitui. `transladar` continua LISTADO na fila como
conferencia a posteriori: rejeicao do dono remove do acervo e dispara o
gatilho da secao 6.

**3b. Transplante (`analoga` e `corpo`) NAO entra sem olho.** O juizo visual
mediu no proprio transplante: **16 aceitavel, 9 duvidosa, 5 inaceitavel em 30**
(`docs/2026-08-02_pesquisa-juizo-visual.md`) -- na amostra estratificada, ~1 em
6 e lixo visivel, do tipo que anda na tela do jogador (fragmentacao, bandana
que perde a saia de malha inteira). O fallback parado da decisao 12 e honesto
e ja esta no ar: esperar nao tira conteudo de ninguem, so movimento. E
auto-aceitar prefixo do ranking seria fingir que a nota e o preditor que o h5
provou nao existir.

**3c. O que destrava o trabalho AGORA, sem nenhuma revisao do dono:**

1. **`build.py` consome os aceites e grava PROCEDENCIA no catalogo.** A
   decisao 11 ja exige procedencia ("a peca marca no catalogo qual animacao e
   gerada e de qual doadora veio") e ela **nao existe** -- e divida de spec,
   nao opcao. O consumo aceita entrada parcial: o que nao tem aceite fica
   fora, que e o desenho da propria tela ("o que voce nao revisar fica FORA
   do build").
2. **Aceite vira arquivo versionado, nunca clipboard.** Hoje as decisoes
   moram em localStorage + copy-paste. Trabalho de dono nao versionado e o
   modo de perda numero 1 desta casa. Cada export entra no repo (sugestao:
   `revisao/aceitas-<pin>.json`), e o build le DE LA.
3. **Semear com a classe 3a** e publicar. O acervo ganha as 61 translacoes e
   as copias de k=0 imediatamente.

**3d. A revisao do transplante e incremental e sem deadline.** A fila ja e
melhor-para-pior; uma sessao de 15 minutos no topo de `analoga` rende os
melhores casos. Cada lote exportado = um commit = entra no proximo build.
Quando o dono comecar a rejeitar em sequencia, para -- e o resto fica no
fallback honesto para sempre, sem culpa.

**Aviso para nao revisar o arquivo errado:** o `docs/2026-08-02_animacoes-geradas.html`
versionado no repo e o MOSTRUARIO antigo do transplante (3.666 lacunas, ainda
com `sit`). A tela real de 504 decisoes e o `revisao.html` de
`preenchimento/`, que e gitignored e regeneravel -- nesta maquina ela nem
existe. Regenerar com `preencher.py && revisao.py` antes de qualquer sessao de
revisao, sempre contra o `saida/` corrente.

## 4. D3 -- passos 4, 6, 5, nesta ordem

**Passo 4 (campo no documento + migracao @2 -> @3) entra AGORA.** Duas razoes:

- **Perda de dado ativa.** O boneco montado em `#/avatar` evapora no F5 -- nao
  existe campo no documento (`app/src/doc.ts`, verificado). E a mesma familia
  da issue #1, que furou a fila inteira do motor exatamente por isso: num PWA
  sem backend, o localStorage E o banco, e o que nao esta no documento nao
  existe. O avatar hoje e uma feature que se perde ao fechar a aba.
- **Anti-colisao com a posicao 13, nao apesar dela.** A fila do motor esta na
  posicao 3 (item 127 aberto); a posicao 13 -- a que muda o schema -- esta a
  seis posicoes de distancia, com 5..12 na frente. O caminho de migracao e
  serial e idempotente (`versaoDeEsquema`/`migrar`, `doc.ts:246` e `:267`, com
  o @1 -> @2 de molde): o avatar toma o @3 agora, a posicao 13 toma o @4
  depois, em serie. **Esperar e que fabrica a colisao** -- duas migracoes em
  voo ao mesmo tempo, no mesmo arquivo, em branches diferentes. O medo de
  colidir com a 13 e medo caro na direcao errada.
- Conteudo do campo: meia duzia de strings no bloco `manual` (decisao 7),
  IDs do catalogo, nunca caminho do upstream. Ja esta tudo decidido em spec;
  e implementacao.

**Passo 6 (creditos) em seguida, e e pequeno.** O build ja emite
`saida/creditos.json` (decisao 3g, arquivo no repo). Falta a tela, que tem
molde pronto (`Licenca.tsx` do OGL/ORC). A licenca do LPC EXIGE atribuicao e a
spec a classifica como **entrega**, nao observacao (decisao 8). O "ignora o
licenciamento" do dono foi sobre a dupla derivacao do transplante -- a decisao
8 nunca caiu, e os creditos "seguem emitidos" esta escrito na propria @6.

**Passo 5 (promocao a modal) por ultimo, GATED no 6.** A promocao e a estreia
para o jogador; estreia sem a tela de creditos e publicar a obrigacao
descumprida. O custo do passo 5 e "mover um componente" (decisao 10) -- ele
nao fica mais barato indo antes, e a rota de dev continua acessivel enquanto
isso. Ordem da spec preservada (4, 5 e 6 sao a ordem da secao "Ordem"; o gate
6-antes-de-5 e exigencia da decisao 8, nao invencao deste parecer).

**O que ESPERA, sem dor:** sugestao por ancestralidade (passo 7, "opcional,
depois" na propria spec), `skeleton`/`zombie` (Aberto 1), corte por regiao em
`combat_idle`/`run` (divida declarada da 11c), LOO proprio de
`combat_idle`/`run` (idem). Nada disso bloqueia os tres passos acima.

A frente do acervo (D2, itens 1-3 do 3c) e a frente do app (D3, passo 4) nao
disputam arquivo nenhum -- podem andar em paralelo. So o passo 4 encosta em
`doc.ts`, e a analise acima e justamente por que ele vai agora.

## 5. Numeros novos deste parecer, e de onde vieram

Tudo em `docs/2026-08-08_medicao-po.py`, leitura de `saida/` (acervo 0.3.0,
pin `0f898bb6`), sem rebuild, sem regeneracao de acervo:

| numero | valor | substitui |
|---|---|---|
| lacunas de `idle` barradas so pelo n_min | 45 (37 no-op, 8 reais) | "280 de 521" do item 144 (rodada contra acervo congelado) |
| lacunas com treino zero | 446 de 491 nao-mexidas (90,8%) | -- (nunca medido em separado) |
| LOO perfil, decisao-da-frente (codigo atual) | 13 aplicar, 0 regressoes | nao existia -- era o gatilho aberto do parecer @10 para `idle` |
| LOO perfil, treinado no perfil | 9 aplicar, 0 regressoes | nao existia |

Drift declarado: a populacao verificavel do male e n=80 hoje contra n=76 da
calibracao -- o acervo mudou de versao no meio (0.3.0, cores por faixa,
direcoes). Os resultados sao consistentes em direcao e magnitude; nao sao a
mesma amostra.

## 6. Riscos aceitos e gatilhos de recuo

- **Transladar auto-aceito pode regredir fora da amostra.** O mecanismo
  teorico (moda do slot contra peca estaticamente exata) continua existindo;
  zero regressao e o medido, nao um teorema. **Gatilho:** uma unica rejeicao
  de `transladar` pelo dono na fila de conferencia -> a peca sai do acervo e a
  classe volta a exigir revisao ate recalibrar.
- **O perfil foi medido so para `idle`/male.** `analoga` de perfil nao tem
  medicao nenhuma -- mais um motivo para o transplante ficar atras do olho.
  **Gatilho:** ja coberto pela propria politica (nada de transplante entra
  sem revisao).
- **Aceites do dono existirem so em localStorage.** Risco de perda total do
  trabalho de revisao. **Mitigacao obrigatoria, nao opcional:** o item 2 do
  3c (arquivo versionado) entra JUNTO do consumo no build, nunca depois.
- **Numeros defasados em circulacao.** O item 144 do TODO e a proxima sessao
  de qualquer um que leia "280/521" vao decidir errado. **Acao:** adendo no
  item 144 apontando este parecer, no proximo fim de sessao.

## 7. O que NAO decidi, e por que

- **Recalibracao do roteador para `combat_idle`/`run`** (migra-los do
  transplante para translacao): continua exigindo LOO proprio, como a 11b
  registra. A politica do 3b nao depende disso.
- **Quando o dono revisa os lotes de transplante:** nunca foi decisao de PO.
  A politica garante que nada trava se ele nunca revisar.
- **Formato exato do arquivo de aceites** (nome, pasta): implementacao. O
  requisito de produto e um so -- aceite versionado, build lendo do repo, e
  aceite de pin antigo nao vaza para acervo novo sem re-conferencia (a chave
  de localStorage ja carrega o pin; o arquivo herda isso).
