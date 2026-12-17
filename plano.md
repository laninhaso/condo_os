# Plano de evolução do Condomínio OS (0.3.0 → 1.0.0)

Documento vivo. Registra a arquitetura-alvo, as decisões já tomadas, as fases e o que ainda está em aberto. Atualizado em 11/12/2026; tabela de fases revista em 17/12/2026 (0.10.0). Inventário da operação real em 15/12: `docs/estado-2026-12-15.md`.

## 1. Decisões confirmadas

| # | Tema | Decisão |
|---|---|---|
| 1 | Direção | Volta o código Python executável (a 0.3.0 o havia removido). Os prompts do Claude viram plano B/fallback. A mudança é **MAIOR** na linguagem do `CHANGELOG.md`. |
| 2 | Onde roda | **MacBook Air M5, 24 GB.** Não é servidor 24 h: o notebook dorme. Ver 3 (consequências). |
| 3 | Planilhas | A síndica **não edita planilha à mão**; só pelo Telegram. Logo o Google Sheets é **espelho somente leitura** (banco → planilha). Sem sincronização de mão dupla. |
| 5 | Gmail | OAuth com leitura **e** escrita desde o início (`gmail.readonly` + `gmail.send`; `gmail.modify` só se precisarmos de rótulos/rascunhos). |
| 7 | Inadimplência | Fonte: **relatório "Unidades em débito" em PDF**, que a administradora envia por e-mail todo dia 10. O job lê o anexo pelo Gmail e extrai por unidade. |
| — | Produção do Green | Continua nos prompts atuais. O motor novo roda em **modo sombra** (destinatário de teste, sem escrever nas planilhas de produção) até a síndica aprovar. |
| — | Código e dados | Código em `src/condoos/`; banco, `.env` e áudios em `data/<id>/` e fora do Git. `core/` continua só texto e templates. |

### Consequências do hardware e do uso (decisão 2 e 3)
- **Notebook que dorme:** o agendador não pode depender de estar ligado na hora exata. Cada job guarda "última execução bem-sucedida" e, ao acordar/iniciar, **recupera as execuções perdidas** (catch-up), de forma idempotente. Agendamento por `launchd` (macOS) chamando `condoos run-due`, e não por processo sempre vivo.
- **LLM local:** 24 GB de memória unificada comportam um modelo de 8–14 B quantizado no Ollama. O modelo concreto será escolhido na fase 4 com um teste em português.
- **Whisper local:** `faster-whisper` roda só em CPU no macOS (sem Metal). `small` é o padrão; `medium` fica opcional. `mlx-whisper`/`whisper.cpp` (Metal) é a alternativa se a velocidade incomodar. Decidir na fase 3 com um áudio real.
- **Telegram:** o Telegram guarda mensagens não lidas por até 24 h. Se o notebook ficar desligado mais que isso, mensagens se perdem. Mitigação futura: receptor mínimo sempre ligado que só enfileira. Fora do escopo das fases 0–1.
- **Escrita só pelo Telegram:** a camada única de escrita fica simples: um repositório de dados, uma conexão de escrita, uma fila. O Sheets nunca escreve no banco.

### Riscos de OAuth do Gmail (decisão 5)
- Conta `@gmail.com` (externa): app OAuth em modo *Testing* faz o **refresh token expirar em 7 dias**. É preciso publicar o app em *In production* (uso pessoal, sem verificação, com aviso de "app não verificado") para o token durar.
- O token fica em `data/<id>/` com permissão 600, ou no Keychain do macOS, nunca no repositório nem em pasta sincronizada.

## 2. Arquitetura-alvo

- **Núcleo genérico + `condominios/<id>/config.yaml`.** Nada do Green no núcleo.
- **Banco** (SQLite agora, Postgres depois) via SQLAlchemy + Alembic; um arquivo por condomínio (`data/<id>/condo.db`); WAL; transação de escrita `BEGIN IMMEDIATE`.
- **Escrita única:** um módulo `repositorio` é o único que grava; lock de arquivo entre processos.
- **Jobs idempotentes:** tabela `job_runs` (job, chave de idempotência, início, fim, resultado, resumo do que fez). Reexecutar o mesmo período não duplica efeito.
- **Determinístico sem LLM:** vencimentos, e-mail semanal (Jinja2 + Gmail API), pedido de limpeza, inadimplência.
- **LLM** atrás de `llm.complete(prompt, schema)`; pydantic valida; revisão humana nas análises de contas e convenção.

## 3. Fases

| Fase | Versão | Entrega | Estado |
|---|---|---|---|
| 0. Fundação | 0.5.0 | Pacote `condoos`: config validada (pydantic), banco + migrações, repositório de escrita única, executor de jobs com `job_runs`, catch-up, CLI `condoos`, importador dos CSVs | feito |
| 1. Vencimentos + e-mail semanal | 0.5.0 | Jobs de contratos/garantias/manutenção; e-mail em Jinja2 a partir do banco; Gmail API; inadimplência >45 dias por unidade a partir do PDF; teste e produção pelo mesmo caminho | a fazer |
| 2. Material de limpeza | 0.6.0 | Primeiro dia útil a partir do dia 20; feriados nacionais, MG e BH; mensagem + `wa.me` | feito (feriado estadual de MG a conferir) |
| 3. Telegram + Whisper | 0.7.0 | Bot, fila, `relatos`, `propostas` | — |
| 4. Camada LLM | 0.8.0 | `llm.complete`, inferência de pendências, comparativo, redação | — |
| 5. Administradora + conciliação | 0.9.0 | Playwright (balancete), OFX/CSV | — |
| 5b. Painel e vitrine | 0.10.0 | Vitrine e JSON v4 do painel montados do banco sem LLM; rotinas enxutas e memória modular no núcleo | feito (HTML do painel e memória-modelo curta ficam para a 0.11.0) |
| 6. Produto | 1.0.0 | Onboarding, métricas, LGPD | — |

Em toda fase: `VERSION`, `CHANGELOG.md` com "Como aplicar", `apply.md` (migrações de banco) e `aplicacao.versao_core` das configs; antes de concluir, `aplicar.py validar` e `unittest`.

## 4. Pré-requisito da fase 1: memória gerada fiel à de produção (feito na 0.4.0)

O `CLAUDE.md` que o gerador produz hoje para o Green tem ~3,5 KB; o de produção tem ~31 KB. Substituir um pelo outro perderia regras. Antes de qualquer job novo, o gerador passa a produzir **toda** a memória ativa (núcleo + local), autossuficiente (as tarefas na nuvem não leem o repositório), com um teste de fidelidade (`scripts/check_fidelidade.py`). Detalhes e tabela regra → destino em `docs/fidelidade-claude-md.md`. Estado: 99 regras conferidas, 0 perdidas; a 0.4.0 existe só por isso, e as fases 0 e 1 passam a ser a 0.5.0.

## 5. Ainda em aberto

1. **PDF "Unidades em débito":** preciso de **um exemplo anonimizado** (sem nomes; só unidade, taxas e vencimentos) para escrever e testar o extrator. Sem amostra, o parser nasce com PDF sintético e pode errar no real.
2. **Feriados municipais de BH e estaduais de MG** que valem (fase 2).
3. **Retenção LGPD** (relatos, áudios, inadimplência) e quem vê o quê.
4. **Banco da conciliação e formato do extrato** (OFX ou CSV) (fase 5).
5. **"Dev" que aprova propostas** e canal de aprovação (fase 3).
6. Confirmar se a síndica aprova o **modo sombra** no Green e quando trocar a produção.
7. ~~Dias da limpeza 20–27 × 20–24~~: corrigido na 0.4.0 (produção é 20 a 24).
8. Os prompts de tarefa (`core/prompts/`) ainda citam arquivos do repositório; não são autossuficientes como a memória já é.

---

## 6. Roadmap de maturidade: fases e tickets

Objetivo: um projeto **rico em funcionalidades, confiável, maduro, replicável e eficiente**. Este roadmap integra as fases de produto da seção 3 com as vulnerabilidades apontadas na revisão externa (ChatGPT, 11/12/2026). Cada achado foi conferido no código antes de virar ticket.

### 6.1 Achados da revisão, conferidos no código

| Achado | Procede? | Evidência | Tickets |
|---|---|---|---|
| Validação de instância aprova configuração incompleta | **Sim** | `aplicar.py validar` passa com `privado.yaml` de valores em branco; `aplicacao.situacao` é texto livre | CO-001, CO-002 |
| Falta isolamento e proteção de dados | **Sim** | `privado.yaml` com permissão 644; nada impede `data/` dentro de pasta sincronizada; sem backup nem restauração testada | CO-010 a CO-016 |
| Operações determinísticas perdidas (financeiro, validações, atualização de dados) | **Sim** | o cálculo financeiro saiu na 0.3.0 e não voltou; `src/condoos` ainda não tem jobs de negócio | CO-020 a CO-027 |
| Faltam testes de integração com condomínio sintético e contas de teste | **Sim, em parte** | há `_exemplo` e testes unitários, mas nenhum fluxo ponta a ponta nem contas Google de teste | CO-030 a CO-035 |
| Sem CI, versão mínima de Python irreal, branch padrão não é `main` | **Sim** | não existe `.github/`; README diz 3.10+ e `tarfile filter="data"` pede 3.12 (ou patch recente); HEAD do remoto é uma branch `claude/*` | CO-003 a CO-006 |

### 6.2 Fases

Prioridade: **P0** bloqueia ir a produção · **P1** necessário para confiar · **P2** maturidade e escala. Cada fase só fecha quando todos os tickets P0/P1 dela passam nos critérios.

| Fase | Tema | Versão-alvo | Entra em produção no Green? |
|---|---|---|---|
| A | Prontidão e proteção (P0) | 0.5.0 | não: pré-requisito |
| B | Operações determinísticas (P1) | 0.6.0 | modo sombra |
| C | Integração e confiança (P1) | 0.7.0 | modo sombra com comparação |
| D | Funcionalidades ricas | 0.8.0 a 0.10.0 | por módulo, com aprovação da síndica |
| E | Replicação e escala (P2) | 1.0.0 | sim, e segundo condomínio |

### Fase A: prontidão e proteção (P0)

| ID | Ticket | Prio | Depende | Pronto quando |
|---|---|---|---|---|
| CO-001 | ✅ **Comando `prontidao <id>`** (separa "válido" de "pronto para produção"): `privado.yaml` com todas as chaves **preenchidas**, sem `— (preencher`, ids no formato esperado, módulos ligados com seus dados, `memoria` renderizada sem lacuna | P0 | | condomínio com 1 valor em branco reprova; `_exemplo` aprova; teste cobre cada regra |
| CO-002 | ✅ **Estados da instância** em `aplicacao.situacao` (`rascunho`, `sombra`, `producao`): `renderizar --producao` e qualquer job que envia e-mail real recusam instância que não esteja `producao` | P0 | CO-001 | enviar real em instância `sombra` falha com mensagem clara; só `condoos promover <id>` muda o estado, e exige `prontidao` ok |
| CO-003 | ✅ *feito em 11/12/2026.* **CI no GitHub Actions** em PR e push: `validar`, `unittest`, `check_fidelidade` quando houver arquivos, lint (ruff) | P0 | | PR vermelho bloqueia merge; roda sem segredos |
| CO-004 | ✅ *feito em 11/12/2026: mínimo 3.11, testado em 3.11, 3.12 e 3.13.* **Versão mínima real de Python**: decidir (3.11 ou 3.12), declarar em `pyproject.toml` (`requires-python`), README e CI em matriz (mínima e atual); corrigir `tarfile filter` | P0 | CO-003 | matriz verde; instalar em Python abaixo da mínima falha com mensagem |
| CO-005 | 🟡 *parcial em 11/12/2026: `main` já existia e virou a padrão; **proteção bloqueada pelo plano do GitHub** (exige Pro ou repositório público). Até lá, merge só com `ci-ok` verde.* **Branch padrão `main`**: criar `main` a partir do estado aprovado, trocar o padrão no GitHub, proteger (PR + CI), documentar o fluxo de branches e releases | P0 | CO-003 | `git clone` já cai em `main`; push direto bloqueado. *Precisa de autorização do dono* |
| CO-006 | ✅ **Pré-commit e varredura de segredos** (gitleaks ou equivalente) além do `varrer` atual; bloquear `.env`, tokens OAuth, `condo.db`, áudios | P0 | CO-003 | commit com token falso é recusado, localmente e no CI |
| CO-007 | ✅ *feito em 11/12/2026 (falta só o arquivo de travamento).* **`pyproject.toml` e instalação** (`pip install -e .`, comando `condoos`), dependências com limites e arquivo de travamento | P1 | CO-004 | `pip install -e .` e `condoos --help` funcionam num ambiente limpo |

### Fase A2: isolamento e proteção de dados (P0)

| ID | Ticket | Prio | Depende | Pronto quando |
|---|---|---|---|---|
| CO-010 | ✅ **Permissões de arquivos privados**: `privado.yaml`, `.env`, `data/<id>/` e token OAuth em 600/700; `validar` e `prontidao` reprovam permissão frouxa; comando `condoos corrigir-permissoes` | P0 | | `privado.yaml` 644 reprova; após corrigir, aprova; teste em diretório temporário |
| CO-011 | ✅ **Pasta de dados fora de pasta sincronizada**: detectar `data/` dentro de iCloud, OneDrive, Dropbox, Google Drive; permitir `CONDOOS_DATA` e recusar caminho sincronizado em instância `producao` | P0 | CO-002 | caminho sob `~/Library/Mobile Documents` ou `OneDrive` é recusado |
| CO-012 | 🟡 (cofre feito, falta ligar a Gmail/Telegram) **Segredos no cofre**: Keychain do macOS (ou variável de ambiente) para token do Gmail, bot do Telegram e credenciais da administradora; `.env` só como alternativa; nada em arquivo versionado | P0 | | token salvo e lido do Keychain nos testes com cofre falso; `varrer` e gitleaks limpos |
| CO-013 | **Separação de contas e papéis**: documento com a conta Google do condomínio (2FA, segundo administrador), conta de teste separada, conta pessoal do síndico fora do sistema; matriz "quem vê o quê" | P0 | | `docs/seguranca-operacional.md` revisado pelo gestor; checklist no onboarding |
| CO-014 | **Backup e restauração**: `condoos backup <id>` (backup online do SQLite, cifrado, com retenção) e `condoos restaurar <id>`; cópia fora do notebook | P0 | | restauração testada: banco restaurado reproduz as mesmas contagens e `job_runs`; backup cifrado ilegível sem a chave |
| CO-015 | **Isolamento entre condomínios**: um banco, uma trava e uma pasta de dados por condomínio; teste mostrando que um condomínio não lê nem escreve no outro | P0 | | teste com dois condomínios na mesma máquina falha se houver vazamento |
| CO-016 | **Política LGPD operacional**: retenção de relatos, áudios e inadimplência; lista do que pode ir a terceiros sem revisão; job de expurgo; inadimplência sempre por unidade e sem nome | P1 | CO-010 | política em `core/regras/seguranca.md`; job de expurgo idempotente com teste |
| CO-017 | **Artefatos e painéis privados**: checar que mind map e Kanban são privados/restritos; sem telefone, valor ou inadimplência em artefato público | P1 | | checklist automatizado no `prontidao` para o que for verificável |

### Fase B: operações determinísticas recuperadas (P1)

| ID | Ticket | Prio | Depende | Pronto quando |
|---|---|---|---|---|
| CO-020 | **Cálculo financeiro**: ler balancete e prestação de contas, somar por grupo do plano de contas, variação contra o mês anterior só em rubricas equivalentes, fundo de reserva, cartões do e-mail. Recuperar a lógica da 0.2.0 do histórico do Git | P1 | CO-001 | testes de ouro com balancetes sintéticos: números exatos, centavos sem erro de arredondamento (`Decimal`) |
| CO-021 | 🟡 **Jobs de vencimento**: contratos (data limite de aviso, reajuste), garantias das peças, manutenção preventiva, com janelas de aviso da config | P1 | CO-020 | datas-limite corretas em ano bissexto, virada de ano e dia 31; idempotente |
| CO-022 | 🟡 **Inadimplência por PDF**: ler o anexo "Unidades em débito" pelo Gmail e mostrar só dívida acima de `inadimplencia_dias`, por unidade, sem nome | P1 | CO-012 | PDFs sintéticos de 3 layouts; nenhum nome no banco nem no e-mail. *Precisa do PDF anonimizado* |
| CO-023 | 🟡 **E-mail semanal em Jinja2 a partir do banco**: mesma montagem em teste e produção, trocando só o destinatário; preserva visual e rodapé | P1 | CO-020, CO-021, CO-002 | teste de snapshot do HTML; o caminho de código de teste e produção é o mesmo (teste prova) |
| CO-024 | ✅ **Calendário de dias úteis** (nacionais, MG e BH, com lista na config) e **pedido mensal de limpeza** (primeiro dia útil a partir do dia 20, com `wa.me`) | P1 | | testes para dia 20 em fim de semana e feriado e para a virada de ano |
| CO-025 | **Validações de dados**: código de pendência válido e único, datas coerentes (início antes do vencimento), duplicatas, valores negativos, conferência balancete × contratos (O5) | P1 | | `condoos validar-dados <id>` lista problemas; a execução de job aborta com dado inconsistente |
| CO-026 | **Atualização de dados auditável**: toda alteração de pendência, contrato e manutenção passa pela camada única, com histórico datado e fonte | P1 | | teste: nenhuma escrita fora de `Repositorio`; busca estática no CI |
| CO-027 | **Espelho banco → Google Sheets (somente leitura)**: abas novas para o Green, sem tocar nas de produção; coluna de origem; reconstruível do banco | P2 | CO-026 | apagar o espelho e regerar produz o mesmo conteúdo |

### Fase C: integração e confiança (P1)

| ID | Ticket | Prio | Depende | Pronto quando |
|---|---|---|---|---|
| CO-030 | **Condomínio sintético completo** (`_exemplo`): CSVs, PDFs de balancete e inadimplência, calendário, contratos com vencimentos variados, sem nenhum dado real | P1 | | `condoos semear _exemplo` cria um banco rico em segundos |
| CO-031 | **Interfaces para Gmail e Drive** com implementação falsa em memória; o resto do código só conhece a interface | P1 | | todo teste de job roda sem rede |
| CO-032 | **Contas Google de teste** (condomínio-teste e remetente-teste): testes marcados `integration`, opt-in, com credenciais só em segredo do CI/Keychain | P1 | CO-012, CO-031 | `pytest -m integration` envia "[TESTE]" a conta de teste e lê de volta; pulado sem credencial |
| CO-033 | **Fluxo ponta a ponta**: semear → importar → job semanal → e-mail de teste → conferência (`conferencia-email-semanal.md`) | P1 | CO-023, CO-030, CO-031 | um teste percorre tudo e falha se qualquer seção do e-mail faltar |
| CO-034 | **Migrações testadas**: banco e config da versão N-1 sobem para N sem perder dados; regras no `apply.md` | P1 | | teste de upgrade com banco de versão anterior; `migracao` documentada por versão |
| CO-035 | **Modo sombra no Green**: e-mail novo gerado em paralelo e comparado com o de produção (diferenças por seção), sem envio à síndica | P1 | CO-002, CO-023 | relatório de diferenças por semana; critério de saída acordado com a síndica |
| CO-036 | **Cobertura mínima e testes de propriedade** nas regras de data e dinheiro | P2 | CO-020 | cobertura mínima definida e imposta no CI nos módulos de negócio |

### Fase D: funcionalidades ricas

| ID | Ticket | Prio | Depende | Pronto quando |
|---|---|---|---|---|
| CO-040 | ✅ **Telegram**: bot com lista de autorizados, fila persistente, tabela `relatos`; relato do dia a dia atualiza pendências | P1 | CO-026 | usuário não autorizado ignorado; mensagem sobrevive a reinício |
| CO-041 | ❎ descartado pelo dono em 2026-12-11 (não haverá áudio) **Whisper local** (faster-whisper small/medium; alternativa mlx-whisper) com fila tolerante a máquina desligada | P1 | CO-040 | áudio em pt-BR vira texto e link do original; medição de tempo no M5 registrada |
| CO-042 | ✅ **Propostas de mudança estrutural** (regra, job, esquema) com risco × retorno, aplicadas só após aprovação do dev | P1 | CO-040 | proposta não aprovada nunca altera nada (teste) |
| CO-043 | ✅ **Camada LLM** `llm.complete(prompt, schema)` plugável (Ollama/vLLM/API), saída validada por pydantic, "parece feito, confirme" | P1 | CO-042 | backend falso nos testes; saída fora do schema é rejeitada |
| CO-044 | 🟡 (feito: pendências concluídas; faltam resumo de fornecedores, cotações e comunicados) **Usos do LLM**: inferir pendências concluídas, resumir fornecedores, comparar cotações, redigir comunicados; análise de contas e convenção sempre com revisão humana | P1 | CO-043 | cada uso com conjunto de avaliação pequeno e métrica de acerto |
| CO-045 | 🟡 (feito com portal simulado; seletores do portal real a conferir) **Prosind/Playwright**: baixar balancete com credenciais só do cofre; plano B manual preservado | P2 | CO-012 | site simulado nos testes; nunca grava senha em disco ou log |
| CO-046 | ✅ **Conciliação bancária** (OFX/CSV) independente da administradora | P2 | CO-020 | extrato sintético: diferenças apontadas ao centavo |
| CO-047 | **Cotações**: comparativo e follow-up automáticos a partir do banco | P2 | CO-044 | regra de 3 orçamentos aplicada nos testes |

### Fase E: replicação, operação e eficiência (P2)

| ID | Ticket | Prio | Depende | Pronto quando |
|---|---|---|---|---|
| CO-050 | **Onboarding guiado** `condoos novo <id>`: pergunta o que falta, cria config, `privado.yaml` com permissão certa, banco, e roda `prontidao` | P2 | CO-001, CO-010 | novo condomínio pronto em menos de 30 minutos, medido |
| CO-051 | **Observabilidade**: log estruturado por job, `condoos saude <id>` (último sucesso, atrasos, espaço, backup), alerta de falha ao gestor | P2 | | job que falha 2 vezes gera alerta; teste |
| CO-052 | **Agendamento no macOS** (`launchd`) gerado pelo onboarding, com recuperação ao acordar | P2 | CO-051 | plist gerado; execução recupera semana perdida |
| CO-053 | **Atualizador** `condoos atualizar <id>`: aplica versão nova (config, banco, textos) com `comparar`, backup antes e retorno em caso de falha | P2 | CO-014, CO-034 | atualização com falha volta ao estado anterior (teste) |
| CO-054 | **Métricas de produto**: tempo de setup, pendências fechadas automaticamente × corrigidas, horas economizadas | P2 | CO-040 | painel simples; dados sem informação pessoal |
| CO-055 | **Desempenho**: índices, consultas sem N+1, tempo do e-mail semanal e do import medidos com 5 anos de dados sintéticos | P2 | CO-030 | orçamento de tempo definido e testado |
| CO-056 | **Postgres**: mesmo esquema e migrações, um schema por condomínio, testes rodando nos dois bancos | P2 | CO-034 | CI roda a suíte em SQLite e Postgres |
| CO-057 | **Documentação e releases**: README por perfil (gestor, dev, segundo condomínio), `apply.md` por versão, tags e CHANGELOG automatizados | P2 | CO-005 | release de ponta a ponta feita por um comando |
| CO-058 | **Segundo condomínio real** como prova de replicação, com dados isolados | P2 | CO-050, CO-015 | duas instâncias operando sem tocar uma na outra |

### 6.2b Onboarding do cliente (Gmail e conta do condomínio)

Desenho completo em `docs/onboarding-cliente.md`: um app OAuth do operador, convite por link com PKCE, a síndica só clica e devolve um endereço; a conta Google pertence ao condomínio.

| ID | Ticket | Prio | Pronto quando |
|---|---|---|---|
| CO-059 | ✅ **Convite de autorização** (`gmail-operador`, `gmail-convite`, `gmail-concluir`) com PKCE, conferência da conta e mensagem pronta | P1 | testes com Google simulado |
| CO-060 | **`gmail-revogar`** e alerta de refresh token inválido (job avisa a síndica) | P1 | revogar na conta faz o job falhar com mensagem clara e avisar |
| CO-061 | **Verificação do app no Google** ou escopos menores, antes de passar de ~50 condomínios | P2 | decisão registrada |
| CO-062 | **Motor num servidor do operador** (hoje: Mac do operador) | P2 | convite continua igual; backup e restauração testados |
| CO-063 | **Roteiro de criação da conta do condomínio** com a síndica (10 min) | P1 | roteiro testado com 1 cliente real |

Aprendido no teste real do Yellow Village (convite, envio e leitura de anexo funcionaram com o Google de verdade):

| ID | Ticket | Prio | Pronto quando |
|---|---|---|---|
| CO-064 | **Publicar o app OAuth em produção**: o Google só libera "Publish app" com Branding completo (domínio próprio verificado, página inicial e política de privacidade). Registrar um domínio do operador, página simples e política de privacidade (LGPD), publicar. Em "Testing" o refresh token expira em 7 dias e só contas listadas autorizam | P0 para clientes reais | token de um cliente de teste vive mais de 7 dias |
| CO-065 | **Trocar o client secret** que apareceu em print durante o primeiro teste e registrar o procedimento de rotação (novo secret, desativar o antigo, `gmail-operador`) | P0 (descartado pelo dono em 2026-12-11) | secret antigo desativado no Google Cloud |
| CO-066 | **`status` mostra o resumo e o erro de cada execução** (feito) e o job de inadimplência distingue "não achei o relatório" de "li e não havia nada" no resumo | P1 | ✅ parte do status |

### 6.3 Ordem e dependências

1. **Já feito:** memória fiel (0.4.0) e fundação (banco, escrita única, jobs, importador).
2. **Agora (bloqueia tudo):** CO-001, CO-002, CO-003, CO-004, CO-010, CO-011. São baratos e protegem o resto.
3. **Em seguida:** CO-005, CO-006, CO-012 a CO-015, depois a fase B na ordem CO-020 → CO-021 → CO-023.
4. **Entrada em produção do e-mail semanal:** só depois de A, A2, CO-023, CO-033 e CO-035 (modo sombra com comparação) e da aprovação da síndica.
5. Fases D e E seguem a ordem de migração já combinada (limpeza, Telegram e Whisper, LLM, Prosind e conciliação), cada módulo com seus testes antes de ligar.

### 6.4 Definição de pronto (vale para todo ticket)
- testes automatizados no CI; `validar` e suíte verdes;
- `CHANGELOG.md` com "Como aplicar" e `apply.md` atualizado quando mudar procedimento;
- nenhum dado pessoal, segredo ou id real em arquivo versionado;
- nada que toque a produção do Green sem aprovação da síndica.

### 6.5 Decisões que dependem de você
1. ~~Python mínimo~~: decidido pelo teste real, **3.11** (matriz 3.11 a 3.13 no CI).
2. **Proteger a `main`** (CO-005): o GitHub só permite com **plano Pro** ou repositório **público**. Tornar público não é recomendado (o repositório descreve a operação do condomínio). Alternativas: assinar o Pro, ou manter a regra "merge só com `ci-ok` verde" e um `pre-push` local. Decida; depois fechar as branches `claude/*` aprovadas.
3. **Conta Google de teste** e segundo administrador da conta do condomínio (CO-013, CO-032).
4. **PDF "Unidades em débito" anonimizado** (CO-022).
5. **Local do backup fora do notebook** (CO-014).
