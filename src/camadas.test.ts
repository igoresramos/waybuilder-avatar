import { describe, expect, it } from "vitest";
import { montarCamadas } from "./camadas.js";
import type { Catalogo, Item, Selecao } from "./tipos.js";

function peca(over: Partial<Item> & { id: string; slot: string }): Item {
  return {
    nome: over.nome ?? over.id,
    categoria: "teste",
    caminho: ["teste"],
    grupo: "Teste",
    camadas: [
      {
        ordem: 1,
        zPos: 10,
        corpos: {
          male: {
            arq: `atlas/${over.slot}/L1/male.png`,
            animacoes: [{ nome: "idle", frames: 2, x: 0 }],
            cores: { base: 0 },
          },
        },
      },
    ],
    ...over,
  } as Item;
}

function catalogo(itens: Item[]): Catalogo {
  return {
    pin: "teste",
    recorte: {
      animacoes: ["idle"],
      corpos: ["male", "female"],
      direcao: "frente",
      altura_do_frame: 64,
    },
    grupos: {},
    itens,
  };
}

describe("montarCamadas", () => {
  it("resolve o atlas e o recorte de uma peca equipada", () => {
    const cat = catalogo([peca({ id: "hair/afro", slot: "hair" })]);
    const { camadas } = montarCamadas(cat, { hair: { id: "hair/afro" } }, "male", "idle");

    expect(camadas).toHaveLength(1);
    expect(camadas[0]).toMatchObject({
      arq: "atlas/hair/L1/male.png",
      x: 0,
      y: 0,
      frames: 2,
      slot: "hair",
    });
  });

  it("propaga a procedencia (decisao 11) quando a animacao entrou gerada", () => {
    const gerada = peca({
      id: "hat/tiara",
      slot: "hat",
      camadas: [
        {
          ordem: 1,
          zPos: 10,
          corpos: {
            male: {
              arq: "atlas/hat/L1/male.png",
              animacoes: [
                {
                  nome: "idle",
                  frames: 2,
                  x: 0,
                  gerado: { origem: "roteador-transladado", decidido_por: "medicao" },
                },
              ],
              cores: { base: 0 },
            },
          },
        },
      ],
    });
    const cat = catalogo([gerada]);
    const { camadas } = montarCamadas(cat, { hat: { id: "hat/tiara" } }, "male", "idle");
    expect(camadas[0]!.gerado).toEqual({
      origem: "roteador-transladado",
      decidido_por: "medicao",
    });
  });

  it("nao inventa procedencia em animacao original -- campo ausente", () => {
    const cat = catalogo([peca({ id: "hair/afro", slot: "hair" })]);
    const { camadas } = montarCamadas(cat, { hair: { id: "hair/afro" } }, "male", "idle");
    expect(camadas[0]!.gerado).toBeUndefined();
  });

  it("ordena por zPos crescente", () => {
    const cat = catalogo([
      { ...peca({ id: "a/x", slot: "a" }), camadas: [{ ordem: 1, zPos: 90, corpos: peca({ id: "a/x", slot: "a" }).camadas[0]!.corpos }] } as Item,
      { ...peca({ id: "b/y", slot: "b" }), camadas: [{ ordem: 1, zPos: 10, corpos: peca({ id: "b/y", slot: "b" }).camadas[0]!.corpos }] } as Item,
    ]);
    const { camadas } = montarCamadas(cat, { a: { id: "a/x" }, b: { id: "b/y" } }, "male", "idle");
    expect(camadas.map((c) => c.slot)).toEqual(["b", "a"]);
  });

  it("desempata zPos igual por slot, nao pela ordem de escolha", () => {
    // 30 dos 64 zPos do acervo sao compartilhados por mais de um slot. Sem
    // desempate, a ordem em que o jogador clicou decidiria o desenho, e duas
    // fichas com a mesma selecao renderizariam diferente.
    const cat = catalogo([
      peca({ id: "hat/a", slot: "hat" }),
      peca({ id: "backpack/b", slot: "backpack" }),
    ]);

    const clicouHatPrimeiro: Selecao = { hat: { id: "hat/a" }, backpack: { id: "backpack/b" } };
    const clicouMochilaPrimeiro: Selecao = { backpack: { id: "backpack/b" }, hat: { id: "hat/a" } };

    expect(montarCamadas(cat, clicouHatPrimeiro, "male", "idle").camadas.map((c) => c.slot))
      .toEqual(montarCamadas(cat, clicouMochilaPrimeiro, "male", "idle").camadas.map((c) => c.slot));
  });

  it("id orfao vira aviso e o resto do avatar continua desenhando", () => {
    const cat = catalogo([peca({ id: "hair/afro", slot: "hair" })]);
    const { camadas, avisos } = montarCamadas(
      cat,
      { hair: { id: "hair/afro" }, hat: { id: "hat/sumiu-no-pin-novo" } },
      "male",
      "idle",
    );

    expect(camadas).toHaveLength(1);
    expect(avisos).toEqual([
      { slot: "hat", id: "hat/sumiu-no-pin-novo", motivo: "id-orfao" },
    ]);
  });

  it("peca sem arte no corpo atual avisa em vez de sumir calada", () => {
    const cat = catalogo([peca({ id: "hair/afro", slot: "hair" })]);
    const { camadas, avisos } = montarCamadas(
      cat,
      { hair: { id: "hair/afro" } },
      "female", // a fixture so tem arte para `male`
      "idle",
    );

    expect(camadas).toEqual([]);
    expect(avisos).toEqual([
      { slot: "hair", id: "hair/afro", motivo: "sem-arte-no-corpo" },
    ]);
  });

  it("usa o deslocamento da cor escolhida", () => {
    const base = peca({ id: "torso/blusa", slot: "torso" });
    base.camadas[0]!.corpos.male!.cores = { base: 0, azul: 64, verde: 128 };
    const { camadas } = montarCamadas(
      catalogo([base]),
      { torso: { id: "torso/blusa", cores: { cor: "verde" } } },
      "male",
      "idle",
    );
    expect(camadas[0]!.y).toBe(128);
  });

  it("cor inexistente cai na primeira, sem quebrar", () => {
    const base = peca({ id: "torso/blusa", slot: "torso" });
    base.camadas[0]!.corpos.male!.cores = { base: 0, azul: 64 };
    const { camadas } = montarCamadas(
      catalogo([base]),
      { torso: { id: "torso/blusa", cores: { cor: "roxo-que-nao-existe" } } },
      "male",
      "idle",
    );
    expect(camadas[0]!.y).toBe(0);
  });

  it("peca sem a animacao atual aparece PARADA, em vez de sumir", () => {
    // DECISAO DO DONO, revendo o que o gerador faz. Ele omite a camada naquela
    // linha (`canvas/renderer.ts:343`), e nos copiavamos: a peca simplesmente
    // desaparecia. Medido, isso atinge 170 dos 627 itens -- 77% da armadura e
    // 75% dos acessorios --, porque sao pecas do formato legado do LPC, que
    // nunca ganharam as animacoes novas. Equipar e ver sumir e pior do que ver
    // parada: o jogador nao tem como saber que a peca esta equipada.
    //
    // A peca cai no PRIMEIRO frame de uma animacao que ela tenha, e fica ali:
    // congelada de proposito. Nunca na tira errada em movimento, que era o
    // risco que o gerador evita.
    const cat = catalogo([peca({ id: "hair/afro", slot: "hair" })]);
    const { camadas, avisos } = montarCamadas(
      cat, { hair: { id: "hair/afro" } }, "male", "run",
    );
    expect(camadas).toHaveLength(1);
    // um frame so: o desenho trava aqui enquanto o resto do boneco anda
    expect(camadas[0]!.frames).toBe(1);
    expect(camadas[0]!.x).toBe(0);
    expect(avisos).toEqual([
      { slot: "hair", id: "hair/afro", motivo: "animacao-substituida" },
    ]);
  });

  it("a substituicao respeita a ordem do recorte, para ser deterministica", () => {
    // Duas fichas com a mesma selecao tem de desenhar igual. Sem uma ordem
    // declarada, a escolha cairia na ordem em que o build gravou as animacoes.
    const p = peca({ id: "hair/afro", slot: "hair" });
    p.camadas[0]!.corpos["male"]!.animacoes = [
      { nome: "sit", frames: 3, x: 500 },
      { nome: "walk", frames: 8, x: 100 },
    ];
    const cat = catalogo([p]);
    cat.recorte.animacoes = ["idle", "walk", "sit"];
    const { camadas } = montarCamadas(cat, { hair: { id: "hair/afro" } }, "male", "idle");
    // `walk` vem antes de `sit` no recorte, mesmo estando depois na peca
    expect(camadas[0]!.x).toBe(100);
  });

  it("peca que nao cobre este corpo continua sem desenhar", () => {
    // A substituicao e por ANIMACAO. Corpo que a peca nao veste nao tem arte
    // nenhuma para congelar -- e outro caso, e continua avisando o que era.
    const p = peca({ id: "hair/afro", slot: "hair" });
    const { camadas, avisos } = montarCamadas(
      catalogo([p]), { hair: { id: "hair/afro" } }, "female", "idle",
    );
    expect(camadas).toEqual([]);
    expect(avisos).toEqual([
      { slot: "hair", id: "hair/afro", motivo: "sem-arte-no-corpo" },
    ]);
  });

  it("pede recolor quando a peca declara paleta e a cor nao e faixa do atlas", () => {
    // 383 dos 609 itens dependem disso -- inclui cor de pele e de cabelo.
    const base = peca({ id: "hair/afro", slot: "hair" });
    base.canais_de_cor = [{ nome: "cor", material: "hair", paletas: ["ulpc", "lpcr"] }];
    const { camadas } = montarCamadas(
      catalogo([base]),
      { hair: { id: "hair/afro", cores: { cor: "platinum" } } },
      "male",
      "idle",
    );
    expect(camadas[0]!.recolor).toEqual([
      { material: "hair", paleta: "ulpc", cor: "platinum" },
    ]);
  });

  it("pede um recolor por canal quando a peca tem duas cores", () => {
    // 27 itens declaram dois eixos -- um elmo com metal e tiras de tecido.
    const base = peca({ id: "hat/barbarian", slot: "hat" });
    base.canais_de_cor = [
      { nome: "color_1", material: "metal", paletas: ["ulpc"] },
      { nome: "hat_secondary", material: "cloth", paletas: ["ulpc"] },
    ];
    const { camadas } = montarCamadas(
      catalogo([base]),
      { hat: { id: "hat/barbarian", cores: { color_1: "steel", hat_secondary: "brown" } } },
      "male",
      "idle",
    );
    expect(camadas[0]!.recolor).toEqual([
      { material: "metal", paleta: "ulpc", cor: "steel" },
      { material: "cloth", paleta: "ulpc", cor: "brown" },
    ]);
  });

  it("peca que segue a cor do corpo herda o tom de pele equipado", () => {
    // 54 itens tem `match_body_color`: cabeca, nariz, orelha, rugas e
    // expressao sao slots SEPARADOS com material `body`. Sem herdar, trocar o
    // tom de pele deixa a cabeca de outra cor -- quebrado na cara.
    const corpo = peca({ id: "body/body-color", slot: "body" });
    corpo.canais_de_cor = [{ nome: "cor", material: "body", paletas: ["ulpc"] }];
    const cabeca = peca({ id: "head/human-male", slot: "head" });
    cabeca.canais_de_cor = [{ nome: "color_1", material: "body", paletas: ["ulpc"] }];
    cabeca.segue_cor_do_corpo = true;

    const { camadas } = montarCamadas(
      catalogo([corpo, cabeca]),
      { body: { id: "body/body-color", cores: { cor: "bronze" } },
        head: { id: "head/human-male" } },
      "male",
      "idle",
    );

    const daCabeca = camadas.find((c) => c.slot === "head")!;
    expect(daCabeca.recolor).toEqual([
      { material: "body", paleta: "ulpc", cor: "bronze" },
    ]);
  });

  it("a heranca do corpo VENCE a cor explicita da peca", () => {
    const corpo = peca({ id: "body/body-color", slot: "body" });
    corpo.canais_de_cor = [{ nome: "cor", material: "body", paletas: ["ulpc"] }];
    const cabeca = peca({ id: "head/human-male", slot: "head" });
    cabeca.canais_de_cor = [{ nome: "color_1", material: "body", paletas: ["ulpc"] }];
    cabeca.segue_cor_do_corpo = true;

    const { camadas } = montarCamadas(
      catalogo([corpo, cabeca]),
      { body: { id: "body/body-color", cores: { cor: "bronze" } },
        head: { id: "head/human-male", cores: { color_1: "olive" } } },
      "male",
      "idle",
    );
    // O gerador FORCA a cor do corpo nesses itens em render
    // (`state/palettes.ts:119-123`): a pele tem de ser uma so. Sem isso, uma
    // cor gravada na peca deixaria o rosto de um tom e o torso de outro --
    // medido na tela antes desta correcao.
    expect(camadas.find((c) => c.slot === "head")!.recolor).toEqual([
      { material: "body", paleta: "ulpc", cor: "bronze" },
    ]);
  });

  it("leva a rampa de ORIGEM do canal junto do recolor", () => {
    // 41 canais do acervo declaram um `base` proprio (`ulpc.brown`,
    // `lpcr.ivory`). Sem carregar isso ate a camada, o app usava o base do
    // MATERIAL, o recolor nao casava pixel nenhum e a cor aparecia na lista
    // sem pintar no boneco.
    const base = peca({ id: "hat/coif", slot: "hat" });
    base.canais_de_cor = [{
      nome: "cor", material: "cloth", paletas: ["ulpc"], base: "ulpc.brown",
    }];
    const { camadas } = montarCamadas(
      catalogo([base]),
      { hat: { id: "hat/coif", cores: { cor: "teal" } } },
      "male",
      "idle",
    );
    expect(camadas[0]!.recolor).toEqual([
      { material: "cloth", paleta: "ulpc", cor: "teal", base: "ulpc.brown" },
    ]);
  });

  it("leva a rampa embutida (`fonte`) quando o canal traz as cores", () => {
    // `getBasePalette` do gerador devolve o `source` direto, sem consultar
    // paleta nenhuma (`state/palettes.ts:179-182`). 10 definitions usam isso.
    const base = peca({ id: "hair/long-tied", slot: "hair" });
    base.canais_de_cor = [{
      nome: "hair_tie", material: "cloth", paletas: ["ulpc"],
      base: "ulpc.white", fonte: ["#111111", "#222222"],
    }];
    const { camadas } = montarCamadas(
      catalogo([base]),
      { hair: { id: "hair/long-tied", cores: { hair_tie: "red" } } },
      "male",
      "idle",
    );
    expect(camadas[0]!.recolor![0]!.fonte).toEqual(["#111111", "#222222"]);
  });

  it("a cor qualificada separa material e paleta do nome da rampa", () => {
    // `all.lpcr:emerald` = material `all`, paleta `lpcr`, rampa `emerald`. A
    // identidade da cor e o par (paleta, nome): ha tres `white` e tres
    // `orange` distintos entre as paletas de um canal.
    const base = peca({ id: "hair/afro", slot: "hair" });
    base.canais_de_cor = [{
      nome: "cor", material: "hair", paletas: ["ulpc", "all.lpcr"],
      base: "ulpc.orange",
    }];
    const { camadas } = montarCamadas(
      catalogo([base]),
      { hair: { id: "hair/afro", cores: { cor: "all.lpcr:emerald" } } },
      "male",
      "idle",
    );
    expect(camadas[0]!.recolor).toEqual([
      { material: "hair", paleta: "all.lpcr", cor: "emerald",
        base: "ulpc.orange" },
    ]);
  });

  it("a heranca de pele sobrevive a cor qualificada", () => {
    // O seletor de tom de pele passou a usar a chave `paleta:nome`; as 54
    // pecas com `segue_cor_do_corpo` herdam a string inteira, senao o rosto
    // fica de um tom e o torso de outro.
    const corpo = peca({ id: "body/body-color", slot: "body" });
    corpo.canais_de_cor = [{
      nome: "cor", material: "body", paletas: ["ulpc", "all.lpcr"],
      base: "ulpc.light",
    }];
    const cabeca = peca({ id: "head/human-male", slot: "head" });
    cabeca.canais_de_cor = [{
      nome: "color_1", material: "body", paletas: ["ulpc", "all.lpcr"],
      base: "ulpc.light",
    }];
    cabeca.segue_cor_do_corpo = true;

    const { camadas } = montarCamadas(
      catalogo([corpo, cabeca]),
      { body: { id: "body/body-color", cores: { cor: "all.lpcr:emerald" } },
        head: { id: "head/human-male" } },
      "male",
      "idle",
    );
    expect(camadas.find((c) => c.slot === "head")!.recolor).toEqual([
      { material: "body", paleta: "all.lpcr", cor: "emerald",
        base: "ulpc.light" },
    ]);
  });

  it("nao pede recolor quando a cor ja e uma faixa do atlas", () => {
    const base = peca({ id: "torso/blusa", slot: "torso" });
    base.camadas[0]!.corpos.male!.cores = { base: 0, azul: 64 };
    base.canais_de_cor = [{ nome: "cor", material: "cloth", paletas: ["ulpc"] }];
    const { camadas } = montarCamadas(
      catalogo([base]),
      { torso: { id: "torso/blusa", cores: { cor: "azul" } } },
      "male",
      "idle",
    );
    expect(camadas[0]!.recolor).toBeUndefined();
    expect(camadas[0]!.y).toBe(64);
  });

  it("cada uma das 4 direcoes cai no bloco certo dentro da animacao", () => {
    // Contrato da decisao 3b3 @10, travado tambem em
    // testes/test_direcoes.py::TesteEnderecoDoFrame:
    // x_da_animacao + (indice_da_direcao * frames + k) * 64.
    const p = peca({ id: "hair/afro", slot: "hair" });
    p.camadas[0]!.corpos.male!.animacoes = [{ nome: "idle", frames: 3, x: 100 }];
    const cat = catalogo([p]);
    cat.recorte.direcoes = ["frente", "costas", "perfil_esq", "perfil_dir"];

    cat.recorte.direcoes.forEach((direcao, indice) => {
      const { camadas } = montarCamadas(cat, { hair: { id: "hair/afro" } }, "male", "idle", direcao);
      expect(camadas[0]!.x).toBe(100 + indice * 3 * 64);
    });
  });

  it("sem direcao pedida, o default e a frente -- endereco antigo continua valendo", () => {
    // Requisito explicito: chamar sem direcao nenhuma tem de dar o MESMO
    // resultado de antes das 4 direcoes existirem, senao todo consumidor que
    // ainda nao sabe de direcao passa a levar o endereco errado.
    const p = peca({ id: "hair/afro", slot: "hair" });
    p.camadas[0]!.corpos.male!.animacoes = [{ nome: "idle", frames: 3, x: 100 }];
    const cat = catalogo([p]);
    cat.recorte.direcoes = ["frente", "costas", "perfil_esq", "perfil_dir"];

    const semDirecao = montarCamadas(cat, { hair: { id: "hair/afro" } }, "male", "idle");
    const comFrenteExplicita = montarCamadas(cat, { hair: { id: "hair/afro" } }, "male", "idle", "frente");
    expect(semDirecao.camadas[0]!.x).toBe(100);
    expect(semDirecao.camadas[0]!.x).toBe(comFrenteExplicita.camadas[0]!.x);
  });

  it("catalogo sem recorte.direcoes (acervo anterior a decisao) nao muda o endereco", () => {
    // Acervo e app versionam separado: um app novo pode encontrar catalogo
    // velho em cache, sem o campo `direcoes`. Pedir qualquer direcao tem de
    // cair sempre no indice 0 -- o unico que o catalogo velho tem.
    const p = peca({ id: "hair/afro", slot: "hair" });
    p.camadas[0]!.corpos.male!.animacoes = [{ nome: "idle", frames: 3, x: 100 }];
    const cat = catalogo([p]); // sem recorte.direcoes

    const { camadas } = montarCamadas(cat, { hair: { id: "hair/afro" } }, "male", "idle", "costas");
    expect(camadas[0]!.x).toBe(100);
  });

  it("a peca sem a animacao pedida segue caindo no fallback da decisao 12, com a direcao pedida", () => {
    // Nao pode regredir: o congelamento no primeiro frame (decisao 12) tem de
    // somar o offset da direcao, senao a peca travada aparece de frente
    // quando o resto do boneco esta de costas.
    const p = peca({ id: "hair/afro", slot: "hair" });
    p.camadas[0]!.corpos.male!.animacoes = [{ nome: "idle", frames: 3, x: 100 }];
    const cat = catalogo([p]);
    cat.recorte.direcoes = ["frente", "costas", "perfil_esq", "perfil_dir"];

    const { camadas, avisos } = montarCamadas(
      cat, { hair: { id: "hair/afro" } }, "male", "run", "costas",
    );
    expect(camadas[0]!.frames).toBe(1);
    expect(camadas[0]!.x).toBe(100 + 1 * 3 * 64); // indice 1 = costas
    expect(avisos).toEqual([
      { slot: "hair", id: "hair/afro", motivo: "animacao-substituida" },
    ]);
  });
});
