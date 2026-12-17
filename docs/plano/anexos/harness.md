# Anexo — Harness de construção (Engenheiro de Harness/DevEx)

Cards HAR-xx em `docs/plano/F*.md`. **Princípio: o modelo sugere, o código decide.** O hook local dá feedback rápido; o CI é a autoridade, porque hook local pode ser contornado. Tudo abaixo é **proposta**: nada foi aplicado em `.claude/` nem em `settings.json` por este plano.

## Desenho de `.claude/` e correlatos

```
CLAUDE.md          enxuto (<120 linhas), aponta para rules/, não duplica
.claude/
  settings.json    permissões allow/deny + hooks + env (versionado); settings.local.json ignorado
  agents/          só 4: planejador-card, implementador, revisor, revisor-seguranca
  skills/          symlinks corrigidos para core/skills + skills de desenvolvimento (card, retro)
  commands/        /card /verificar /revisar /retro /fechar-card
  rules/           regras curtas por caminho (src/**, core/**, tests/**)
  contexts/        dev.md, review.md, pesquisa.md
  lessons/         lições versionadas
harness/           hooks/*.py (stdlib, testáveis), tests/, evals/, metrics/
docs/cards, docs/retros, docs/harness.md
```

Agentes: o **planejador** transforma card em passos e responde as 7 perguntas (somente leitura); o **implementador** faz TDD em worktree, com `_exemplo` nos testes; o **revisor** roda em contexto novo, sem o raciocínio do implementador, e não tem Write nem Edit; o **revisor-seguranca** só entra quando o diff toca `cofre`, `seguranca`, `gmail`, `llm` ou workflows.

## Hooks determinísticos

| Evento | Hook | Regra |
|---|---|---|
| PreToolUse | `guarda_segredos` | Bloqueia escrita, leitura e `cat` de `privado.yaml`, `.env*`, tokens, `data/`, `saida/`, `*.db`, e `git add -f` desses caminhos |
| PreToolUse | `guarda_genericidade` | Em `src/`, `core/` e `tests/`, bloqueia nomes da lista proibida (a lista fica fora do Git; o CI confere por hash) |
| PreToolUse | `guarda_destrutivo` | Bloqueia `rm -rf` fora de worktree, `git push --force`, `reset --hard` na main, push na main, rede fora da allowlist |
| PreToolUse | `trava_producao` | Bloqueia escrita por MCP de Gmail, Drive e Sheets e qualquer envio real; a instância precisa estar em `rascunho` ou `sombra` |
| PostToolUse | `ruff_rapido`, `teste_par` | Feedback por arquivo editado; avisa se o módulo não tem teste |
| PreToolUse `git commit` | `pre_commit_gate`, `guarda_so_docs` | Roda `checar.sh`; se `core/` mudou exige VERSION maior, CHANGELOG com "Como aplicar" e `versao_core`; se o diff é só `docs/`, proíbe mexer em VERSION |
| Stop | `parada_honesta` | Não deixa encerrar com `checar.sh` vermelho ou card sem evidência no PR |
| SessionStart | `contexto_card` | Injeta o card ativo, a branch, as últimas 5 lições e o estado do `checar.sh`, em menos de 40 linhas |
| (todos) | `trilha` | Registra a decisão em `eventos.jsonl` (ignorado pelo Git; só nome do hook, decisão e caminho relativo) |

`permissions.deny` cobre `Read(**/privado.yaml)`, `Read(.env*)` e `Bash(git push*)`; o push acontece pela Action ou pelo humano. Um teste de auditoria lê `settings.json`, skills e agentes e falha para symlink quebrado, hook sem teste e permissão frouxa.

## Ciclo de self-improvement

1. **Coleta (código):** do `eventos.jsonl` e do CI saem números: bloqueios por hook, rodadas de CI até verde, retrabalho de revisão, tokens por card.
2. **Retro (agente), a cada PR:** o que travou? que erro se repetiu? que checagem manual poderia ser código?
3. **Lição:** `.claude/lessons/AAAA-NN-slug.md` com origem (PR), evidência, confiança (baixa, média, alta) e status (proposta, aceita, promovida, aposentada). A confiança é **contada** (sobe com 3 PRs distintos citando a mesma falha; cai após 30 dias sem citação). Nenhum LLM dá nota.
4. **Promoção, só com humano, em PR próprio:** na ordem de preferência, teste ou hook, regra em `rules/`, linha de skill, ou nada. O preferido é sempre mais código.
5. **Evals** de skills e prompts críticos, com checagem por código e baseline; queda acima de 10% bloqueia o PR do harness.
6. **Anti-deriva:** tetos de linhas no `CLAUDE.md` e em `rules/`, impostos por teste; nenhum agente edita `settings.json`, hooks, agentes, lock ou CODEOWNERS sem aprovação; revisão trimestral que aposenta o que não dispara; todo hook novo precisa de teste que reproduz a falha original; orçamento de tokens das descrições.

## Paralelismo, revisão e merge

Um card, um agente, um worktree (`git worktree add ../wt/ID -b card/ID`). O campo "arquivos tocados" é checado por sobreposição; se houver conflito, os cards são serializados. Começa com no máximo 3 agentes. A revisão roda como job separado, em sessão nova, vendo só diff, card e regras; o implementador nunca aprova a si mesmo. Sem proteção de branch (plano gratuito de repositório privado), o `ci-ok` agregador, o rótulo `pronto` e uma Action de auto-merge serial por rebase fazem o papel; humano aprova risco alto e qualquer mudança em `harness/`, `core/` e `.github/`.

## Actions que rodam Claude Code com segurança

Workflows separados (`ci.yml` sem segredos, `agente-card.yml`, `revisao.yml`). Gatilho: rótulo `agente-pronto` aplicado por quem tem escrita; **nunca** `pull_request_target` com checkout de fork; sem PR de fork. `permissions` mínimo; `contents: write` só em `card/*`; Actions fixadas por SHA; chave da API num Environment com limite de gasto e aprovação do dono; **sem acesso a Gmail, Drive, Sheets nem à administradora**, e as contas de teste ficam em outro Environment fora do alcance do agente; teto de turnos e de custo; timeout de 30 min; saída sempre em PR. Conteúdo de issue e PR é dado, não instrução; os hooks seguem ativos dentro da Action.

## Bootstrap do GitHub

1. Descompactar numa pasta nova; rodar `varrer` e `checar.sh` **antes** do `git init`.
2. `git init -b main`, um commit "baseline importado as is (VERSION x)", tag `baseline-AAAA-MM-DD`, sem reescrever o histórico depois.
3. Repositório privado vazio; push da main e da tag.
4. PR 1 (HAR-01) corrige symlinks e higiene; PR 2 (HAR-02) traz templates, CODEOWNERS e `ci-ok`.
5. Proteção de branch quando o plano permitir (CO-005); até lá, nunca push direto e `ci-ok` como único check.

## Orçamento e riscos
Decisões do dono: repositório público ou plano pago; teto mensal de API; autorização de auto-merge; guarda da lista de nomes proibidos (tudo em DEC-01).
