# Diagnóstico arquitetural — estado do Condo OS 0.10.0 frente às diretrizes

Data: 17/12/2026. Base analisada: pacote completo `condo_os-v0.10.0.zip` (Drive do condomínio), importado sem alterações no commit de baseline deste repositório. A suíte de testes (194, 1 pulado) passa depois de `pip install -r requirements.txt`.
Diretrizes de referência: `docs/diretrizes-estrategicas.md`. Este documento **só diagnostica**; nada foi alterado em código, configuração ou produção.

**Limite da análise:** foi feita sobre o repositório. Não li a produção real (Drive, planilhas, tarefas agendadas, memória do Claude, artefato do painel). O que está em produção e não está no repositório aparece em `docs/lacunas-producao-vs-produto.md` e deve ser confirmado por quem opera.

## 0. Resumo

O produto tem duas camadas bem diferentes, e o diagnóstico depende de separá-las:

| Camada | O que é | Situação frente às diretrizes |
|---|---|---|
| **Motor Python** (`src/condoos/`, ~4.500 linhas) | Banco, escrita única com auditoria, jobs idempotentes, vencimentos, inadimplência por PDF, vitrine/e-mail semanal, Telegram, LLM opcional, conciliação | **Bem alinhado.** Determinístico, parametrizado por config, LLM opcional e plugável, 194 testes. |
| **Núcleo textual** (`core/`: regras, prompts, planilhas, skills, memória) | Prompts e regras que o **Claude executa** como tarefas agendadas, lendo e escrevendo Gmail, Drive e Google Sheets por conectores | **Genérico em conteúdo, mas dependente em execução.** É a produção real do Green Village hoje e depende de Claude + conectores Google + conta do Claude de uma pessoa. |

Conclusão: a parte difícil da generalização (config por condomínio, variáveis `{{...}}`, núcleo sem nomes) **já está feita e é disciplinada**. O risco está no outro lado: **a operação real ainda roda em cima de Claude Code/tarefas agendadas do Claude, com Sheets como banco**, e o motor que a substituiria ainda está em modo sombra. Faltam, para ser "produto": multiusuário e permissões, interface própria, servidor próprio (hoje é um MacBook que dorme) e um dashboard fora do runtime de artefatos do Claude.

## 1. Dependências da Prosind

| Onde | Natureza | Avaliação |
|---|---|---|
| `src/condoos/administradora.py` | O docstring cita "Prosind e similares". O módulo em si é genérico: URL, seletores, cron e login vêm de `administradora.portal` na config; credenciais vêm do cofre. | **Adequado.** Só o texto do docstring cita a Prosind. Trocar por "administradora" é cosmético. |
| `condominios/green-village/config.yaml` (linhas 84-92 e 210) | Nome, site, `busca_gmail` (`from:prosind.com.br OR from:prosindigital.com.br`), `caminho_busca` (navegação no site), `login_env: PROSIND_CPF`, lista de terceirizadas | **Correto onde está** (config da instância), exceto: `login_env: PROSIND_CPF` deixa o nome de uma administradora num nome de variável de ambiente e `caminho_busca` descreve o portal em texto livre para o Claude, não para o motor. |
| `condominios/green-village/regras-locais.md` | Regras do Green sobre a administradora (canal único, advogado só via gerente) | **Correto**: regra local de condomínio, versionada na pasta do condomínio. |
| `plano.md` (CO-045) | Ticket "Prosind/Playwright" | Nome do ticket específico; a implementação é genérica. |
| `core/` | **Nenhuma ocorrência** de "Prosind" | Núcleo limpo. |

**Achado importante — a "administradora" não é uma interface.** Hoje há três usos dela, todos espalhados: (a) o PDF "Unidades em débito" que chega por e-mail (`inadimplencia.py` + `localizador.py`, agnóstico de layout, **bom**); (b) o balancete baixado do portal (`administradora.py`, por seletores de config); (c) o canal de comunicação (regras de texto). Não existe um contrato único `Administradora` com operações (obter inadimplência, obter balancete, obter extrato, enviar solicitação) e implementações intercambiáveis, incluindo "sem administradora / síndico direto". `administradora.existe: false` existe na config, mas não está provado por teste que o sistema opera sem ela.
**Avaliação:** a independência da Prosind **na prática já existe** (nada obrigatório exige a Prosind), mas ainda não está **formalizada nem testada**.

## 2. Dependências de Google Sheets e Google Drive

Este é o maior acoplamento do produto em produção.

| Onde | Dependência | Gravidade |
|---|---|---|
| **Produção do Green** (fora do repo) | Planilhas Google são o banco de fato: pendências, contratos, manutenção, relatos, execuções, alertas emitidos, histórico financeiro. O Drive guarda as regras do Claude (módulos `regras-*.md`), documentos e backups. | **Alta** |
| `core/regras/planilhas.md` e `core/planilhas/*.md` | O "esquema" do produto é descrito como abas de planilha, com colunas A:N, "dono de cada coluna" e regras que só fazem sentido em planilha (fórmulas, abas, escrita em pedaços de 40.000 caracteres em CSV por limite de célula). | **Alta** (regra de negócio no formato da planilha) |
| `core/prompts/*.md` (10 prompts) | Todos pressupõem conectores Gmail, Drive e Sheets **do Claude**. | **Alta** (ver seção 4) |
| `core/regras/conectores.md` | Lições do conector do Drive (não edita arquivo, só mexe no que criou, lixeira). Específicas de um fornecedor. | Média |
| `src/condoos/` | **Nenhum código usa Sheets ou Drive.** `importador.py` lê CSVs; `modelos.py` é o esquema relacional. `seguranca.py` só menciona Drive para recusar `data/` em pasta sincronizada. | **Bom** |
| `plano.md` decisão 3 e CO-027 | Decisão registrada: Sheets vira **espelho somente leitura** (banco → planilha); sem sincronização de mão dupla. CO-027 ainda não feito. | Alinhado com a diretriz 6.2; pendente |
| Gmail | O motor usa a **Gmail API direta** (`gmail.py`, OAuth, PKCE), sem Google Sheets/Drive. O Gmail é fornecedor de e-mail, não de persistência. | Aceitável; precisa de interface (seção 6) |

**Avaliação:** o motor já tem a persistência certa (SQLite com migrações Alembic, "Postgres depois" declarado em `db.py`). O que falta é **cortar o cordão**: a produção ainda escreve em Sheets e o motor só importa CSV. Enquanto a síndica/Claude escrevem na planilha e o motor escreve no banco, há **duas fontes de verdade**.

## 3. Dependências de Claude e de outros LLMs

| Onde | Situação | Avaliação |
|---|---|---|
| `src/condoos/llm.py` | `completar(backend, prompt, Modelo)`: backend plugável por API compatível com OpenAI (Ollama, vLLM), padrão **local**; nuvem só com `llm.permitir_nuvem: true`; saída validada por pydantic e rejeitada se fora do esquema; prompt anonimizado (CPF, CNPJ, telefone, e-mail). Sem `llm.backend` na config, o módulo fica **desligado**. | **Muito bom** e já em linha com 4.3. Faltam: log de execuções e custo, retentativa/fila, registro de origem, backend Anthropic nativo (hoje só "compatível com OpenAI"). |
| `src/condoos/inferencia.py` + `propostas.py` | LLM só **propõe** ("parece feito, confirme"); aprovação humana (`ok P3`); abaixo de 0,7 de confiança é descartado; mudança estrutural nunca é aplicada por código. Conjunto de avaliação em `tests/fixtures/avaliacao_pendencias.json`. | **Exemplar** de "IA não é fato confirmado". |
| `core/prompts/*`, `core/regras/*`, `core/memoria/*`, `core/skills/*` | Escritos **para o Claude executar**. Rotinas inteiras (processar e-mails, alertas semanais, conferência do Drive, compra recorrente, gestão documental, painel) só existem como prompt. | **Alta** dependência: sem o Claude, essas rotinas não rodam. |
| Memória do projeto (`CLAUDE.md.tpl`, módulos `regras-*.md`) | O "comportamento" do sistema em produção é a memória do Claude (14 seções) + módulos. Há teste de fidelidade para a memória gerada não perder regra (`scripts/check_fidelidade.py`). | Média/alta: é um acoplamento a um formato de memória específico do Claude. |
| Menções a Claude no produto | README ("Gestão condominial com o Claude"), painel ("Pergunte ao Claude"), `docs/`. | Posicionamento de produto ainda cita o fornecedor. Marca/texto, não arquitetura. |

**Funções essenciais sem IA:** já determinísticas no motor — vencimentos, inadimplência por PDF (sem LLM, `localizador.py` por probabilidade e conta fechando), e-mail semanal, vitrine, conciliação, pedido de limpeza, calendário de dias úteis, jobs idempotentes, escrita única com histórico. **Função essencial ainda só via IA em produção:** triagem de e-mails que atualiza o painel/pendências (rotina "e-mails atualizam o painel") — ver `lacunas-producao-vs-produto.md`.

## 4. Dependências de Claude Code / Claude como ambiente de execução

| Item | Hoje | Diretriz |
|---|---|---|
| **Agendamento em produção** | Tarefas agendadas do Claude (sessão nova por disparo, prompt curto, aba Execuções). O motor tem `condoos executar <id>` (catch-up de execuções perdidas) para ser chamado por `launchd`/cron, mas **a geração do launchd (CO-052) não existe** e o motor roda em "sombra". | Depende de ambiente do Claude → precisa agendador próprio |
| **Onde o motor roda** | MacBook Air do operador, que dorme (decisão 2 do plano). `CO-062` (servidor) em aberto. | Não é infraestrutura de produto; é uma máquina pessoal |
| **Dashboard / painel ao vivo** | Artefato do Claude (runtime de artefatos), "Pergunte ao Claude", caixa de relato gravando em planilha. **O HTML não está no repositório** (pendência declarada na 0.10.0). | Depende do plano e da conta de quem abre (decisão em aberto nº 3 do inventário) |
| **E-mail semanal** | Dois caminhos: prompt do Claude (produção atual, "vitrine-semanal.md") e motor Python (`vitrine.py`/`email_semanal.py`, sombra). O motor aceita financeiro e "Você sabia?" **prontos por JSON** (`--financeiro`, `--voce-sabia`), que na prática alguém ou algum LLM precisa produzir. | Motor existe; falta ligá-lo e resolver a origem do financeiro |
| **Skills** (`core/skills`, `.claude/skills`) | Skills do Claude Code para desenvolvimento e promoção Green→núcleo | **Adequado**: são ferramenta de desenvolvimento. Observação: os links `.claude/skills/*` do pacote apontam para `../../skills/…`, que não existe (o diretório é `core/skills/`); estão quebrados. |
| Interface própria | Não há aplicação web, API, usuários nem sessão. Só CLI + Telegram + e-mail. | Falta a camada de apresentação própria |

## 5. Variáveis ainda específicas do Green Village

A separação é boa: `core/` não tem nomes de condomínio, pessoas, fornecedores, e-mails ou valores (a regra está no `CLAUDE.md` e é validada por `ferramentas/aplicar.py validar`). Os pontos restantes:

| Local | O que é específico | Ação sugerida |
|---|---|---|
| `scripts/check_fidelidade.py:177` | Condomínio padrão `green-village` | Exigir o argumento ou usar `_exemplo` |
| `tests/test_aplicar.py`, `tests/test_fidelidade.py` | Testes que dependem de `green-village` (config versionada, "Ed. Green Village" no e-mail renderizado, `CLAUDE.atual.md` e `privado.yaml` locais) | Trocar por `_exemplo`; manter o Green só como teste de regressão opcional |
| `condominios/green-village/config.yaml` | Nomes de terceirizada e de **fornecedores concorrentes**, com códigos de proposta, e quadro de funcionários **em arquivo versionado** (linhas ~97-103 e ~205-216); `PROSIND_CPF` | Dado de fornecedor e do quadro deve ir para cadastro/`privado.yaml`; o nome da variável de ambiente deve ser neutro |
| `src/condoos/calendario.py` | Feriados nacionais calculados no código (Brasil); **estaduais e municipais já vêm da config** (BH 15/08 e 08/12) | **Correto.** O comentário do CHANGELOG cita Green/BH; só documentação |
| `src/condoos/importador.py`, `modelos.py` | Estrutura de pendências com códigos M#, C#, L#, O#, E# (manutenção, contrato, limpeza, obras…) | Códigos são convenção do produto (`core/regras/codigos-e-status.md`), não do Green; revisar se são extensíveis por config |
| `core/prompts/*` | Texto em pt-BR; quadro "Você sabia?"; prefixos de assunto já configuráveis (`rotinas.prefixo_*`) | Aceitável: o produto é brasileiro por escopo |
| Modelo de dados | **Não há** blocos, unidades, moradores, proprietários, vagas ou fornecedores como entidades. `condominio.blocos/unidades` são só números na config. Unidades aparecem em `inadimplencia` como texto. | Lacuna de domínio, não vazamento do Green (seção 8) |
| `condominios/green-village/regras-locais.md` | Regras locais | **Correto** onde está |

**Veredito:** não encontrei nome de condomínio, pessoa ou fornecedor dentro de `src/` nem de `core/`. A generalização de **dados** está feita; a de **funcionalidade** (unidades, moradores, fornecedores como entidades) ainda não existe.

## 6. Regras de negócio codificadas de forma particular

| Regra | Onde | Observação |
|---|---|---|
| Inadimplência conta só parcelas com mais de 45 dias; vencimento dia 10 | `config.financeiro.*` | Parametrizada |
| Fundo de reserva = saldo real no banco, nunca o saldo contábil; resultado como superávit/déficit | `vitrine.py` (`Financeiro.fundo_valor`), `vitrine-semanal.md` | **Regra de curadoria do Green virada regra do núcleo.** Plausível em geral, mas não está parametrizada nem testada com outro condomínio. Confirmar com quem entende de contabilidade condominial |
| Inadimplência exibida só em dois totais anônimos na vitrine | `vitrine.py` | Política de privacidade; deveria ser política configurável por condomínio |
| Vitrine exclui grupos de manutenção (ex.: seguro) e mensalidades | `vitrine.excluir_grupos_manutencao` | Parametrizada |
| Curadoria "menos fadiga": 3 ações, 3 pontos de atenção, 3 perguntas | `painel.py` (limites validados no esquema pydantic) | Decisão de produto fixa em código; deveria ser configuração |
| "Regra de 3 orçamentos" para cotações; "manter, não avaliar concorrentes" | `core/regras/cotacoes.md`, config terceirizadas | Regra de gestão: parametrizar (nº de cotações, exceções) |
| Pontos facultativos (Carnaval, Corpus Christi) não contam como dia útil | `config.calendario.pontos_facultativos_nao_uteis` | Parametrizada |
| Pedido de limpeza: primeiro dia útil a partir do `compras.limpeza.dia_inicio` | `limpeza.py` + config | Parametrizada |
| Telegram como único canal de entrada; só "autorizados" | `relatos.py`, `privado.telegram.autorizados` | Canal fixo; ver abstração de canais (seção 7) |
| Estados `rascunho`/`sombra`/`producao` | `config.aplicacao.situacao`, `seguranca.exigir_producao` | **Ótimo** mecanismo de segurança de implantação |

## 7. Riscos de escalabilidade

1. **Um SQLite por condomínio, em um notebook.** WAL e `BEGIN IMMEDIATE` com trava de arquivo (`escrita.lock`) servem a dezenas de condomínios, não a centenas, e a trava é por máquina. Sem servidor, backup fora da máquina (CO-014 aberto) ou alta disponibilidade.
2. **Agendador por condomínio, disparado de fora.** `condoos executar <id>` roda um condomínio por vez; não há agendador central que percorra todos os tenants, controle concorrência, filas por tenant ou limite de custo/uso.
3. **Sem fila de trabalho de verdade.** Há `job_runs` idempotentes e a fila `relatos`, mas não um mecanismo de tarefas em segundo plano com retentativa e backoff.
4. **LLM sem governança de custo.** Não há contabilidade de tokens, cotas por condomínio, nem log de execução com origem.
5. **Observabilidade mínima.** `status` e `job_runs`; sem log estruturado, métricas, alerta de falha ao operador (CO-051 aberto).
6. **OAuth do Gmail.** App em modo "Testing" expira refresh token em 7 dias; publicar exige domínio verificado e política de privacidade (CO-064). Verificação do Google necessária antes de ~50 condomínios (CO-061). Gmail com **uma conta do operador por condomínio** não escala sem convite automatizado (já há `gmail-convite`).
7. **Produto parado na síndica.** O onboarding exige operador técnico: só o convite do Gmail está automatizado (`onboarding.py`, `gmail-convite`); o `condoos novo` guiado (CO-050) não existe.
8. **Escrita única, mas sem leitura por papel.** Toda a camada assume um único operador por condomínio.

## 8. Lacunas de segurança e multi-tenancy

### Já bom
- Isolamento **por construção**: um banco, uma pasta de dados (`data/<id>/`, 0700), uma trava por condomínio; o `id` é validado para não virar caminho (`config._id_seguro`). CO-015 (teste de isolamento) está no plano.
- Segredos no cofre (Keychain/variável de ambiente), nunca em arquivo versionado; `privado.yaml` fora do Git; varredura de dados sensíveis em `validar`; pré-commit e CI.
- Permissões de arquivo verificadas (`prontidao`); recusa de `data/` em pasta sincronizada para `producao`.
- Estados de instância impedem efeito externo fora de `producao`.
- Anonimização de CPF, CNPJ, telefone e e-mail antes de LLM; inadimplência por unidade e sem nome; descarte da descrição do extrato.
- Escrita única (`Repositorio`) com auditoria (`_auditar`), sem método de exclusão.

### Lacunas
| # | Lacuna | Gravidade |
|---|---|---|
| S1 | **Não há usuários, papéis nem permissões.** Nenhum conceito de síndico × conselheiro × morador × prestador no modelo de dados. O único "controle de acesso" é a lista de IDs do Telegram. As diretrizes pedem portal de moradores e permissões por papel. | Alta |
| S2 | **Isolamento multi-tenant não está provado por teste** (CO-015 aberto). Hoje o isolamento depende de convenção de pasta e de o `cid` correto ser passado. Não há `condominio_id` nas tabelas, então **migrar para um banco compartilhado/Postgres exigirá reescrever o esquema** (chave de tenant em todas as tabelas, e/ou schema por condomínio). | Alta |
| S3 | **Sem autenticação de operador** além de quem tem acesso ao notebook/shell. | Alta (para vender) |
| S4 | **Sem backup cifrado e restauração testados** (CO-014). | Alta |
| S5 | **LGPD:** política de retenção/expurgo (CO-016) e registro de bases legais não implementados; relatos do Telegram e áudios guardam dado de morador. | Média/alta |
| S6 | Dados de produção em **Google Sheets/Drive** dependem do compartilhamento da conta de uma pessoa; permissões do Drive não são modeladas no produto. | Alta (enquanto durar) |
| S7 | Painel como artefato do Claude: privacidade depende do plano e do compartilhamento de quem abre (CO-017 só verificável em parte). | Média |
| S8 | Credencial do portal da administradora (`portal_usuario/senha`) por condomínio no cofre local do Mac; sem rotação ou auditoria. Playwright com sessão logada é superfície sensível. | Média |
| S9 | **Segredo OAuth que apareceu em print** (CO-065) foi marcado como descartado pelo dono; registrar a decisão e o risco residual. | Registrar |
| S10 | **WhatsApp:** hoje só links `wa.me` (seguro). Qualquer automação não oficial viola os termos e a LGPD; usar a Cloud API oficial se for automatizar (decisão em aberto 2). | Decisão |

## 9. Componentes já corretamente generalizados

- **Configuração por condomínio** (`condominios/<id>/config.yaml` validada por pydantic + `privado.yaml` fora do Git + `_exemplo` sintético) e catálogo de variáveis (`core/variaveis.md`). Condomínios já provados: Green, Yellow (teste real de Gmail), `_exemplo`.
- **Núcleo `core/` sem dados de condomínio**, imposto por `validar` e pelo CLAUDE.md.
- **Calendário** com feriados nacionais calculados e locais por config.
- **Vencimentos** (manutenção, contratos, garantias) com aritmética de meses segura e janelas por config.
- **Inadimplência por PDF de qualquer layout** + **localizador por probabilidade**, independentes da administradora.
- **Conciliação bancária** OFX/CSV × relatório, independente da administradora.
- **Execução de jobs** idempotente, com recuperação e janela de catch-up; estados `rascunho/sombra/producao`.
- **Camada LLM opcional**, plugável, local por padrão, com validação e propostas com aprovação humana.
- **Repositório de escrita única** com auditoria e sem exclusão; migrações Alembic; esquema relacional já com `pydantic`/SQLAlchemy 2.
- **Cofre** de segredos; segurança de arquivos e pasta de dados.
- **Pedido de limpeza**, **vitrine**, **e-mail semanal** (Jinja2) e **painel v4** como código determinístico parametrizado.
- **Onboarding do Gmail** (`docs/onboarding-cliente.md`, convite com PKCE); o onboarding completo do condomínio (CO-050) ainda é manual.
- **Disciplina de engenharia:** CI com matriz Python 3.11–3.13, ruff, pré-commit, CHANGELOG com "Como aplicar", `apply.md`.

## 10. Outras observações

- `docs/estado-2026-12-15.md` já registra quatro decisões em aberto que tocam as diretrizes: áudio (Whisper descartado × memória do projeto diz o contrário), WhatsApp não oficial, painel fora do Claude e memória-modelo curta. As diretrizes de 17/12 respondem as duas últimas (painel fora do Claude; independência de execução) e reforçam a segunda.
- O repositório `laninhaso/condo_os` estava **vazio** quando esta sessão começou. O CHANGELOG fala em um "repositório do GitHub (0.9.0)" que não é este. O baseline importado vem do `.zip` do Drive. É preciso confirmar onde mora o repositório oficial e se este é o destino correto (ver pendências no final de `roadmap-arquitetural.md`).
- Dependências de runtime são enxutas (PyYAML, pydantic, SQLAlchemy, alembic, croniter, Jinja2, pypdf); Playwright e faster-whisper são opcionais. **Nenhum SDK de LLM** é dependência.
