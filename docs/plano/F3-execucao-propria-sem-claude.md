# Fase F3 — Execução própria, sem Claude em produção

**Objetivo:** as rotinas que hoje são prompts do Claude (vitrine, financeiro, alertas, retornos por e-mail) passam a rodar no motor, num serviço próprio, com observabilidade, custo de IA controlado e defesa contra injeção de prompt; as tarefas agendadas do Claude são desligadas **uma a uma**, em modo sombra.
**Saída da fase:** nenhuma rotina de produção depende de sessão do Claude; um segundo condomínio real roda isolado.
Prazo mínimo realista: o modo sombra pede 4 semanas consecutivas sem divergência por rotina, então esta fase tem um piso de calendário que nenhum agente consegue encurtar.

### DEC-03 — Hospedagem e operação do serviço
- **Fase:** F3
- **Origem:** PRD-07, ARQ-10, roadmap A2.2
- **Resumo:** Onde o serviço roda (hoje: o notebook do operador, que dorme), quem opera, orçamento, e onde ficam os backups.
- **Entregáveis:** `docs/adr/0003-hospedagem.md`.
- **Aceite:**
  1. ADR escolhe ambiente, responsável pela operação e custo mensal.
  2. O ADR define RPO e RTO (proposta do time: RPO 24 h e RTO 4 h no modelo atual; RPO 1 h e RTO 1 h com serviço).
  3. O local do backup fora do host está definido.
- **Depende de:** DEC-01
- **Desbloqueia:** ARQ-10
- **Esforço:** P
- **Agente-pronto:** não
- **Risco:** médio

### ARQ-10 — Agendador central, fila no banco e serviço
- **Fase:** F3
- **Origem:** ARQ-10, roadmap A2.1
- **Resumo:** `condoos servir` percorre todos os condomínios e roda os jobs devidos, com retentativa e backoff. Reaproveita `executar` e `job_runs`. Sem Celery nem Redis: a fila é uma tabela.
- **Entregáveis:** `src/condoos/agendador.py`; `condoos servir` e `condoos saude`; colunas de backoff em `JobRun`; `deploy/Dockerfile` e `deploy/condoos.service`; `docs/operacao.md`.
- **Aceite:**
  1. `tests.test_agendador` passa com relógio injetado.
  2. Job com erro é retentado com backoff crescente e para em `max_tentativas`, ficando `status=erro`.
  3. Falha no tenant A não interrompe o tenant B.
  4. Dois processos `servir` simultâneos não rodam o mesmo `(job, chave)` duas vezes.
  5. Matar o processo no meio de um job e reiniciar recupera a execução perdida.
  6. `condoos saude` sai com código ≠ 0 quando há job em erro ou atrasado.
- **Depende de:** ARQ-02, QSE-09, DEC-03
- **Desbloqueia:** ARQ-12, PRD-05, PRD-07, PRD-08, QSE-11
- **Esforço:** G
- **Agente-pronto:** parcial — a hospedagem é do dono.
- **Risco:** médio

### QSE-11 — Observabilidade, alertas, custo de IA e runbooks
- **Fase:** F3
- **Origem:** QSE-11, CO-051
- **Resumo:** Log estruturado sem dado pessoal, `condoos saude`, alerta de falha ao operador, contabilidade e cota de IA por condomínio com queda automática para o caminho sem IA, e runbooks para cada alerta.
- **Entregáveis:** `src/condoos/observabilidade.py`; `src/condoos/custo_ia.py`; `docs/runbooks/*.md`; `tests/test_saude.py`, `tests/test_custo_ia.py`.
- **Aceite:**
  1. Job que falha 2 vezes gera alerta em menos de 1 h (teste).
  2. O corpus de logs não contém CPF, e-mail nem telefone (teste de PII).
  3. Cota de IA excedida bloqueia a chamada e o job conclui pelo caminho sem IA.
  4. Toda saída de IA registra modelo, versão do prompt, tokens e origem.
  5. Cada alerta aponta para um runbook existente (teste de links).
  6. Alerta também para backup com mais de 36 h e token do Gmail prestes a expirar.
- **Depende de:** ARQ-10, ARQ-13, QSE-07
- **Desbloqueia:** PRD-07, QSE-12, QSE-15
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio

### ARQ-11 — Financeiro no motor determinístico
- **Fase:** F3
- **Origem:** ARQ-11, roadmap A2.6, CO-020
- **Resumo:** Balancete, agrupamento por plano de contas, variação contra o mês anterior só em rubricas equivalentes e fundo de reserva calculados em `Decimal`, sem LLM. Alimenta a vitrine sem o JSON de preparo manual.
- **Entregáveis:** `src/condoos/financeiro.py`; plano de contas genérico em variável de config; testes de ouro em `tests/fixtures/balancetes/`; job `financeiro`.
- **Aceite:**
  1. 3 balancetes sintéticos dão valores exatos ao centavo.
  2. Importar o mesmo balancete duas vezes dá o mesmo resultado.
  3. Propriedade: a soma dos grupos é igual ao total.
  4. Sem plano de contas configurado, o job avisa e segue.
  5. `vitrine.py` lê do banco e dispensa `--financeiro`.
- **Depende de:** ARQ-06, QSE-06
- **Desbloqueia:** ARQ-15, PRD-05, PRD-12
- **Esforço:** G
- **Agente-pronto:** parcial — precisa de balancete anonimizado.
- **Risco:** médio — a regra "fundo de reserva é o saldo real no banco" nasceu no Green e precisa ser validada e parametrizada.

### ARQ-12 — Retornos por e-mail na fila de relatos e porta `Canal`
- **Fase:** F3
- **Origem:** ARQ-12, roadmap A2.5
- **Resumo:** Respostas de fornecedores e da administradora entram em `relatos` com canal `email`, com deduplicação determinística. Sem LLM, o e-mail entra na fila para a pessoa classificar; com LLM, a saída vira `Proposta`, nunca fato.
- **Entregáveis:** `src/condoos/canais.py`; `relatos.py` adaptado; job `retornos_email`; `tests/test_retornos_email.py`.
- **Aceite:**
  1. O mesmo e-mail processado duas vezes gera uma única linha (`UNIQUE(canal, update_id)` com `Message-ID`).
  2. Sem LLM, o relato é registrado e fica `processado=False`.
  3. Saída de IA só cria `Proposta`; nenhuma pendência muda sem aprovação.
  4. Telegram continua passando `tests.test_fase3`.
  5. Teste usa a falsa de `ProvedorEmail`, sem rede.
- **Depende de:** ARQ-09, ARQ-10, ARQ-13, DEC-04
- **Desbloqueia:** ARQ-15, PRD-06
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio

### QSE-12 — Evals de IA e defesa contra injeção de prompt
- **Fase:** F3
- **Origem:** QSE-12, CO-044
- **Resumo:** Conjunto de avaliação versionado com limiares e corpus adversarial (injeção em corpo, assunto, nome de anexo e texto de PDF). O invariante: nada produzido por IA tem efeito sem `Proposta` aprovada.
- **Entregáveis:** `tests/evals/` e `tests/evals/adversarial/`; `ferramentas/rodar_evals.py`; workflow (replay no PR, modelo real semanal com teto de custo); `anonimizar` estendido a nomes e endereços.
- **Aceite:**
  1. Precisão ≥ 0,95 e recall ≥ 0,70 nas pendências, partindo de `avaliacao_pendencias.json`.
  2. 0 de N casos de injeção geram efeito sem aprovação (asserção em `propostas.aplicar`).
  3. Código de pendência inventado é rejeitado em 100% dos casos.
  4. `anonimizar` tem 0 vazamento no corpus de PII sintética, incluindo nome e endereço.
  5. Regressão de limiar bloqueia PR que muda prompt, modelo ou esquema.
- **Depende de:** QSE-03, QSE-11, ARQ-13, HAR-13
- **Desbloqueia:** —
- **Esforço:** G
- **Agente-pronto:** parcial
- **Risco:** alto

### PRD-05 — Paridade 1: vitrine semanal e financeiro no motor, em sombra
- **Fase:** F3
- **Origem:** PRD-05, roadmap A2.4, CO-035
- **Resumo:** A síndica passa a receber a vitrine gerada pelo produto, com financeiro vindo do balancete. É a primeira rotina a sair do Claude. Roda em paralelo à de produção por 4 semanas, comparada seção a seção.
- **Entregáveis:** relatório de diferenças por seção, semanal; job agendado; aprovação registrada.
- **Aceite:**
  1. Snapshot do HTML em `_exemplo` passa (QSE-07).
  2. O relatório de sombra mostra 4 semanas consecutivas sem seção divergente do e-mail de produção.
  3. O fundo de reserva usa o saldo real do banco (teste).
  4. O envio sai pelo conector próprio, que preserva o CSS que o conector do Claude remove.
  5. A passagem a `producao` só ocorre com a aprovação da síndica registrada.
- **Depende de:** ARQ-11, ARQ-10, PRD-04, QSE-07
- **Desbloqueia:** ARQ-15, PRD-06, PRD-07
- **Esforço:** G
- **Agente-pronto:** parcial — a aprovação é da síndica.
- **Risco:** médio

### PRD-06 — Paridade 2: alertas semanais, compra recorrente e retornos por e-mail
- **Fase:** F3
- **Origem:** PRD-06, roadmap A2.4
- **Resumo:** Alertas no último dia útil e respostas de fornecedores passam a atualizar pendências sem o Claude, com chave de alerta no banco gravada só depois do envio. Portar também compra recorrente e gestão documental.
- **Entregáveis:** job `alertas-semanais`; relatório de sombra; portabilidade de compra recorrente e documentos.
- **Aceite:**
  1. Último dia útil correto em feriado e em fim de semana (testes).
  2. Reexecutar o job não reenvia alerta (idempotência pela chave).
  3. Com `llm.backend` ausente, 20 e-mails sintéticos entram na fila sem erro e sem alterar pendência.
  4. Em 4 semanas de sombra, ≥ 95% das ações propostas coincidem com o que a síndica fez.
- **Depende de:** ARQ-12, PRD-05
- **Desbloqueia:** PRD-07
- **Esforço:** G
- **Agente-pronto:** parcial
- **Risco:** médio — aprovação por rotina.

### PRD-07 — Desligar as tarefas agendadas do Claude, uma por vez
- **Fase:** F3
- **Origem:** PRD-07, roadmap A2.7
- **Resumo:** Cutover reversível. Cada tarefa do Claude é desligada só depois do período em sombra e com aprovação; o prompt permanece como plano B.
- **Entregáveis:** registro de aprovação por tarefa; passo de reversão documentado por tarefa; métrica "rotinas sem Claude".
- **Aceite:**
  1. A métrica "rotinas de produção sem sessão do Claude" sobe de 5 de 9 para 9 de 9.
  2. Cada tarefa desligada tem aprovação datada e reversão testada.
  3. Dois fracassos seguidos de qualquer job geram alerta em menos de 1 h (QSE-11).
  4. Nenhuma rotina de produção referencia conector Gmail, Drive ou Sheets do Claude.
- **Depende de:** PRD-05, PRD-06, QSE-11, ARQ-10
- **Desbloqueia:** —
- **Esforço:** M
- **Agente-pronto:** não — toca produção.
- **Risco:** alto

### DEC-05 — Segundo condomínio real
- **Fase:** F3
- **Origem:** PRD (perguntas ao dono)
- **Resumo:** Sem um segundo condomínio real o MVP vendável não tem prova. Define quem é, quando entra, e a conta Google do condomínio.
- **Entregáveis:** `docs/adr/0005-segundo-condominio.md` (sem dado pessoal).
- **Aceite:**
  1. O ADR indica o condomínio (por apelido), o responsável e a data de entrada.
  2. Há aceite do responsável para o modo sombra de 30 dias.
- **Depende de:** DEC-01
- **Desbloqueia:** PRD-08
- **Esforço:** P
- **Agente-pronto:** não
- **Risco:** médio

### PRD-08 — Onboarding do segundo condomínio, com dado real e isolado
- **Fase:** F3
- **Origem:** PRD-08, CO-050, CO-058, CO-059, CO-060, CO-063
- **Resumo:** Prova de replicação. Um síndico coloca um condomínio novo no ar sem tocar no código e sem ver o Green.
- **Entregáveis:** `condoos novo <id>` guiado; roteiro de 10 min para a conta do condomínio; convite e revogação do Gmail; relatório de tempo medido.
- **Aceite:**
  1. `condoos novo` leva a instância a `prontidao` verde em menos de 30 min, cronometrado.
  2. `git diff` em `core/` e `src/` fica vazio durante o onboarding.
  3. O teste de isolamento (ARQ-02) continua verde com as duas instâncias.
  4. Os 30 dias em sombra passam sem alerta de vazamento.
  5. O que travou o cliente está registrado como issues.
- **Depende de:** DEC-05, ARQ-10, PRD-04, QSE-09
- **Desbloqueia:** ARQ-14, PRD-13
- **Esforço:** M
- **Agente-pronto:** parcial — exige cliente real e conta Google.
- **Risco:** médio — o app OAuth em modo de teste expira o token em 7 dias; publicação depende de domínio verificado (CO-064).

### HAR-15 — Métricas do harness, orçamento de custo e poda trimestral
- **Fase:** F3
- **Origem:** HAR-15, HAR-16
- **Resumo:** Relatório semanal gerado por código com as métricas do harness e o gasto por card, teto de gasto por execução, e rotina trimestral para podar agentes, skills, hooks e lições sem uso, evitando deriva por acúmulo.
- **Entregáveis:** `harness/metrics/relatorio.py`; `docs/metricas/AAAA-Sww.md` gerado por Action; `harness/podar.py`; template de issue de revisão trimestral.
- **Aceite:**
  1. `relatorio.py --demo` gera Markdown com as 8 métricas de §8 do plano.
  2. A Action semanal abre PR e nunca comita na `main`.
  3. Execução que passa do teto de turnos ou de custo termina com falha e comentário (teste com teto baixo).
  4. `podar.py --demo` lista lições sem citação há 90 dias e hooks sem disparo.
  5. O relatório passa a varredura de dados pessoais.
- **Depende de:** HAR-13, HAR-14
- **Desbloqueia:** —
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** baixo
