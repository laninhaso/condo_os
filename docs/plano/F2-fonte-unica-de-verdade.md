# Fase F2 — Fonte única de verdade

**Objetivo:** o banco do motor passa a ser o dono dos dados; Google Sheets vira espelho somente leitura; as integrações ganham portas testáveis; o merge fica semi-automático.
**Saída da fase:** apagar o espelho e regerar produz o mesmo conteúdo; nenhum job conhece Gmail, Drive ou Sheets diretamente.
Tudo que toca os dados reais do Green exige modo sombra e aprovação da síndica.

### DEC-02 — Chave de tenant e momento do Postgres (ADR)
- **Fase:** F2
- **Origem:** ARQ (ADRs), QSE-10, roadmap A1.2
- **Resumo:** Os relatórios divergem. O roadmap original (A1.2) e QSE-10 propõem `condominio_id` em toda tabela agora. A arquitetura recomenda manter **um banco por condomínio** com guarda `meta.tenant_id` (ARQ-03) e adiar a coluna para quando houver Postgres compartilhado. **Recomendação deste plano: a da arquitetura**, porque o isolamento por estrutura é mais forte que por filtro e a coluna agora seria custo sem benefício. É o ponto de menor reversibilidade do esquema, por isso a decisão é do dono.
- **Entregáveis:** `docs/adr/0002-chave-de-tenant.md` com a opção escolhida, a prova de conceito em `_exemplo` e o gatilho para revisitar.
- **Aceite:**
  1. O ADR registra as três opções (banco por tenant, schema por tenant, coluna com RLS) e a escolhida.
  2. O ADR define o gatilho numérico para revisitar (por exemplo, nº de condomínios ou necessidade de concorrência) e quem decide.
  3. Se a escolha for "coluna agora", QSE-10 deixa de ser condicional e é agendado antes de ARQ-06.
- **Depende de:** ARQ-03
- **Desbloqueia:** ARQ-06, ARQ-16, QSE-10
- **Esforço:** P
- **Agente-pronto:** não
- **Risco:** alto — ponto de não retorno do esquema.

### ARQ-09 — Portas `ProvedorEmail` e `Armazenamento`
- **Fase:** F2
- **Origem:** ARQ-09, CO-031
- **Resumo:** Formaliza o ponto de e-mail e de documentos. Cada porta nasce com duas implementações (real e falsa em memória) e uma suíte de contrato que as duas passam. Só entra interface com duas implementações ou uma falsa para teste.
- **Entregáveis:** `src/condoos/portas.py`; `src/condoos/conectores/gmail.py` (com shim do `gmail.py` atual); `src/condoos/conectores/memoria.py`; fábrica em `tarefas.py`; armazenamento local com Drive como plugin.
- **Aceite:**
  1. `tests.test_fase1` roda sem rede usando só a falsa.
  2. Nenhum job importa `gmail` diretamente (teste estático de ARQ-04).
  3. A falsa e a real passam o mesmo teste de contrato (a real em modo opt-in).
  4. O armazenamento local grava anexos com permissão 600/700.
  5. Nenhuma credencial em log ou mensagem de erro.
- **Depende de:** ARQ-04
- **Desbloqueia:** ARQ-08, ARQ-12
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** baixo

### ARQ-13 — Portas `Administradora` e `ProvedorIA`
- **Fase:** F2
- **Origem:** ARQ-13, CO-043
- **Resumo:** Tira a administradora de `model_extra` e dá a ela um contrato com três implementações reais: PDF por e-mail, portal automatizado e manual. Formaliza o `llm.Backend` existente em `ProvedorIA` com registro de origem, modelo, tokens e resultado. Formaliza a independência da Prosind e dos provedores de IA.
- **Entregáveis:** `src/condoos/conectores/administradora_*.py`; `src/condoos/ia.py`; tabela `ia_chamadas` com migração; bloco `administradora` tipado em `config.py`; implementação nativa para Anthropic além da compatível com OpenAI.
- **Aceite:**
  1. As 3 implementações de `Administradora` passam o mesmo teste de contrato.
  2. Teste estático: nenhum nome de administradora em variável, regra ou módulo essencial; só em config ou em conector identificado.
  3. Toda chamada de IA grava origem, modelo, tokens e resultado; saída inválida é rejeitada e registrada.
  4. Com a IA desligada, `tests.test_sem_llm` continua passando.
  5. `anonimizar` é aplicado em 100% dos prompts (teste).
- **Depende de:** ARQ-04
- **Desbloqueia:** ARQ-12, QSE-11, QSE-12
- **Esforço:** G
- **Agente-pronto:** sim
- **Risco:** médio

### ARQ-06 — Tabelas que faltam, inclusive cadastro de unidades
- **Fase:** F2
- **Origem:** ARQ-06, roadmap A1.1 e A1.6
- **Resumo:** Traz para o banco o que hoje só existe em planilha: Melhorias, Histórico financeiro, Registro de documentos, Alertas emitidos, Execuções e o cadastro de unidades (hoje `Inadimplencia.unidade` é texto solto), sem dado pessoal de morador.
- **Entregáveis:** classes em `modelos.py`; migrações `0007` em diante; `tests/test_esquema_vs_planilhas.py`.
- **Aceite:**
  1. Cada aba descrita em `core/planilhas/*.md` tem tabela correspondente (teste de paridade de colunas).
  2. As migrações sobem de N-1 para N preservando contagens (QSE-08).
  3. Nenhuma tabela nova tem exclusão; o que sai de uso muda de status.
  4. Upsert idempotente por chave de negócio.
  5. Nenhum campo de nome de morador, CPF ou telefone de morador.
- **Depende de:** ARQ-03, QSE-08, QSE-09, DEC-02
- **Desbloqueia:** ARQ-07, ARQ-11, PRD-11
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio — o esquema não se desfaz com facilidade; um PR por tabela.

### ARQ-07 — Importador completo e idempotente, com relatório de diferenças
- **Fase:** F2
- **Origem:** ARQ-07, roadmap A1.3
- **Resumo:** Amplia `importador.py`, que hoje cobre parte, para importar todas as abas atuais. Reimportar não duplica, e o relatório mostra o que difere entre planilha e banco.
- **Entregáveis:** `importador.py` ampliado; `condoos importar <id> --relatorio`; fixtures CSV em `_exemplo`; `tests/test_importador_completo.py`.
- **Aceite:**
  1. Importar duas vezes seguidas dá zero criações na segunda.
  2. O relatório lista linhas só na planilha, só no banco e com campo divergente, sem valores pessoais.
  3. Data ou valor em formato brasileiro inválido vira aviso e não derruba o lote.
  4. Cada linha importada gera `Auditoria` com `origem=importacao`.
- **Depende de:** ARQ-06
- **Desbloqueia:** ARQ-08, PRD-04
- **Esforço:** M
- **Agente-pronto:** sim
- **Risco:** médio — com dados reais do Green exige sombra e aprovação.

### ARQ-08 — Espelho banco → Sheets somente leitura
- **Fase:** F2
- **Origem:** ARQ-08, roadmap A1.4, CO-027
- **Resumo:** O Sheets vira projeção do banco. A porta `PlanilhaEspelho` tem duas implementações: Google Sheets (conector identificado) e arquivos locais (testes e plano B). O espelho é apagável e reconstruível, o que tira a regra de negócio da planilha.
- **Entregáveis:** `src/condoos/espelho.py`; `src/condoos/conectores/sheets.py`; job `espelho`; abas novas, separadas das de produção.
- **Aceite:**
  1. Apagar o espelho e gerar de novo produz conteúdo idêntico (hash por aba).
  2. Nenhuma escrita vai para abas fora do prefixo do espelho (teste com falso).
  3. Sem credencial, o job avisa e segue.
  4. Idempotente por `(job, chave)`.
- **Depende de:** ARQ-07, ARQ-09
- **Desbloqueia:** PRD-04
- **Esforço:** M
- **Agente-pronto:** parcial
- **Risco:** médio

### PRD-04 — Congelar a escrita manual em planilha: banco como fonte única
- **Fase:** F2
- **Origem:** PRD-04, roadmap A1.5
- **Resumo:** Ponto de virada da produção. Importa os dados reais do Green, compara, e só então a planilha passa a ser espelho. Decisão e data combinadas com a síndica; reversível por backup.
- **Entregáveis:** relatório de diferenças da importação real; ata de aprovação da síndica; data de congelamento; procedimento de reversão em `docs/runbooks/`.
- **Aceite:**
  1. O relatório da importação real mostra 0 divergência não explicada, revisada pela síndica.
  2. O backup pré-congelamento foi restaurado com sucesso num ambiente limpo (QSE-09).
  3. A aprovação da síndica está registrada com data.
  4. Depois do congelamento, a planilha é regerada pelo espelho e bate com o banco (hash).
- **Depende de:** ARQ-07, ARQ-08, QSE-09
- **Desbloqueia:** PRD-05, PRD-08
- **Esforço:** M
- **Agente-pronto:** não — toca produção.
- **Risco:** alto

### HAR-12 — Fila de merge e auto-merge condicionado
- **Fase:** F2
- **Origem:** HAR-12
- **Resumo:** O merge acontece sozinho quando as condições objetivas estão verdes, e o humano só entra nos cards de risco alto e nas áreas sensíveis. Serial por rebase.
- **Entregáveis:** `.github/workflows/merge.yml`; rótulos `pronto` e `risco-alto`; `docs/fluxo-git.md` atualizado.
- **Aceite:**
  1. PR de teste com `ci-ok` verde, revisão aprovada e rótulo `pronto` é mesclado sem intervenção.
  2. PR com `risco-alto`, ou que toque `harness/`, `core/` ou `.github/`, nunca é mesclado sem o CODEOWNER (teste negativo).
  3. Dois PRs prontos são mesclados em série; o segundo rebaseia e reexecuta o CI antes.
  4. Se a proteção de branch existir, `ci-ok` consta como check obrigatório.
- **Depende de:** HAR-09, HAR-10, DEC-01
- **Desbloqueia:** —
- **Esforço:** M
- **Agente-pronto:** parcial
- **Risco:** alto — auto-merge errado afeta a `main`; só liga se DEC-01 autorizar.

### HAR-13 — Evals de skills e prompts críticos
- **Fase:** F2
- **Origem:** HAR-13
- **Resumo:** Casos dourados com checagem por código para as 4 skills de `core/skills`, o planejador e o revisor. Queda de pontuação bloqueia a mudança no harness.
- **Entregáveis:** `harness/evals/<nome>/casos.yaml` e `rodar.py`; workflow semanal; `baseline.json`.
- **Aceite:**
  1. `rodar.py --offline` valida o formato dos casos sem chamar modelo e roda no CI comum.
  2. Pelo menos 5 casos por skill, todos com checagem determinística (regex, esquema JSON ou teste de arquivo).
  3. Queda maior que 10% contra o baseline faz o job sair 1.
  4. O custo da execução fica registrado.
- **Depende de:** HAR-07, HAR-11
- **Desbloqueia:** HAR-15, QSE-12
- **Esforço:** G
- **Agente-pronto:** parcial — os casos dourados precisam de dono de domínio.
- **Risco:** médio — avaliações não determinísticas geram instabilidade.
