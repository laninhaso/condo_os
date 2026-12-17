# Fase F5 — Escala e módulos novos

**Objetivo:** crescer sem reescrever: financeiro ampliado e governança, Postgres **somente se a medição pedir**, comercialização.
Os cards desta fase são deliberadamente menos detalhados: serão refinados quando F3 e F4 estiverem concluídas, com dados reais de uso e de custo.

### PRD-12 — Financeiro ampliado e governança
- **Fase:** F5
- **Origem:** PRD-12, roadmap A5.2, CO-046, CO-047
- **Resumo:** Contas a pagar, rateio e orçamento no motor, e entidades de assembleia, ata e deliberação, que hoje só existem como skill de prompt. A regra de 3 orçamentos vira regra parametrizada.
- **Entregáveis:** tabelas e regras determinísticas de rateio, orçamento e contas a pagar; entidades de governança; cotações com comparativo.
- **Aceite:**
  1. O rateio calcula ao centavo em testes de propriedade.
  2. A regra de N orçamentos é parametrizada por condomínio e aplicada em teste.
  3. A ata gerada por IA registra a origem e só se torna definitiva por aprovação humana.
  4. As instâncias reais continuam passando na regressão.
- **Depende de:** ARQ-15, ARQ-11
- **Desbloqueia:** PRD-13
- **Esforço:** G
- **Agente-pronto:** sim — módulo a módulo.
- **Risco:** médio

### QSE-10 — Chave de tenant no esquema (condicional)
- **Fase:** F5
- **Origem:** QSE-10, roadmap A1.2
- **Resumo:** Só executa se o ADR 0002 (DEC-02) escolher coluna com RLS, ou quando o Postgres compartilhado for adotado. `condominio_id` em toda tabela de negócio, com consulta sem escopo impossível pela API.
- **Entregáveis:** `tests/test_tenant_schema.py` (introspecção); migração única; escopo obrigatório no `Repositorio`.
- **Aceite:**
  1. A introspecção falha se uma tabela de negócio nova não tiver a coluna.
  2. Consulta sem escopo é impossível pela API.
  3. O teste de isolamento (ARQ-02) continua passando sobre o novo esquema.
  4. A migração N-1→N preserva ids, histórico e auditoria.
- **Depende de:** DEC-02, QSE-08, ARQ-14
- **Desbloqueia:** —
- **Esforço:** G
- **Agente-pronto:** parcial
- **Risco:** alto — ponto de não retorno; decisão humana.

### ARQ-16 — Postgres, suíte dupla e carga (condicional)
- **Fase:** F5
- **Origem:** ARQ-16, QSE-16, roadmap A5.1, CO-056, CO-055
- **Resumo:** Segundo backend do mesmo `Repositorio`, com a suíte rodando nos dois bancos. Só entra se houver necessidade operacional medida (concorrência, hospedagem). Cada condomínio vira um schema.
- **Entregáveis:** `db.py` por URL; migrações por schema; job de CI com Postgres; `scripts/migrar_sqlite_para_pg.py`; testes de carga com 5 anos de dados sintéticos.
- **Aceite:**
  1. 100% da suíte passa nos dois bancos.
  2. A migração SQLite→Postgres preserva ids, contagens e a auditoria (hash por tabela), e a volta é possível.
  3. O teste de isolamento passa com dois schemas e, se houver RLS, um ataque de sessão do condomínio A não lê o B.
  4. O e-mail semanal cabe no orçamento de desempenho medido.
  5. O drill de restauração cobre o Postgres.
- **Depende de:** ARQ-15, QSE-09, DEC-02
- **Desbloqueia:** —
- **Esforço:** G
- **Agente-pronto:** parcial
- **Risco:** alto

### PRD-13 — Comercialização
- **Fase:** F5
- **Origem:** PRD-13, roadmap A5.3 e A5.4
- **Resumo:** O operador consegue vender a um terceiro e quarto condomínio sem trabalho manual de infraestrutura: verificação do app Google ou escopos menores, planos e faturamento, e atualizador seguro.
- **Entregáveis:** decisão sobre o app Google; planos e faturamento; `condoos atualizar` com rollback.
- **Aceite:**
  1. A atualização que falha volta ao estado anterior (teste).
  2. A decisão sobre o app Google está registrada em ADR.
  3. O onboarding autoatendido leva uma instância a `prontidao` verde sem intervenção do operador.
  4. Métricas de produto (tempo de onboarding, rotinas sem Claude) estão publicadas.
- **Depende de:** PRD-08, QSE-15, PRD-12
- **Desbloqueia:** —
- **Esforço:** G
- **Agente-pronto:** parcial
- **Risco:** alto — comercial e regulatório.
