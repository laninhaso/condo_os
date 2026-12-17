# Fase F0 — Bootstrap no GitHub e harness de construção por agentes

**Objetivo:** o zip vira repositório GitHub com CI verde, e os agentes passam a construir dentro de um harness que **bloqueia por código** o que o CLAUDE.md só pedia por texto.
**Saída da fase:** um agente abre um PR de card, os hooks e o CI barram violações, e há baseline de métricas.
Formato dos cards e regras do validador: `docs/plano-going-forward.md` §9. Linhas `Desbloqueia` são geradas por `python3 ferramentas/cards.py --escrever`.

### DEC-01 — Decisões de bootstrap (dono)
- **Fase:** F0
- **Origem:** PRD-01, HAR (riscos), QSE-01
- **Resumo:** Decisões que só o dono toma e que travam o resto: qual é o repositório oficial (o CHANGELOG cita outro), visibilidade e plano do GitHub (proteção de branch exige plano pago ou repositório público), teto mensal de gasto da API dos agentes, se auto-merge é permitido, e quem guarda a lista de nomes proibidos fora do Git.
- **Entregáveis:** `docs/adr/0001-bootstrap.md` com as cinco decisões e a data.
- **Aceite:**
  1. ADR 0001 existe, com decisão explícita para cada um dos cinco itens (nenhum "a definir").
  2. O repositório antigo citado no CHANGELOG tem destino registrado (arquivar ou descartar).
  3. O teto de gasto está escrito em dólares por mês e por execução.
- **Depende de:** —
- **Desbloqueia:** DEC-03, DEC-04, DEC-05, DEC-06, HAR-01, HAR-09, HAR-12, QSE-09
- **Esforço:** P
- **Agente-pronto:** não
- **Risco:** baixo — só atrasa se ficar sem resposta.

### DEC-04 — Decisões em aberto do inventário (áudio, WhatsApp, painel, memória)
- **Fase:** F0
- **Origem:** `docs/estado-2026-12-15.md` (4 decisões em aberto), roadmap A0.9
- **Resumo:** Quatro decisões que o dono ainda não fechou e que mudam o escopo de cards futuros: o áudio com Whisper (o CHANGELOG diz descartado, a memória do projeto diz o contrário), se o WhatsApp será só por links `wa.me` ou pela API oficial, se o painel sai do runtime do Claude para uma interface própria (as diretrizes de 17/12 já apontam que sim), e a divisão da memória-modelo em memória curta mais módulos.
- **Entregáveis:** `docs/adr/0004-decisoes-do-inventario.md`.
- **Aceite:**
  1. O ADR registra a decisão de cada um dos quatro itens, sem "a definir".
  2. Cada decisão cita os cards que ela habilita ou descarta (por exemplo, ARQ-12 e ARQ-15).
  3. Itens descartados são marcados no `plano.md` (por exemplo, CO-041).
- **Depende de:** DEC-01
- **Desbloqueia:** ARQ-12, ARQ-15
- **Esforço:** P
- **Agente-pronto:** não
- **Risco:** baixo

### HAR-01 — Importar o baseline e consertar o que o zip traz quebrado
- **Fase:** F0
- **Origem:** HAR-01, PRD-01, ARQ-01 (parte), roadmap A0.1 e A0.5
- **Resumo:** Cria o repositório a partir do zip **as is**, com varredura antes do primeiro push, um único commit de baseline e uma tag. Em seguida, um PR corrige os symlinks quebrados de `.claude/skills`.
- **Entregáveis:** commit `baseline` + tag `baseline-AAAA-MM-DD`; `.claude/skills/*` apontando para `../../core/skills/*`; `docs/harness.md` com a origem do baseline.
- **Aceite:**
  1. `python3 -I ferramentas/aplicar.py varrer` sai 0 no baseline antes do push.
  2. `git ls-files | grep -E 'privado.yaml|^data/|^saida/|\.env$'` não devolve nada.
  3. `for l in .claude/skills/*; do test -e "$l/SKILL.md"; done` sai 0.
  4. `scripts/checar.sh` termina verde num clone novo.
  5. A tag `baseline-*` existe e o clone cai na `main`.
- **Depende de:** DEC-01
- **Desbloqueia:** HAR-02, HAR-03, QSE-02
- **Esforço:** P
- **Agente-pronto:** parcial — criar o repositório e dar o push são do humano.
- **Risco:** baixo — o zip pode conter dado real; por isso a varredura vem antes.

### HAR-02 — Templates, CODEOWNERS, `ci-ok` e fluxo de merge
- **Fase:** F0
- **Origem:** HAR-02, ARQ-01 (parte)
- **Resumo:** Padroniza como um card entra e sai: issue de card, PR com as 7 perguntas da diretriz, check agregador e dono obrigatório nas áreas sensíveis. Cobre o caso de plano sem proteção de branch (CO-005).
- **Entregáveis:** `.github/ISSUE_TEMPLATE/card.yml`; `.github/PULL_REQUEST_TEMPLATE.md`; `.github/CODEOWNERS`; job `ci-ok` agregador; `docs/fluxo-git.md`.
- **Aceite:**
  1. PR de teste exibe o template com as 7 perguntas.
  2. PR de teste com ruff quebrado deixa `ci-ok` vermelho.
  3. `tests/test_codeowners.py` verifica que `harness/`, `.claude/`, `.github/`, `core/` e `docs/diretrizes-*` têm dono.
  4. `docs/fluxo-git.md` descreve "nunca push na main" e o plano B sem proteção de branch.
- **Depende de:** HAR-01
- **Desbloqueia:** HAR-09, PRD-02, QSE-01, QSE-03
- **Esforço:** P
- **Agente-pronto:** sim
- **Risco:** baixo

### QSE-01 — Gates de qualidade: cobertura, tipos e paridade local/CI
- **Fase:** F0
- **Origem:** QSE-01
- **Resumo:** O CI hoje roda validar, unittest e ruff. Acrescenta cobertura e tipos, e garante que `scripts/checar.sh` e o CI executam a mesma lista de comandos. Mantém `unittest`; o pytest só entra como executor se não exigir reescrever testes.
- **Entregáveis:** jobs `cobertura` e `tipos` no CI; `[tool.coverage]` e configuração de tipos em `pyproject.toml`; `tests/test_paridade_ci.py`.
- **Aceite:**
  1. A cobertura atual é **medida e registrada** em `docs/metricas/baseline.md`; o piso do CI é esse valor e só pode subir (meta: 85% de linhas, 90% nos módulos de negócio e segurança).
  2. Erro de tipo em `src/condoos/repositorio.py` falha o job `tipos`.
  3. O teste de paridade falha se `checar.sh` e o CI divergirem em um comando.
  4. `ci-ok` depende dos jobs novos; tempo total do CI ≤ 10 min.
- **Depende de:** HAR-02
- **Desbloqueia:** ARQ-02, HAR-05, QSE-02, QSE-04, QSE-06, QSE-07, QSE-08
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio — limiar só global dá falsa segurança; por isso o piso por módulo.

### QSE-02 — Varredura de segredos, dados pessoais e nomes proibidos
- **Fase:** F0
- **Origem:** QSE-02, HAR-04 (parte), A0.8
- **Resumo:** Amplia `validar` e o pré-commit: segredo, PII real e nomes de condomínio, administradora e pessoas em `core/` e `src/`. A lista de proibidos fica **fora** do repositório.
- **Entregáveis:** `.gitleaks.toml`; regra `nomes_proibidos` em `ferramentas/aplicar.py` (lê variável de ambiente ou `privado.yaml`); `tests/test_varredura.py`.
- **Aceite:**
  1. Commit com token falso é recusado local e no CI.
  2. Arquivo em `core/` com nome proibido de teste falha `validar`; o mesmo nome em `condominios/` passa.
  3. CPF ou telefone sintético fora de `condominios/_exemplo` falha.
  4. O histórico completo importado é varrido com 0 achados, ou os achados estão listados e tratados.
  5. Dispensa só com comentário `allow:` e motivo, listada no relatório.
- **Depende de:** HAR-01, QSE-01
- **Desbloqueia:** ARQ-04, HAR-04, QSE-08
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** baixo — se achar segredo no histórico, a rotação é humana.

### HAR-03 — `settings.json` e permissões mínimas do agente
- **Fase:** F0
- **Origem:** HAR-03
- **Resumo:** Define a postura padrão do Claude Code no projeto: o que lê, o que escreve e o que nunca acessa. Conectores de produção (Gmail, Drive, Sheets) ficam desligados no ambiente de desenvolvimento.
- **Entregáveis:** `.claude/settings.json` (allow/deny); `.claude/rules/seguranca.md`; `.gitignore` com `settings.local.json`.
- **Aceite:**
  1. `tests/harness/test_settings.py` verifica `deny` para `privado.yaml`, `.env*`, `data/**`, `saida/**` e `git push*`.
  2. O mesmo teste falha se o arquivo habilitar MCP de Gmail, Drive ou Sheets.
  3. JSON válido e sem caminho absoluto.
  4. Em sessão nova, ler `privado.yaml` é negado (evidência no PR).
- **Depende de:** HAR-01
- **Desbloqueia:** HAR-04
- **Esforço:** P
- **Agente-pronto:** sim
- **Risco:** médio — permissão frouxa vaza; apertada demais trava o fluxo.

### HAR-04 — Hooks de segurança e genericidade
- **Fase:** F0
- **Origem:** HAR-04
- **Resumo:** Implementa em código `guarda_segredos`, `guarda_genericidade`, `guarda_destrutivo` e `trava_producao`, cada um com teste "JSON de entrada → exit 2". O modelo não contorna porque a regra roda fora dele, e o CI repete as mesmas checagens.
- **Entregáveis:** `harness/hooks/guarda_*.py`, `trava_producao.py`; `harness/tests/test_hooks_seguranca.py`; registro em `.claude/settings.json`.
- **Aceite:**
  1. Escrita em `condominios/x/privado.yaml` devolve exit 2 com mensagem.
  2. Edição em `src/` com nome proibido devolve exit 2; o mesmo texto em `condominios/` passa.
  3. `git push --force`, `rm -rf /` e `git push origin main` devolvem exit 2.
  4. Envio por MCP de Gmail ou `renderizar --producao` é bloqueado quando a instância não está em `producao`.
  5. 100% dos ramos de decisão dos hooks cobertos.
- **Depende de:** HAR-03, QSE-02
- **Desbloqueia:** HAR-05, QSE-03
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio — falso positivo trava o agente; falso negativo vaza.

### HAR-05 — Hooks de qualidade e gate de commit/CHANGELOG
- **Fase:** F0
- **Origem:** HAR-05
- **Resumo:** Feedback imediato a cada edição e bloqueio de commit sem `checar.sh` verde. A regra "mudou o núcleo, sobe VERSION e CHANGELOG" passa a ser imposta por código, e a regra "só documentação não sobe VERSION" também.
- **Entregáveis:** `harness/hooks/ruff_rapido.py`, `teste_par.py`, `pre_commit_gate.py`, `guarda_so_docs.py`; `harness/checa_nucleo.py` (também usado no CI).
- **Aceite:**
  1. Diff com `core/x.md` alterado e `VERSION` igual falha com "suba VERSION".
  2. `VERSION` subiu sem "Como aplicar" no CHANGELOG: falha.
  3. Diff só em `docs/` com `VERSION` alterado: falha.
  4. `git commit` com `checar.sh` vermelho é bloqueado (teste em repositório temporário).
  5. O CI roda `harness/checa_nucleo.py origin/main` e falha nos casos 1 e 2.
- **Depende de:** HAR-04, QSE-01
- **Desbloqueia:** ARQ-02, ARQ-04, HAR-06
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio

### QSE-03 — Auditoria da config de agentes e allowlist com hash
- **Fase:** F0
- **Origem:** QSE-03
- **Resumo:** Qualquer skill, hook, plugin ou MCP novo é lista fechada com hash. Um script audita a própria configuração dos agentes e barra permissões perigosas. O agente nunca altera o lock sozinho.
- **Entregáveis:** `ferramentas/auditar_agentes.py`; `.claude/allowlist.lock` (nome, versão, sha256); `docs/seguranca-agentes.md`; job `auditar-agentes`.
- **Aceite:**
  1. PR que adiciona MCP, plugin ou hook fora do lock falha o gate.
  2. `Bash(*)` irrestrito ou `dangerouslySkipPermissions` falha.
  3. Skill nova com instrução de rede ou execução externa é sinalizada.
  4. Mudança em `.claude/` exige o CODEOWNER.
- **Depende de:** HAR-04, HAR-02
- **Desbloqueia:** HAR-07, HAR-09, QSE-12
- **Esforço:** M
- **Agente-pronto:** parcial — o lock é aprovado por humano.
- **Risco:** alto — supply chain de skills e plugins.

### QSE-04 — SAST, dependências, SBOM e lockfile com hashes
- **Fase:** F0
- **Origem:** QSE-04
- **Resumo:** Fecha a cadeia de suprimentos do pacote: análise estática, CVEs, SBOM e instalação reprodutível, com Actions fixadas por SHA.
- **Entregáveis:** `.github/workflows/seguranca.yml`; `requirements.lock` com hashes; `scripts/sbom.sh`; `docs/excecoes-seguranca.md`.
- **Aceite:**
  1. Dependência com CVE alta falha o job (provado em branch de teste).
  2. `pip install --require-hashes -r requirements.lock` reproduz o ambiente do CI.
  3. SBOM CycloneDX válido é gerado.
  4. 0 achados altos do SAST, ou exceções datadas em `docs/excecoes-seguranca.md`.
  5. Todas as Actions fixadas por SHA.
- **Depende de:** QSE-01
- **Desbloqueia:** QSE-13
- **Esforço:** P
- **Agente-pronto:** sim
- **Risco:** baixo

### HAR-06 — Agentes, comandos e contextos mínimos
- **Fase:** F0
- **Origem:** HAR-06
- **Resumo:** Quatro agentes (planejador-card, implementador, revisor, revisor-seguranca) e cinco comandos (`/card`, `/verificar`, `/revisar`, `/retro`, `/fechar-card`), curtos e com orçamento de contexto medido. O revisor não tem permissão de escrita.
- **Entregáveis:** `.claude/agents/*.md`; `.claude/commands/*.md`; `.claude/contexts/{dev,review,pesquisa}.md`; `harness/novo_card.sh`; `harness/orcamento_contexto.py`.
- **Aceite:**
  1. `python3 harness/orcamento_contexto.py` imprime o total aproximado de tokens das descrições e sai 1 acima do limite (proposta: 3.000, ajustável no PR).
  2. `harness/novo_card.sh HAR-99` cria `../wt/HAR-99` na branch `card/HAR-99` e é idempotente.
  3. O agente `revisor` não tem Write nem Edit (teste de frontmatter).
  4. `/card` num card sem critérios de aceite recusa e lista o que falta.
- **Depende de:** HAR-05
- **Desbloqueia:** HAR-07, HAR-09, HAR-10
- **Esforço:** M
- **Agente-pronto:** parcial — calibrar os prompts exige olho humano.
- **Risco:** médio — descrições demais consomem contexto em toda sessão.

### HAR-07 — Telemetria do harness e auditoria da própria config no CI
- **Fase:** F0
- **Origem:** HAR-07
- **Resumo:** Registra as decisões dos hooks e roda no CI as mesmas verificações. O teste de auditoria falha para hook sem teste, symlink quebrado e frontmatter inválido.
- **Entregáveis:** `harness/hooks/trilha.py`; `harness/metrics/coletar.py`; `tests/harness/test_auditoria_config.py`; job `harness`.
- **Aceite:**
  1. `python3 harness/metrics/coletar.py --demo` produz JSON com as 8 métricas do harness (§8 do plano), sobre dados sintéticos.
  2. Criar um hook sem teste faz o teste de auditoria falhar.
  3. Symlink quebrado ou frontmatter inválido em skill ou agente falha.
  4. O job `harness` roda em menos de 2 minutos.
  5. `eventos.jsonl` está no `.gitignore` e só guarda nome do hook, decisão e caminho relativo.
- **Depende de:** HAR-06, QSE-03
- **Desbloqueia:** HAR-11, HAR-13, PRD-02
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** baixo

### PRD-02 — Baseline de métricas e backlog migrado para issues
- **Fase:** F0
- **Origem:** PRD-02
- **Resumo:** Converte os cards e os tickets CO-xxx abertos em issues com marcos, e registra o ponto zero das métricas de produto, para provar depois que o produto melhorou.
- **Entregáveis:** script de criação de issues a partir dos cards; `docs/metricas/baseline.md`; `condoos metricas <id>`.
- **Aceite:**
  1. Todo card deste plano tem uma issue (script compara e sai 0).
  2. Todo ticket CO-xxx aberto do `plano.md` está mapeado a um card ou marcado como descartado.
  3. `condoos metricas _exemplo` imprime as 7 métricas de produto (§8 do plano), com "sem dado" quando faltar.
  4. O baseline do Green está commitado e passa a varredura de dados pessoais.
- **Depende de:** HAR-02, HAR-07
- **Desbloqueia:** —
- **Esforço:** P
- **Agente-pronto:** sim
- **Risco:** baixo
