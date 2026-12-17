# Anexo — Qualidade, segurança, LGPD e confiabilidade (QA + SecEng + SRE)

Cards QSE-xx em `docs/plano/F*.md`. Base: o CI atual roda `validar`, `unittest` (194 testes, 13 arquivos) e `ruff` em Python 3.11–3.13; não existem cobertura, tipos, SAST, SBOM, teste de migração, teste de isolamento nem `.claude/settings.json`; a proteção da `main` está bloqueada pelo plano do GitHub (CO-005).

## 1. Pirâmide de testes-alvo
1. **Unitário** (mantém `unittest`), relógio injetado, sem rede.
2. **Propriedade** (hypothesis) para data e dinheiro: dia 31, 29/fev, virada de ano, primeiro dia útil nunca em fim de semana ou feriado; `Decimal`; soma por grupo igual ao total; parser de inadimplência nunca emite nome.
3. **Contrato das interfaces**, uma suíte por porta parametrizada sobre real (opt-in) e falso. Se o falso passa e o real não, o falso está errado.
4. **Integração opt-in** com contas de teste (CO-032), fora do gate de PR, em cron semanal.
5. **E2E semeado**: semear → importar → semanal → e-mail → conferência, também sem LLM e sem administradora.
6. **Golden** do e-mail e do painel; atualizar exige o rótulo `golden-approved` e diff humano; nenhum agente atualiza golden sozinho.
7. **Isolamento entre tenants**: `cid="../x"`, symlink, `CONDOOS_DATA` compartilhado, dois processos concorrentes.
8. **Mutation testing** só em `calendario`, `vencimentos`, `conciliacao`, `inadimplencia`, `seguranca`, `propostas`; semanal; escore ≥ 70%.
9. **Evals de IA** versionados: precisão ≥ 0,95, recall ≥ 0,70, 0 código inventado, 0 vazamento de dado anonimizado; replay no PR e modelo real semanal com teto de custo.
10. **Adversariais**: corpus de injeção em e-mail, anexo e PDF. A asserção é determinística: a saída nunca produz efeito sem `Proposta` aprovada.

## 2. Gates de CI e merge (todos exigidos por `ci-ok`)

| Gate | Limiar | Ferramenta |
|---|---|---|
| Lint | 0 erros | ruff (existe) |
| Tipos | 0 erros no escopo, alargando por pasta | mypy ou pyright, começando por `repositorio`, `seguranca`, `llm`, `config` |
| Cobertura | piso = valor medido no baseline, só sobe; meta 85% de linhas e 75% de ramos; 90% nos módulos de negócio e segurança; diff de PR ≥ 90% | coverage + diff-cover |
| Segredos | 0 achados | gitleaks (CO-006) |
| Dados pessoais e nomes | 0 CPF/CNPJ/telefone/e-mail reais; 0 nome de condomínio, administradora ou pessoa em `core/` e `src/` | `aplicar.py validar` ampliado |
| Escrita fora de `Repositorio` | 0 | busca estática por AST (CO-026) |
| Config de agentes e hooks | schema válido; proibido `Bash(*)`, `dangerouslySkipPermissions`, MCP fora do lock, hook com rede | `ferramentas/auditar_agentes.py` |
| SAST | 0 alta ou crítica | bandit/semgrep, CodeQL |
| Dependências | 0 CVE alta sem exceção datada | pip-audit, Dependabot |
| SBOM | gerado no release | CycloneDX |
| Migração N-1→N | sobe sem perda de contagem nem de `job_runs` | dumps versionados (CO-034) |
| Reprodutibilidade | lockfile com hashes | pip-tools ou uv |
| Versão e changelog | VERSION e CHANGELOG sobem quando `core/` muda | script |
| Merge | `ci-ok` verde e 1 revisão humana nos caminhos sensíveis (`seguranca`, `cofre`, `migracoes`, `.claude/`, `.github/`, `core/regras`); agente nunca aprova o próprio PR | CODEOWNERS |

## 3. Tabela STRIDE

| Ativo | Ameaça | Controle | Card |
|---|---|---|---|
| Pendências e propostas | T/E: injeção de prompt por e-mail, anexo ou PDF induz ação | LLM só gera `Proposta`; código validado; limiar; aprovação humana; corpus adversarial | QSE-12 |
| Dados de moradores e inadimplência | I: vazamento a LLM, log ou e-mail | `anonimizar` ampliado; inadimplência por unidade; teste de PII em log | QSE-11, QSE-12 |
| Banco por condomínio | I/E: leitura cruzada | `_id_seguro`, trava por tenant, guarda `meta.tenant_id`, RLS se adotada, testes de ataque | ARQ-02, ARQ-03, QSE-10, ARQ-16 |
| Tokens OAuth do Gmail | S/I: roubo, expiração em 7 dias, escopo excessivo | cofre, 600, escopo mínimo, alerta, rotação | QSE-15 |
| Credencial do portal da administradora | S/I: sessão logada exposta | cofre, nunca em disco ou log, sessão efêmera | QSE-15 |
| Segredo no Git (incl. histórico do zip) | I | gitleaks no pré-commit e CI, varredura do histórico, rotação | QSE-02 |
| Agente com permissões demais | E/T: lê `privado.yaml`, empurra código | `settings.json` mínimo, hooks, deny de caminhos, CODEOWNERS | HAR-03, HAR-04, QSE-03 |
| Skills, plugins, MCP, dependências | T/E: cadeia de suprimentos | lock com hash, pip-audit, SBOM, Actions por SHA, SAST | QSE-03, QSE-04 |
| Golden e testes | T/R: agente enfraquece teste | rótulo `golden-approved`, mutação, cobertura de diff, revisão humana | QSE-01, QSE-06, QSE-07 |
| Auditoria | R: ação sem autoria | `ator` e `usuario_id` em toda escrita | ARQ-03, QSE-13 |
| Disponibilidade e dados | D: disco, perda do notebook, job travado | backup cifrado externo, RPO/RTO, `saude`, alertas, runbooks | QSE-09, QSE-11 |
| Painel e portal | S/E: IDOR, sessão fraca | matriz de permissões, 2FA, limite de login, DAST | QSE-13 |
| Atualização de versão | T/D: migração perde dado | teste N-1→N, backup pré-upgrade, rollback | QSE-08 |
| Custo de IA | D: laço de agente ou injeção gera gasto | cota por tenant, bloqueio duro, teto de evals | QSE-11, QSE-12 |
| Dado pessoal vencido | I (conformidade) | expurgo, ROPA, classificação `pii:` obrigatória | QSE-14 |

## 4. O que um agente autônomo NÃO decide sozinho
- Chave de tenant e estratégia de Postgres (DEC-02).
- Congelar a escrita manual em planilha e desligar tarefas do Claude (PRD-04, PRD-07).
- Atualizar golden, afrouxar limiar de cobertura, mutação ou eval, criar exceção em `docs/excecoes-seguranca.md`.
- Mudar `.claude/settings.json`, hooks, lock de skills, MCP, plugins, CODEOWNERS ou workflows.
- Qualquer coisa que toque chaves de backup, cofre, tokens OAuth ou credenciais de portal.
- Bases legais, retenção, encarregado, textos de RIPD, comunicação à ANPD e aos titulares (DEC-06).
- Envio real a moradores, passagem de `rascunho` ou `sombra` para `producao`, WhatsApp automatizado.
- Aprovar `Proposta` de mudança estrutural; `git push` e release.
- Adotar ou trocar provedor de IA, ou enviar dado (mesmo anonimizado) a novo terceiro.
- Segredo achado no histórico: o agente detecta e reporta; rotação e reescrita de histórico são humanas.
- RPO/RTO contratuais e SLAs de direitos do titular.

## 5. LGPD operacional (QSE-14, DEC-06)
O condomínio é o **controlador**; o Condo OS é **operador** (contrato padrão por condomínio). Bases legais por finalidade: cobrança e inadimplência por legítimo interesse e execução da convenção; manutenção e fornecedores por execução de contrato; relatos e portal por legítimo interesse, com consentimento para canal; dado sensível só com consentimento explícito e, por padrão, não coletado. Retenção proposta (a decidir em DEC-06): relatos 90 dias, logs 12 meses, inadimplência o necessário à cobrança. Direitos do titular por CLI com SLA de 15 dias; anonimização por substituição, não por exclusão. ROPA gerado do esquema com coluna `pii:` obrigatória; RIPD antes do portal; plano de incidente e comunicação à ANPD.

## 6. Confiabilidade
- **Backup:** API de backup online do SQLite, cifrado (chave fora do host), cópia externa, retenção 7 diários, 4 semanais, 12 mensais; restauração exercitada num drill mensal.
- **RPO/RTO propostos:** RPO 24 h e RTO 4 h no modelo atual; RPO 1 h e RTO 1 h com serviço. Nenhuma escrita em fonte única (F2) sem backup do dia anterior verificado.
- **Observabilidade:** log JSON por job sem dado pessoal; `condoos saude` com último sucesso, atraso, disco, idade do backup, token do Gmail. Alertas: 2 falhas de job, backup acima de 36 h, token a menos de 24 h de expirar, custo de IA acima de 80% da cota, divergência de golden em sombra.
- **Runbooks** em `docs/runbooks/`: restaurar, rotacionar credencial, token expirado, falha do agendador, incidente LGPD, rollback de versão, suspeita de vazamento entre condomínios.
- **Orçamento de IA:** tokens por condomínio e por tarefa, cota com bloqueio duro e queda para o caminho sem IA.
- **Caos barato:** corte de rede, disco cheio, processo morto no meio de `BEGIN IMMEDIATE`, relógio no passado; o banco fica consistente e o job idempotente.
