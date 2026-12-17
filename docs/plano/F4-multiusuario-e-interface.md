# Fase F4 — Multiusuário e interface

**Objetivo:** usuários, papéis e permissões por condomínio; painel web próprio sobre o banco (substitui o artefato do Claude); LGPD operacional; portal do morador mínimo.
**Saída da fase:** a síndica abre uma URL com login, o conselheiro vê só o que pode, e o morador abre uma solicitação que vira pendência.
Esta fase é a de maior risco de segurança do plano. **Nenhum agente aprova ou mescla sozinho** cards de autorização, LGPD ou credenciais.

### DEC-06 — LGPD: encarregado, bases legais e retenção
- **Fase:** F4
- **Origem:** QSE-14
- **Resumo:** Decisões humanas que o código não pode tomar: quem é o encarregado (DPO) por condomínio, a base legal de cada finalidade, os prazos de retenção e o contrato de operador entre o condomínio e o Condo OS.
- **Entregáveis:** `docs/adr/0006-lgpd.md` e a tabela dado × prazo × base legal.
- **Aceite:**
  1. Cada finalidade (cobrança, manutenção, relatos, portal) tem base legal e prazo de retenção.
  2. O encarregado está nomeado e há modelo de contrato de operador.
  3. SLA de atendimento a direitos do titular está definido.
- **Depende de:** DEC-01
- **Desbloqueia:** QSE-14
- **Esforço:** P
- **Agente-pronto:** não
- **Risco:** alto

### ARQ-14 — Usuários, papéis e permissões por condomínio
- **Fase:** F4
- **Origem:** ARQ-14, PRD-10 (parte), roadmap A4.1
- **Resumo:** Papéis (síndico, conselheiro, administradora, funcionário, prestador, morador) por condomínio, com ator registrado na auditoria. Hoje o único controle de acesso é a lista de ids do Telegram.
- **Entregáveis:** tabelas `usuarios`, `papeis`, `permissoes`; `src/condoos/acesso.py`; `core/regras/acesso.md`; `tests/test_acesso.py`.
- **Aceite:**
  1. Usuário do condomínio A é negado em qualquer recurso do B.
  2. A matriz papel × ação está testada por completo.
  3. Toda escrita grava o `ator` do usuário em `Auditoria`.
  4. Senhas e tokens só existem como hash; nenhum segredo em log.
  5. Revisão de segurança humana registrada no PR.
- **Depende de:** ARQ-03, PRD-08
- **Desbloqueia:** ARQ-15, QSE-10, QSE-13
- **Esforço:** G
- **Agente-pronto:** parcial
- **Risco:** alto

### QSE-13 — Autorização por papel, auditoria por usuário e testes de ataque
- **Fase:** F4
- **Origem:** QSE-13, CO-013
- **Resumo:** Teste de matriz papel × recurso × ação gerado do modelo de permissões, fuzz de acesso a objeto de outro usuário (IDOR), sessão com expiração, 2FA para o operador e varredura dinâmica básica.
- **Entregáveis:** `tests/test_permissoes.py`; `tests/test_sessao.py`; `docs/seguranca-operacional.md`.
- **Aceite:**
  1. Toda rota nova sem decorador de permissão falha um teste de introspecção.
  2. O fuzz não encontra IDOR entre unidades nem entre condomínios.
  3. 100% das escritas têm `usuario_id` na auditoria.
  4. Sessão expira, 2FA do operador e limite de tentativas de login testados.
  5. A varredura dinâmica básica sobre o painel não acusa alerta alto.
- **Depende de:** ARQ-14, QSE-04
- **Desbloqueia:** QSE-14, QSE-15
- **Esforço:** G
- **Agente-pronto:** parcial
- **Risco:** alto

### ARQ-15 — API e painel web próprio
- **Fase:** F4
- **Origem:** ARQ-15, PRD-09, roadmap A4.2
- **Resumo:** Serve o que `painel.py` e `vitrine.py` já geram, com autenticação, sem depender de artefato nem de conta paga do Claude. Mesmos casos de uso do CLI, sem regra de negócio nova. "Pergunte" vira recurso opcional atrás da camada de IA.
- **Entregáveis:** `src/condoos/web/` (FastAPI com templates Jinja no servidor); `condoos servir-web`; extra `[web]` no pacote; `tests/test_web.py`.
- **Aceite:**
  1. Rota sem sessão responde 401; papel sem permissão responde 403.
  2. Teste estático proíbe `Decimal` e SQL dentro de `web/`.
  3. O painel mostra pendências, manutenção, financeiro e fila de relatos sem tocar o Sheets.
  4. A curadoria de 3 ações e 3 pontos de atenção é validada em teste.
  5. Desligar o provedor de IA remove só o botão "Pergunte".
  6. Nenhuma tela exibe inadimplência por nome (varredura); teste de navegador sem interface nas telas principais.
- **Depende de:** ARQ-14, ARQ-11, ARQ-12, PRD-05, DEC-04
- **Desbloqueia:** ARQ-16, PRD-11, PRD-12
- **Esforço:** G
- **Agente-pronto:** parcial
- **Risco:** médio

### QSE-14 — LGPD operacional: retenção, expurgo, direitos do titular, ROPA e RIPD
- **Fase:** F4
- **Origem:** QSE-14, CO-016, roadmap A4.6
- **Resumo:** Política executável. Job de expurgo, direitos do titular por CLI e API, registro de tratamento gerado do esquema e relatório de impacto antes do portal. Anonimização por substituição, não por exclusão, para preservar a auditoria.
- **Entregáveis:** `core/regras/seguranca.md` com a tabela de retenção; `src/condoos/lgpd.py`; `docs/lgpd/ropa.yaml`; `docs/lgpd/ripd-portal.md`; `docs/runbooks/incidente-lgpd.md`; `tests/test_lgpd.py`.
- **Aceite:**
  1. O expurgo remove dado vencido e preserva o vigente; `--dry-run` tem a mesma contagem do real.
  2. `titular exportar` devolve só dados do titular; `anonimizar` mantém integridade referencial.
  3. Coluna nova sem classificação `pii:` falha o CI.
  4. O portal não liga se o RIPD estiver ausente ou desatualizado (gate em `prontidao`).
  5. O log de expurgo não contém dado pessoal.
- **Depende de:** QSE-13, DEC-06, QSE-09
- **Desbloqueia:** PRD-11
- **Esforço:** G
- **Agente-pronto:** parcial — bases legais e encarregado são humanos.
- **Risco:** alto

### QSE-15 — Gestão de credenciais: OAuth do Gmail, portal da administradora, rotação
- **Fase:** F4
- **Origem:** QSE-15, CO-061, CO-064
- **Resumo:** O cofre do Mac deixa de ser a única barreira: backend de gerenciador de segredos com contrato testado, rotação sem parada, escopo mínimo do Gmail e alerta antes de expirar o token.
- **Entregáveis:** novo backend em `cofre.py`; `docs/runbooks/rotacionar-credenciais.md`; `tests/test_cofre_contrato.py`.
- **Aceite:**
  1. O contrato do cofre roda sobre o backend atual e sobre o novo (falso, e real em opt-in).
  2. Nenhum segredo aparece em log, traceback ou `repr` (teste com segredo sentinela).
  3. Alerta com ≥ 24 h de antecedência do vencimento do token do Gmail.
  4. Escopo mínimo do Gmail verificado em teste.
  5. Rotação de credencial sem indisponibilidade comprovada.
- **Depende de:** QSE-11, QSE-13
- **Desbloqueia:** PRD-13
- **Esforço:** M
- **Agente-pronto:** parcial
- **Risco:** alto

### PRD-11 — Portal do morador mínimo
- **Fase:** F4
- **Origem:** PRD-11, roadmap A4.5
- **Resumo:** O morador consulta comunicados e documentos permitidos e abre uma solicitação, que cai direto na fila de pendências do síndico. Não liga sem RIPD e sem papéis.
- **Entregáveis:** portal com comunicados, solicitações e documentos; entidades de unidade e morador (sem dado sensível por padrão).
- **Aceite:**
  1. Morador só lê o que o papel permite; o isolamento entre condomínios segue verde.
  2. Toda solicitação vira pendência com origem registrada.
  3. Os dados seguem a política de retenção de QSE-14.
  4. O tempo médio de resposta fica registrado como métrica.
- **Depende de:** ARQ-15, QSE-14, ARQ-06
- **Desbloqueia:** —
- **Esforço:** G
- **Agente-pronto:** parcial
- **Risco:** alto — LGPD e superfície de ataque.
