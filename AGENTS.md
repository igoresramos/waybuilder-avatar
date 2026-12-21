# waybuilder-avatar

Acervo de sprites do avatar do Waybuilder: um recorte curado do Liberated Pixel Cup (LPC), empacotado em atlas
PNG + `catalogo.json`. Quem usa: o app waybuilder (outro repo), que baixa `saida/` em runtime do GitHub Pages deste
repo (a main publicada, `.nojekyll`). Spec: `specs/2026-08-01-avatar-do-personagem.md`. Arte com licença por peça;
a atribuição é `saida/creditos.json` e é obrigatória em qualquer uso.

## Como rodar

- Fonte (fora do git, 100+ MB): `./buscar_fonte.sh` clona o LPC no commit do `PIN` em `fontes/lpc`.
- Build: `python3 build.py`. Reescreve `saida/` inteiro e `saida/relatorio.md` (peso e contagem).
  Precisa de Python 3 com `numpy` e `Pillow` (sem `requirements.txt` no repo).
- Pacote TypeScript (`src/` -> `dist/`): `npm install`, `npm run build` (tsc), `npm run typecheck`.

## Como validar

`./validar.sh` é o portão: os testes Python de `testes/` (`unittest`; os de `saida/` precisam do `saida/` presente,
o resto roda sem a fonte), `npm run typecheck` e `npm test` (vitest, `src/*.test.ts`; `src/acervo.test.ts` lê o
`saida/` real), parando na primeira falha.

## Invariantes

- **`saida/` é versionado de propósito** (spec, decisão 8b, `specs/2026-08-01-avatar-do-personagem.md:500`): o Pages
  serve o que está na main e reconstruir exigiria clonar 1,57 GB. Se o recorte ficar grande, revisita-se o recorte, não
  o versionamento. As exceções git x Drive de `saida/atlas/`, `saida/catalogo.json` e `PIN` estão no
  `git-x-drive/regra.json` do nimbulus-agentes.
- **`fontes/` e `preenchimento/` nunca entram no git** (`.gitignore`): derivados reconstruíveis.
- **`PIN` é o commit do LPC do acervo** (`build.py`, `buscar_fonte.sh`, `testes/test_aceites.py`). Mudar o PIN exige
  novo build e novos `aceites/aceites-<pin8>.json`: aceite só vale para o PIN exato.
- **O slot vem do `type_name`, nunca do caminho** (spec, decisão 6b): 25 dos 104 slots aparecem em mais de um diretório.
- **Peça só com licença GPL é excluída no build** (README, "Creditos e licenca"), para não contaminar o app.
- **Acervo novo = versão nova**: o app usa `?v=<versão>` no cache de 90 dias (spec, decisão 2a); troque `version` em
  `package.json` ao mudar `saida/`.
- **Contrato do consumidor**: `package.json` exporta `./catalogo.json` e `./saida/*`; `src/acervo.test.ts` prova
  que o código lê o `saida/` real.
- `dist/` está versionado (saída do `tsc`); regenere com `npm run build`, não edite à mão.
- As imagens de evidência da pesquisa de 01 e 02/08/2026 (`validacao/*.png`, os PNG e o HTML de `docs/`) saíram do
  git para o Drive, em `Final/v0/`, com o mesmo caminho; os `.md` que as citam continuam aqui.

## Regras

- Abre leve: as regras do Igor, as skills e as regras completas vêm do MCP do cérebro
  (`python ~/dev/nimbulus-agentes/instalar.py leve .`). Pedido do Duet vale como o Igor digitando
  (regra `duet`, do cérebro).
- Worktree só em `.claude/worktrees/<nome>`, que o `.gitignore` já ignora.
- Skill e agente moram no cérebro, e não aqui. Se este repo for de um agente de função fixa, as skills
  dele levam `repo: waybuilder-avatar` no cabeçalho e abrem sozinhas na abertura.
- Texto feito à mão fica no git; gerado e binário (imagem, PDF, STL, gerber, vídeo) vão para o Drive, em
  `Projetos/waybuilder-avatar/waybuilder-avatar` (linha `Drive:` do `README.md`). O commit barra o que não é do git;
  para tirar o que já entrou, `git-x-drive/mover.py` do nimbulus-agentes.
- Este arquivo fica abaixo de 120 linhas. O resto vai para `docs/` ou `.claude/rules/` com `paths:`.
