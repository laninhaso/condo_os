# Índice dos cards (gerado por `python3 ferramentas/cards.py --escrever`; não edite)

57 cards. Esforço: P ≈ 1 dia de agente, M ≈ 2–3, G ≈ 1 semana ou mais (referência de ordenação, não prazo).

## Por fase

| Fase | ID | Título | Esforço | Agente-pronto | Depende de | Desbloqueia |
|---|---|---|---|---|---|---|
| F0 | DEC-01 | Decisões de bootstrap (dono) | P | não | — | DEC-03, DEC-04, DEC-05, DEC-06, HAR-01, HAR-09, HAR-12, QSE-09 |
| F0 | DEC-04 | Decisões em aberto do inventário (áudio, WhatsApp, painel, memória) | P | não | DEC-01 | ARQ-12, ARQ-15 |
| F0 | HAR-01 | Importar o baseline e consertar o que o zip traz quebrado | P | parcial | DEC-01 | HAR-02, HAR-03, QSE-02 |
| F0 | HAR-02 | Templates, CODEOWNERS, `ci-ok` e fluxo de merge | P | sim | HAR-01 | HAR-09, PRD-02, QSE-01, QSE-03 |
| F0 | QSE-01 | Gates de qualidade: cobertura, tipos e paridade local/CI | M | sim | HAR-02 | ARQ-02, HAR-05, QSE-02, QSE-04, QSE-06, QSE-07, QSE-08 |
| F0 | QSE-02 | Varredura de segredos, dados pessoais e nomes proibidos | M | sim | HAR-01, QSE-01 | ARQ-04, HAR-04, QSE-08 |
| F0 | HAR-03 | `settings.json` e permissões mínimas do agente | P | sim | HAR-01 | HAR-04 |
| F0 | HAR-04 | Hooks de segurança e genericidade | M | sim | HAR-03, QSE-02 | HAR-05, QSE-03 |
| F0 | HAR-05 | Hooks de qualidade e gate de commit/CHANGELOG | M | sim | HAR-04, QSE-01 | ARQ-02, ARQ-04, HAR-06 |
| F0 | QSE-03 | Auditoria da config de agentes e allowlist com hash | M | parcial | HAR-04, HAR-02 | HAR-07, HAR-09, QSE-12 |
| F0 | QSE-04 | SAST, dependências, SBOM e lockfile com hashes | P | sim | QSE-01 | QSE-13 |
| F0 | HAR-06 | Agentes, comandos e contextos mínimos | M | parcial | HAR-05 | HAR-07, HAR-09, HAR-10 |
| F0 | HAR-07 | Telemetria do harness e auditoria da própria config no CI | M | sim | HAR-06, QSE-03 | HAR-11, HAR-13, PRD-02 |
| F0 | PRD-02 | Baseline de métricas e backlog migrado para issues | P | sim | HAR-02, HAR-07 | — |
| F1 | ARQ-02 | Isolamento entre condomínios provado | M | sim | HAR-05, QSE-01 | ARQ-03, ARQ-10, HAR-14 |
| F1 | ARQ-04 | Provas de fronteira: sem LLM, sem administradora, domínio puro | M | sim | HAR-05, QSE-02 | ARQ-09, ARQ-13, HAR-11, QSE-07 |
| F1 | QSE-06 | Propriedades para datas e dinheiro, e mutation testing | M | sim | QSE-01 | ARQ-11 |
| F1 | QSE-07 | E2E semeado, golden do e-mail e do painel | M | sim | ARQ-04, QSE-01 | PRD-05, QSE-11 |
| F1 | QSE-08 | Migração N-1→N testada e atualizador com rollback | M | sim | QSE-02, QSE-01 | ARQ-03, ARQ-06, QSE-10 |
| F1 | ARQ-03 | Guarda de tenant e `Contexto` com ator e correlação | M | sim | ARQ-02, QSE-08 | ARQ-06, ARQ-14, DEC-02, QSE-09 |
| F1 | QSE-09 | Backup cifrado e restauração testada | M | parcial | ARQ-03, DEC-01 | ARQ-06, ARQ-10, ARQ-16, PRD-04, PRD-08, QSE-14 |
| F1 | HAR-09 | Action de agente por card, com revisão em contexto novo | G | parcial | HAR-02, HAR-06, QSE-03, DEC-01 | HAR-10, HAR-12, HAR-14 |
| F1 | HAR-10 | Paralelismo por worktrees, conflito entre cards e Definition of Ready | M | sim | HAR-06, HAR-09 | HAR-12, HAR-14 |
| F1 | HAR-11 | Retrospectiva por PR e lições versionadas | M | sim | HAR-07, ARQ-04 | HAR-13, HAR-14 |
| F1 | HAR-14 | Piloto: um card real feito de ponta a ponta pelo harness | M | sim | ARQ-02, HAR-09, HAR-10, HAR-11 | HAR-15 |
| F2 | DEC-02 | Chave de tenant e momento do Postgres (ADR) | P | não | ARQ-03 | ARQ-06, ARQ-16, QSE-10 |
| F2 | ARQ-09 | Portas `ProvedorEmail` e `Armazenamento` | M | sim | ARQ-04 | ARQ-08, ARQ-12 |
| F2 | ARQ-13 | Portas `Administradora` e `ProvedorIA` | G | sim | ARQ-04 | ARQ-12, QSE-11, QSE-12 |
| F2 | ARQ-06 | Tabelas que faltam, inclusive cadastro de unidades | M | sim | ARQ-03, QSE-08, QSE-09, DEC-02 | ARQ-07, ARQ-11, PRD-11 |
| F2 | ARQ-07 | Importador completo e idempotente, com relatório de diferenças | M | sim | ARQ-06 | ARQ-08, PRD-04 |
| F2 | ARQ-08 | Espelho banco → Sheets somente leitura | M | parcial | ARQ-07, ARQ-09 | PRD-04 |
| F2 | PRD-04 | Congelar a escrita manual em planilha: banco como fonte única | M | não | ARQ-07, ARQ-08, QSE-09 | PRD-05, PRD-08 |
| F2 | HAR-12 | Fila de merge e auto-merge condicionado | M | parcial | HAR-09, HAR-10, DEC-01 | — |
| F2 | HAR-13 | Evals de skills e prompts críticos | G | parcial | HAR-07, HAR-11 | HAR-15, QSE-12 |
| F3 | DEC-03 | Hospedagem e operação do serviço | P | não | DEC-01 | ARQ-10 |
| F3 | ARQ-10 | Agendador central, fila no banco e serviço | G | parcial | ARQ-02, QSE-09, DEC-03 | ARQ-12, PRD-05, PRD-07, PRD-08, QSE-11 |
| F3 | QSE-11 | Observabilidade, alertas, custo de IA e runbooks | M | sim | ARQ-10, ARQ-13, QSE-07 | PRD-07, QSE-12, QSE-15 |
| F3 | ARQ-11 | Financeiro no motor determinístico | G | parcial | ARQ-06, QSE-06 | ARQ-15, PRD-05, PRD-12 |
| F3 | ARQ-12 | Retornos por e-mail na fila de relatos e porta `Canal` | M | sim | ARQ-09, ARQ-10, ARQ-13, DEC-04 | ARQ-15, PRD-06 |
| F3 | QSE-12 | Evals de IA e defesa contra injeção de prompt | G | parcial | QSE-03, QSE-11, ARQ-13, HAR-13 | — |
| F3 | PRD-05 | Paridade 1: vitrine semanal e financeiro no motor, em sombra | G | parcial | ARQ-11, ARQ-10, PRD-04, QSE-07 | ARQ-15, PRD-06, PRD-07 |
| F3 | PRD-06 | Paridade 2: alertas semanais, compra recorrente e retornos por e-mail | G | parcial | ARQ-12, PRD-05 | PRD-07 |
| F3 | PRD-07 | Desligar as tarefas agendadas do Claude, uma por vez | M | não | PRD-05, PRD-06, QSE-11, ARQ-10 | — |
| F3 | DEC-05 | Segundo condomínio real | P | não | DEC-01 | PRD-08 |
| F3 | PRD-08 | Onboarding do segundo condomínio, com dado real e isolado | M | parcial | DEC-05, ARQ-10, PRD-04, QSE-09 | ARQ-14, PRD-13 |
| F3 | HAR-15 | Métricas do harness, orçamento de custo e poda trimestral | M | sim | HAR-13, HAR-14 | — |
| F4 | DEC-06 | LGPD: encarregado, bases legais e retenção | P | não | DEC-01 | QSE-14 |
| F4 | ARQ-14 | Usuários, papéis e permissões por condomínio | G | parcial | ARQ-03, PRD-08 | ARQ-15, QSE-10, QSE-13 |
| F4 | QSE-13 | Autorização por papel, auditoria por usuário e testes de ataque | G | parcial | ARQ-14, QSE-04 | QSE-14, QSE-15 |
| F4 | ARQ-15 | API e painel web próprio | G | parcial | ARQ-14, ARQ-11, ARQ-12, PRD-05, DEC-04 | ARQ-16, PRD-11, PRD-12 |
| F4 | QSE-14 | LGPD operacional: retenção, expurgo, direitos do titular, ROPA e RIPD | G | parcial | QSE-13, DEC-06, QSE-09 | PRD-11 |
| F4 | QSE-15 | Gestão de credenciais: OAuth do Gmail, portal da administradora, rotação | M | parcial | QSE-11, QSE-13 | PRD-13 |
| F4 | PRD-11 | Portal do morador mínimo | G | parcial | ARQ-15, QSE-14, ARQ-06 | — |
| F5 | PRD-12 | Financeiro ampliado e governança | G | sim | ARQ-15, ARQ-11 | PRD-13 |
| F5 | QSE-10 | Chave de tenant no esquema (condicional) | G | parcial | DEC-02, QSE-08, ARQ-14 | — |
| F5 | ARQ-16 | Postgres, suíte dupla e carga (condicional) | G | parcial | ARQ-15, QSE-09, DEC-02 | — |
| F5 | PRD-13 | Comercialização | G | parcial | PRD-08, QSE-15, PRD-12 | — |

## Ondas de paralelismo

Cada onda só depende das anteriores; os cards de uma mesma onda podem ir a agentes em paralelo (respeitando o limite de 3 e o conflito de arquivos, HAR-10).

1. DEC-01
2. DEC-03, DEC-04, DEC-05, DEC-06, HAR-01
3. HAR-02, HAR-03
4. QSE-01
5. QSE-02, QSE-04, QSE-06
6. HAR-04, QSE-08
7. HAR-05, QSE-03
8. ARQ-02, ARQ-04, HAR-06
9. ARQ-03, ARQ-09, ARQ-13, HAR-07, HAR-09, QSE-07
10. DEC-02, HAR-10, HAR-11, PRD-02, QSE-09
11. ARQ-06, ARQ-10, HAR-12, HAR-13, HAR-14
12. ARQ-07, ARQ-11, ARQ-12, HAR-15, QSE-11
13. ARQ-08, QSE-12
14. PRD-04
15. PRD-05, PRD-08
16. ARQ-14, PRD-06
17. ARQ-15, PRD-07, QSE-10, QSE-13
18. ARQ-16, PRD-12, QSE-14, QSE-15
19. PRD-11, PRD-13

## Caminho crítico (por esforço)

DEC-01 → HAR-01 → HAR-02 → QSE-01 → QSE-02 → HAR-04 → HAR-05 → ARQ-02 → ARQ-03 → QSE-09 → ARQ-06 → ARQ-07 → ARQ-08 → PRD-04 → PRD-08 → ARQ-14 → QSE-13 → QSE-14 → PRD-11

## Cards que só uma pessoa pode fechar

DEC-01, DEC-02, DEC-03, DEC-04, DEC-05, DEC-06, PRD-04, PRD-07

## Tickets CO-xxx do `plano.md` referenciados

CO-013, CO-014, CO-015, CO-016, CO-020, CO-026, CO-027, CO-030, CO-031, CO-033, CO-034, CO-035, CO-036, CO-043, CO-044, CO-046, CO-047, CO-050, CO-051, CO-053, CO-055, CO-056, CO-058, CO-059, CO-060, CO-061, CO-063, CO-064
