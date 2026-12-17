# Fase F1 — Fundação determinística e provas

**Objetivo:** transformar em teste o que as diretrizes afirmam (isolamento entre condomínios, "funciona sem LLM", "funciona sem administradora", domínio puro, escrita só via `Repositorio`), garantir migração e backup, e fechar o ciclo de aprendizado do harness com um piloto real.
**Saída da fase:** nenhuma afirmação das diretrizes depende de confiança; um card real foi feito pelo harness e gerou lições.
Nada aqui altera a produção do Green nem o comportamento do motor. Violações já existentes que os testes revelarem são **registradas** em `docs/roadmap-arquitetural.md`, não corrigidas no mesmo card.

### ARQ-02 — Isolamento entre condomínios provado
- **Fase:** F1
- **Origem:** ARQ-02, QSE-05, PRD-03 (parte), roadmap A0.2, CO-015
- **Resumo:** Dois condomínios sintéticos na mesma máquina; nenhum lê nem escreve no outro. Inclui ataques de caminho e de concorrência. É o card piloto do harness (ver HAR-14).
- **Entregáveis:** `tests/test_isolamento.py`; fixture `dois_tenants`; `condominios/_exemplo2/` sintético.
- **Aceite:**
  1. Escrever no tenant A deixa as contagens e o hash de **todas** as tabelas do B inalterados.
  2. `cid` com `../`, caminho absoluto ou symlink é recusado.
  3. `pasta_dados(a)` e `pasta_dados(b)` são disjuntas; a trava de A não bloqueia B; dois processos em A serializam.
  4. Uma mutação deliberada (cid compartilhado) faz o teste falhar de fato (prova de que o teste detecta).
  5. Cobre jobs, CLI, `painel` e `email_semanal`.
- **Depende de:** HAR-05, QSE-01
- **Desbloqueia:** ARQ-03, ARQ-10, HAR-14
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** baixo

### ARQ-04 — Provas de fronteira: sem LLM, sem administradora, domínio puro
- **Fase:** F1
- **Origem:** ARQ-04, HAR-08, PRD-03 (parte), roadmap A0.6 e A0.8, CO-026
- **Resumo:** Transforma as diretrizes 3, 4 e 5 em testes: fluxo semeado sem `llm.backend`, com `administradora.existe: false`, verificação estática de imports do domínio e de que nada escreve no banco fora de `Repositorio`.
- **Entregáveis:** `tests/test_sem_llm.py`; `tests/test_sem_administradora.py`; `tests/test_arquitetura.py` (varredura por AST); trocar `green-village` por `_exemplo` em `tests/` e em `scripts/check_fidelidade.py`.
- **Aceite:**
  1. `python3 -m unittest tests.test_sem_llm tests.test_sem_administradora` passa.
  2. O teste estático falha se `vencimentos`, `inadimplencia`, `conciliacao` ou `calendario` importar `gmail`, `llm`, `telegram` ou `playwright`.
  3. O teste estático falha se algo fora de `repositorio.py` chamar `session.add` ou `merge` em modelos de negócio.
  4. Nenhum teste novo referencia `green-village`; o Green fica só como regressão opcional.
  5. Violações preexistentes encontradas estão listadas no roadmap, sem correção no mesmo card.
- **Depende de:** HAR-05, QSE-02
- **Desbloqueia:** ARQ-09, ARQ-13, HAR-11, QSE-07
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** baixo

### QSE-06 — Propriedades para datas e dinheiro, e mutation testing
- **Fase:** F1
- **Origem:** QSE-06, CO-036
- **Resumo:** Cobre onde o erro custa mais: prazos, vencimentos e valores. A mutação mede se os testes de fato falham, importante porque o código será escrito majoritariamente por agentes.
- **Entregáveis:** `tests/propriedades/test_datas.py`, `test_dinheiro.py`, `test_inadimplencia_sem_nome.py`; configuração de mutação; workflow semanal.
- **Aceite:**
  1. Pelo menos 200 exemplos por propriedade, com semente registrada em caso de falha.
  2. As propriedades cobrem 29/fev, dia 31, virada de ano, feriado móvel e fim de semana.
  3. Nenhum `float` em caminho monetário (checagem estática).
  4. Escore de mutação ≥ 70% em `calendario`, `vencimentos`, `conciliacao` e `inadimplencia`.
  5. Mutante sobrevivente abre issue automaticamente.
- **Depende de:** QSE-01
- **Desbloqueia:** ARQ-11
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** baixo — `hypothesis` e a ferramenta de mutação entram só como dependência de desenvolvimento.

### QSE-07 — E2E semeado, golden do e-mail e do painel
- **Fase:** F1
- **Origem:** QSE-07, CO-030, CO-033
- **Resumo:** Um teste percorre semear → importar → semanal → e-mail → conferência, três vezes: completo, sem LLM e sem administradora. O golden só muda com aprovação humana.
- **Entregáveis:** `condoos semear <id>` mínimo sobre `_exemplo`; `tests/test_e2e_semanal.py`; `tests/golden/`; `scripts/atualizar_golden.sh` (exige `--aprovado-por`).
- **Aceite:**
  1. Remover uma seção do e-mail faz o teste falhar.
  2. Mudança no golden sem o rótulo `golden-approved` falha o CI.
  3. O fluxo roda com `llm.backend` vazio e `administradora.existe: false` e produz e-mail válido.
  4. Usa só `_exemplo`; execução ≤ 60 s.
- **Depende de:** ARQ-04, QSE-01
- **Desbloqueia:** PRD-05, QSE-11
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio — o `condoos semear` ainda não existe e precisa de dados sintéticos ricos.

### QSE-08 — Migração N-1→N testada e atualizador com rollback
- **Fase:** F1
- **Origem:** QSE-08, ARQ-05 (parte), CO-034, CO-053
- **Resumo:** Cada versão traz um dump do banco anterior; o CI sobe da N-1 para N e prova que nada se perde. Falha de atualização volta ao estado anterior.
- **Entregáveis:** `tests/migracao/dumps/` sintéticos; `tests/test_migracao.py`; `ferramentas/verificar_migracao.py`.
- **Aceite:**
  1. Contagens por tabela e `job_runs` idênticos após o upgrade.
  2. Uma migração que apaga linha faz o teste falhar.
  3. Falha injetada no meio restaura do backup pré-upgrade.
  4. Os dumps passam pela varredura de dados pessoais (QSE-02).
- **Depende de:** QSE-02, QSE-01
- **Desbloqueia:** ARQ-03, ARQ-06, QSE-10
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio

### ARQ-03 — Guarda de tenant e `Contexto` com ator e correlação
- **Fase:** F1
- **Origem:** ARQ-03
- **Resumo:** Grava a identidade do tenant no banco e falha se o banco aberto não pertencer ao `cid` pedido. Introduz `ator` e `correlacao` na `Auditoria`, que hoje só tem `origem` em texto. Prepara usuários e Postgres sem mudar a chave de tenant.
- **Entregáveis:** tabela `meta` e migração `0006`; validação em `Repositorio.__init__`; colunas `ator` e `correlacao`; `jobs.Contexto.ator`.
- **Aceite:**
  1. Abrir o banco de A com `cid=B` levanta erro (teste).
  2. A migração 0005→0006 preserva as contagens de todas as tabelas (usa QSE-08).
  3. Toda linha nova de `Auditoria` traz `ator` (`job:x`, `cli`, `telegram:<ref>`).
  4. Bancos existentes se atualizam no primeiro `migrar`.
- **Depende de:** ARQ-02, QSE-08
- **Desbloqueia:** ARQ-06, ARQ-14, DEC-02, QSE-09
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio — muda o formato da trilha de auditoria.

### QSE-09 — Backup cifrado e restauração testada
- **Fase:** F1
- **Origem:** QSE-09, ARQ-05 (parte), CO-014
- **Resumo:** `condoos backup` e `condoos restaurar` com backup online do SQLite, cifra, retenção e cópia fora do notebook. A restauração é exercitada automaticamente num drill.
- **Entregáveis:** `src/condoos/backup.py`; comandos na CLI; `docs/runbooks/restaurar.md`; workflow de drill mensal.
- **Aceite:**
  1. Restaurar reproduz contagens e `job_runs` e passa `PRAGMA integrity_check`.
  2. Backup sem a chave correta não abre (teste negativo).
  3. Arquivo de backup com permissão 600 e fora de pasta sincronizada.
  4. Retenção 7 diários, 4 semanais e 12 mensais aplicada em teste com relógio falso.
  5. A chave nunca aparece em log.
- **Depende de:** ARQ-03, DEC-01
- **Desbloqueia:** ARQ-06, ARQ-10, ARQ-16, PRD-04, PRD-08, QSE-14
- **Esforço:** M
- **Agente-pronto:** parcial — escolha e guarda da chave são humanas.
- **Risco:** alto — perda da chave.

### HAR-09 — Action de agente por card, com revisão em contexto novo
- **Fase:** F1
- **Origem:** HAR-09
- **Resumo:** Uma issue com o rótulo `agente-pronto` dispara um Claude Code isolado que abre PR numa branch `card/*`. Outra execução, em sessão nova, revisa o diff. Nada se mescla sozinho.
- **Entregáveis:** `.github/workflows/agente-card.yml` e `revisao.yml`; `harness/checar_workflows.py`; Environment `agentes` documentado.
- **Aceite:**
  1. O workflow só dispara se quem aplicou o rótulo tem permissão de escrita.
  2. `grep -R pull_request_target .github` não devolve nada; Actions fixadas por SHA; `harness/checar_workflows.py` sai 0.
  3. `permissions:` mínimo e `timeout-minutes` ≤ 30 nos jobs do agente.
  4. O ambiente do agente não tem segredo de Gmail, Drive, Sheets nem da administradora.
  5. Rodada de demonstração num card de risco baixo gera PR com a revisão como comentário.
- **Depende de:** HAR-02, HAR-06, QSE-03, DEC-01
- **Desbloqueia:** HAR-10, HAR-12, HAR-14
- **Esforço:** G
- **Agente-pronto:** parcial — segredos e Environment são do dono.
- **Risco:** alto — superfície de prompt injection; conteúdo de issue e PR é dado, nunca instrução.

### HAR-10 — Paralelismo por worktrees, conflito entre cards e Definition of Ready
- **Fase:** F1
- **Origem:** HAR-10
- **Resumo:** Permite até 3 cards simultâneos sem colisão. Cada card declara os arquivos que toca, e um script impede dois cards ativos de tocarem o mesmo arquivo.
- **Entregáveis:** `harness/conflito_cards.py`; `harness/dor.py`; campo `Arquivos tocados` no formato dos cards.
- **Aceite:**
  1. `conflito_cards.py A B` sai 1 e lista o arquivo quando há sobreposição, 0 caso contrário.
  2. `novo_card.sh` recusa criar o worktree se houver conflito com card ativo.
  3. `dor.py CARD` sai 1 e lista o que falta quando o card não cumpre a Definition of Ready.
  4. Três worktrees rodam `scripts/checar.sh` em paralelo sem interferência (log no PR).
- **Depende de:** HAR-06, HAR-09
- **Desbloqueia:** HAR-12, HAR-14
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** baixo

### HAR-11 — Retrospectiva por PR e lições versionadas
- **Fase:** F1
- **Origem:** HAR-11
- **Resumo:** É o ciclo de self-improvement. `/retro` gera a retrospectiva, a lição entra como proposta e a confiança é calculada por **contagem**, não por nota de modelo. Promover uma lição a teste, hook ou regra exige aprovação humana.
- **Entregáveis:** `.claude/lessons/` com formato e README; `harness/licoes.py` (validar, contar, listar, promover); `docs/retros/`.
- **Aceite:**
  1. `licoes.py validar` sai 1 para lição sem `origem`, `evidencia` ou `status` válido.
  2. `licoes.py promover` exige `aprovado_por` e o caminho de um artefato existente.
  3. A confiança vira "alta" com 3 PRs distintos citando a lição e cai após 30 dias sem citação (teste com datas simuladas).
  4. Alterar uma lição para `promovida` sem o CODEOWNER falha o CI.
- **Depende de:** HAR-07, ARQ-04
- **Desbloqueia:** HAR-13, HAR-14
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio — lição demais vira ruído.

### HAR-14 — Piloto: um card real feito de ponta a ponta pelo harness
- **Fase:** F1
- **Origem:** HAR-14
- **Resumo:** Executa ARQ-02 (ou outro card de risco baixo) pela Action de agente com os 7 checks e a revisão em contexto novo. Valida o harness com trabalho de verdade e produz as primeiras lições.
- **Entregáveis:** o PR do card piloto; `docs/retros/piloto.md`; ajustes de hooks, regras ou agentes que o piloto revelar.
- **Aceite:**
  1. O PR foi aberto pelo agente e mesclado com `ci-ok` verde.
  2. Zero violação de hook chegou ao CI (relatório de `coletar.py`).
  3. A retro registra pelo menos uma lição proposta e um ajuste de hook, regra ou teste aplicado.
  4. Tempo de ciclo, rodadas de CI e custo estão registrados e comparados ao orçamento do card.
- **Depende de:** ARQ-02, HAR-09, HAR-10, HAR-11
- **Desbloqueia:** HAR-15
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio
