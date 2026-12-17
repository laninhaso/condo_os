# Changelog

Formato: [SemVer](https://semver.org/lang/pt-BR/). Cada versão tem uma parte "Como aplicar", com o que muda para quem já usa o núcleo num condomínio. O procedimento geral está em `apply.md`.

- **MAIOR**: muda a estrutura da config ou remove variável (exige migrar `config.yaml`).
- **MENOR**: variável, regra, prompt, planilha ou skill nova, compatível com a config anterior (pode exigir preencher variável nova).
- **CORREÇÃO**: texto ou regra corrigidos sem variável nova.

## [Sem versão] — 2026-12-17 — diretrizes estratégicas e diagnóstico (só documentação)

Registra `docs/diretrizes-estrategicas.md`, `docs/diagnostico-arquitetural.md`, `docs/roadmap-arquitetural.md` e `docs/lacunas-producao-vs-produto.md` e acrescenta a seção de diretrizes ao `CLAUDE.md`. Nenhum código, config, núcleo ou produção foi alterado; `VERSION` continua 0.10.0.

**Como aplicar:** nada.

## [Sem versão] — 2026-12-17 — plano going forward em cards (só documentação e ferramenta de planejamento)

Acrescenta `docs/plano-going-forward.md`, `docs/plano/` (57 cards em 6 fases, índice gerado e 4 anexos), `ferramentas/cards.py` (validador e gerador do índice) e `tests/test_cards.py`. Nenhum código do motor, config, núcleo ou produção foi alterado; `VERSION` continua 0.10.0.

**Como aplicar:** nada.

## [0.10.0] — 2026-12-17 — o que nasceu no primeiro condomínio entre 12 e 15/12: painel ao vivo, vitrine e rotinas enxutas

### Por quê
Entre 12 e 15/12/2026 a operação real mudou de forma: o e-mail semanal virou **vitrine** (só o que foi feito), as pendências passaram para um **painel ao vivo**, os dados saíram da memória para as planilhas (aba Cadastro do condomínio), a memória ficou curta com **módulos** `regras-*.md`, e as rotinas passaram a abrir **sessão nova** com **verificação barata** antes de ler regras. Esta versão leva isso ao núcleo e dá ao motor Python as duas peças que mais consumiam LLM.

### Motor (sem LLM)
- `vitrine.py` + `condoos vitrine <id>`: monta a vitrine do banco (concluídos no mês, em andamento, barra de progresso, feitos da semana a partir dos históricos datados e do Histórico da manutenção, quadro "Manutenção no ano" sem seguro e sem mensalidades, financeiro com inadimplência em dois totais anônimos, próximos passos) e desenha HTML com estilos inline (paleta da config) + versão texto. Financeiro e "Você sabia?" entram prontos por JSON (`--financeiro`, `--voce-sabia`); sem eles, lacuna "—" ou cartão omitido. Textos passam por `llm.anonimizar`.
- `painel.py` + `condoos painel-semana <id>`: esquema pydantic do JSON v4 (seções, selos, limites de 3 ações, 3 pontos de atenção e 3 perguntas, mensagens citadas precisam existir, WhatsApp só com DDD + número), curadoria por regras (manutenção vencida e contrato em alerta primeiro; resto vai para a fila), WhatsApp automático com o DDD padrão, e gravação em CSV de pedaços de 40.000 caracteres (`--validar` confere um JSON feito por pessoa ou LLM).
- Testes: `tests/test_fase6.py` (11) e `tests/fixtures/semana_v4_sintetica.json`.

### Núcleo (texto)
- `core/regras/rotinas.md`: uma responsabilidade por rotina, sessão nova, prompt curto sem ids, arquivos de regras achados por título e pasta, verificação barata, aba Execuções, corte, teste com "[TESTE]".
- `core/regras/memoria-operacional.md`: planilha = dados, Drive = documentos, regras em módulos; procedimento para informação nova; protocolo de versão dos arquivos (backup em "Backups de regras", **nunca lixeira**, apontadores ao mudar de pasta). `memoria.md` corrigido (não manda mais para a lixeira).
- `core/memoria/modulos/`: modelos de `regras-processamento-emails.md`, `regras-gestao-documental.md` (alertas da semana, rotinas, versão) e `mapa-correspondencia.md`.
- `core/prompts/`: `emails-atualizam-painel.md`, `alertas-semanais.md`, `conferencia-drive.md`, `vitrine-semanal.md`; `email-semanal.md` passa a ser plano B.
- `core/planilhas/`: `relatos.md/.csv` (fila A:N com estado, tentativas e trava), `cadastro-condominio.md/.csv`, aba Equipamentos na Manutenção, coluna K "Origem" em Pendências, abas Execuções e Alertas emitidos no Registro.
- `core/interfaces/painel-formato-v4.md` e `painel.md` (comportamento ao vivo, Pergunte ao Claude, fila, replicação).
- Variáveis novas: `rotinas.*`, `vitrine.*`, `privado.paineis.painel_url`, `privado.drive.backups_regras_id`.
- Inventário do que mudou no primeiro condomínio e para onde foi: `docs/estado-2026-12-15.md`.

### Pendências desta versão (não feitas de propósito)
- O HTML do painel não está no repositório: precisa ser exportado do artefato em produção e generalizado (ids → variáveis). Ver `core/interfaces/painel.md`.
- A memória-modelo (`CLAUDE.md.tpl`) ainda é a grande (14 seções). Dividi-la em memória curta + módulos exige refazer o teste de fidelidade contra a memória atual de produção, que também mudou; fica para a 0.11.0.
- O motor ainda não tem tabela de Melhorias nem de Histórico financeiro: a vitrine recebe o financeiro por JSON.

**Como aplicar:** `aplicacao.versao_core` = `0.10.0`; acrescente `rotinas:` e `vitrine:` à `config.yaml` (veja `condominios/_exemplo/`) e `drive.backups_regras_id` e `paineis.painel_url` ao `privado.yaml`. Sem migração de banco. Para trocar uma rotina em produção pelos prompts novos, siga `apply.md` (aprovação de quem administra).

## [0.9.0] — 2026-12-11 — conciliação bancária e balancete no portal da administradora

- **Conciliação** (`conciliacao.py`, `condoos conciliar <id> extrato razao`): extrato do banco (OFX 1.x/2.x ou CSV) × relatório da administradora (CSV). Cada lançamento casa uma vez, com mesmo valor e datas até `--tolerancia` dias (padrão 3). Tudo em Decimal: diferença apontada ao centavo; id repetido no extrato é sinalizado; relatório vai para `data/<id>/saida/`. Só data e valor são usados: a descrição do extrato (pode ter nome de morador) é descartada. O comando sai com código 1 se não fecha.
- **Balancete no portal** (`administradora.py`, job `balancete`): Playwright com usuário e senha só do cofre (`portal_usuario`, `portal_senha`), sem captura de tela, vídeo ou trace; erro nunca carrega texto da página. O portal é descrito em `administradora.portal` na config (url, seletores, cron). Plano B: se `data/<id>/administradora/balancete-AAAA-MM.pdf` já existe (baixado à mão), o job não abre o portal; em `rascunho` nunca abre. Playwright é opcional (`pip install -e '.[portal]'` e `playwright install chromium`).
- Não testado contra um portal real: os seletores de cada administradora precisam ser preenchidos e conferidos por quem opera.

**Como aplicar:** `aplicacao.versao_core` = `0.9.0`. Conciliação não exige nada. Para o portal: `pip install -e '.[portal]'`, `playwright install chromium`, `condoos cofre <id> portal_usuario` e `portal_senha`, bloco `administradora.portal` na config e `modulos.balancete: true`.

## [0.8.0] — 2026-12-11 — LLM pontual e propostas com aprovação

- **Camada LLM** (`llm.py`): `completar(backend, prompt, Modelo)` com saída validada por pydantic (fora do esquema é rejeitada, sem "consertar"), prompt anonimizado (CPF, CNPJ, telefone, e-mail) e backend plugável por API compatível com OpenAI (Ollama, vLLM). Servidor fora da máquina só com `llm.permitir_nuvem: true`. Sem `llm.backend` na config o módulo fica desligado.
- **Propostas** (`propostas.py`, tabela `propostas`, migração 0005): sugestão de LLM ou de pessoa com risco × retorno. Proposta aberta ou rejeitada nunca altera nada; aprovada de tipo `pendencia-concluida` marca a pendência como Resolvida (com histórico); mudança estrutural (regra, job, esquema) nunca é aplicada por código.
- **Primeiro uso** (`inferencia.py`): relato livre que parece concluir uma pendência vira proposta ("parece feito, confirme"); código inventado e confiança abaixo de `llm.limite_confianca` (0,7) são descartados. No Telegram a síndica responde `ok P3` ou `não P3`. Conjunto de avaliação em `tests/fixtures/avaliacao_pendencias.json`; `condoos avaliar-llm <id>` mede o acerto do modelo configurado.
- CLI: `propostas`, `decidir`, `sugerir`, `avaliar-llm`.
- O áudio (Whisper) foi descartado pelo dono; o código fica opcional e parado.

**Como aplicar:** `condoos migrar <id>`, `aplicacao.versao_core` = `0.8.0`. LLM é opcional: para ligar, acrescente à `config.yaml` `llm: {backend: compativel, modelo: <nome>, url: http://127.0.0.1:11434/v1}` e rode `condoos avaliar-llm <id>` antes de usar.

## [0.7.0] — 2026-12-11 — Telegram e áudio (Whisper local)

- **Telegram** (`telegram.py`, `relatos.py`, `condoos telegram <id>`): só quem está em `privado.yaml: telegram.autorizados` (ids numéricos) e em conversa privada é ouvido; o resto é ignorado e nada dele é gravado. A fila é a tabela `relatos` com `(canal, update_id)` único: reiniciar não duplica nem perde. O token fica no cofre (`telegram_token`) e nunca aparece em mensagem de erro.
- **Áudio** (`transcricao.py`): baixado para `data/<id>/audio` (pasta 700, arquivo 600) e transcrito localmente com `faster-whisper` (`small` por padrão; `telegram.whisper_modelo` na config troca). Sem o motor instalado o áudio espera na fila. Dependência opcional: `pip install -e '.[voz]'`.
- **Aplicação determinística**: "M3: fornecedor confirmou para sexta" acrescenta ao histórico da pendência M3 (fonte: Telegram). Texto livre fica como relato não processado para a fase do LLM. O bot só responde à síndica em `producao`.
- Banco: colunas `update_id` e `erro` em `relatos` (migração 0004).

**Como aplicar:** `pip install -e .` (e `'.[voz]'` para áudio), `condoos migrar <id>`, `condoos cofre <id> telegram_token`, acrescente `telegram: {autorizados: [<id numérico>]}` ao `privado.yaml` (opcional: sem isso o comando recusa), `aplicacao.versao_core` = `0.7.0`. Teste com `condoos telegram <id> --uma-vez`.

## [0.6.0] — 2026-12-11 — pedido mensal de material de limpeza e dias úteis

- **Dias úteis** (`calendario.py`): feriados nacionais (Páscoa calculada, inclui Sexta-feira Santa e Consciência Negra), pontos facultativos (Carnaval, Corpus Christi; por segurança contam como não úteis, desligável com `calendario.pontos_facultativos_nao_uteis: false`) e feriados locais da config (`calendario.feriados_locais`, `DD/MM` ou `AAAA-MM-DD`). Feriado estadual e municipal não vem pronto: quem opera confere na fonte oficial e lista na config. Green: Belo Horizonte (15/08 e 08/12); feriado estadual de MG ainda precisa ser conferido e acrescentado.
- **Pedido de limpeza** (`limpeza.py`, job `limpeza-pedido`): sai no primeiro dia útil a partir de `compras.limpeza.dia_inicio` (um disparo por dia na janela do `cron`; o job só age no dia certo, e recupera se o notebook ficou desligado). Mensagem aprovada, link `wa.me` por fornecedor, e-mail direto a quem tem e-mail e resumo ao condomínio. Em `producao` não repete o que já está nos Enviados; nos outros estados vira arquivo em `data/<id>/saida/`. Atraso maior que 3 dias aparece como aviso. `condoos limpeza <id>` mostra o dia previsto e grava a pré-visualização.
- Jobs ganham `pronto` (janela) e agenda vazia = módulo desligado (`modulos.limpeza: false` não agenda).
- Banco: tabela `itens_limpeza` (migração 0003); o importador lê `material-limpeza-lista.csv`.
- Não altera a planilha de limpeza (continua só leitura).

### Como aplicar
- `aplicacao.versao_core` = `0.6.0`; `pip install -e .` e `condoos migrar <id>`; para o pedido automático, `condoos importar <id> <pasta com os CSVs>` (lista e fornecedores) e `modulos.limpeza: true`.
- Green: a produção continua com a tarefa agendada atual; o motor só roda em modo sombra (gera arquivo) até a síndica aprovar a troca.

## [0.5.0] — 2026-12-11 — motor, segurança P0 e fase 1 (vencimentos, inadimplência, e-mail semanal)

### Fase 1
- **Vencimentos** (`vencimentos.py`, job diário 06:00): situação de manutenção (`Vencido`, `Vence em breve`, `Em dia`) e de contratos (inclui `Prazo de aviso perdido`), data-limite do aviso e próxima manutenção, com aritmética de meses segura (31/01 + 1 mês = 28 ou 29/02). Janelas em `vencimentos.*` (padrões 30/60/60 dias). Idempotente.
- **Inadimplência por PDF, qualquer layout** (`inadimplencia.py`, tabela nova `inadimplencia`, migração 0002): relatórios de administradoras não têm padrão, então o analisador não usa colunas fixas: transforma o texto em fichas (unidade, competência ou vencimento, valor, totais) e interpreta a sequência. Cobre uma linha por unidade, uma linha por parcela, seções por unidade, blocos, colunas de multa e juros, coluna de nome (ignorada), meses por extenso e `MM/AAAA`; remove CPF, CNPJ e telefone antes de ler. Se a conta não fecha (parcelas × valor, subtotal, total geral), falta data de referência ou há ambiguidade, o relatório é recusado com a lista das unidades e nada é gravado: nunca vira "zero inadimplentes". `condoos inadimplencia <id> arq.pdf --diagnostico` mostra o que foi entendido. Só grava parcela com mais de `financeiro.inadimplencia_dias` (45) de atraso, contados do vencimento do relatório ou, na falta, do dia `financeiro.dia_vencimento` (padrão 10). Job diário 06:30 acha o relatório entre os anexos recentes **por probabilidade** (`localizador.py`), sem depender do nome do arquivo: pesos de metadados (nome, assunto, remetente, recência), pontuação do conteúdo (vocabulário e estrutura de tabela) e, como prova decisiva, o analisador conseguir ler unidades e parcelas com as contas fechando. Balancete, boleto e ata são descartados; relatório já registrado não repete; o resumo do job mostra os candidatos e os motivos. Nada sai da máquina (sem LLM). PDF digitalizado (sem texto) ainda não tem OCR.
- **E-mail semanal** (`email_semanal.py`, templates Jinja2 em `src/condoos/templates/`): ações da semana (até 3, por regra), manutenção com botão WhatsApp/e-mail, contratos, garantias, inadimplência por unidade, pendências. O mesmo `montar()` serve a teste, sombra e produção; só em `producao` sai pelo Gmail, nos outros estados vira arquivo em `data/<id>/saida/`. `condoos email-semanal <id> --para EMAIL` envia um teste com prefixo `[TESTE]`.
- **Gmail** (`gmail.py`, só biblioteca padrão): enviar, buscar, baixar anexo; credenciais no cofre; `condoos gmail-autorizar <id>` faz a autorização no navegador. Não foi exercitado contra o Google real nesta versão (testes usam HTTP simulado).
- **Convite de autorização do Gmail** (`onboarding.py`): `condoos gmail-operador` (app OAuth do operador, uma vez), `gmail-convite <id>` (link com PKCE + mensagem pronta para a síndica) e `gmail-concluir <id>` (confere que a conta é a do condomínio antes de guardar). A síndica só clica e devolve um endereço; nada é instalado no computador dela. Desenho em `docs/onboarding-cliente.md`.
- Dependência nova: pypdf. Escopo OAuth: `gmail.modify`.
- Fora desta versão: cartões financeiros do e-mail (balancete, CO-020), orçamentos e extraordinários.

### Como aplicar (instâncias existentes)
- Atualize `aplicacao.versao_core` para `0.5.0`, rode `pip install -e .` e `condoos migrar <id>` (cria a tabela `inadimplencia`).
- Troque `aplicacao.situacao` do `config.yaml` por `rascunho`, `sombra` ou `producao` (Green: `sombra`).
- Rode `chmod 600 condominios/<id>/privado.yaml` (ou `condoos corrigir-permissoes <id>`) e `python3 ferramentas/aplicar.py prontidao <id>`.
- Se `data/` estiver numa pasta sincronizada, defina `CONDOOS_DATA` para fora dela.


- Pacote `src/condoos/`: config validada (pydantic), banco SQLite em WAL com migrações (Alembic), camada única de escrita (lock de arquivo + `BEGIN IMMEDIATE`, auditoria de cada alteração, sem exclusão), executor de jobs idempotente com registro em `job_runs` e recuperação de execuções perdidas, importador dos CSVs das planilhas e CLI (`PYTHONPATH=src python3 -m condoos migrar|importar|jobs|executar|status <id>`).
- Dependências novas: pydantic, SQLAlchemy, Alembic, croniter, Jinja2. Dados do motor em `data/<id>/` (ignorado pelo Git).
- **CI** (`.github/workflows/ci.yml`): em todo PR e em push na `main`, `validar` + testes em Python 3.11, 3.12 e 3.13, `ruff` e um job `ci-ok` que resume o resultado. Dependabot semanal para pip e GitHub Actions.
- `pyproject.toml` (`pip install -e .`, comando `condoos`, `requires-python >= 3.11`). Python mínimo real: 3.11, confirmado em ambientes limpos; `tarfile filter` só é usado quando existe.
- Lint com `ruff` (E4, E7, E9, F) e correção dos avisos existentes.
- **P0 de segurança e prontidão** (`src/condoos/seguranca.py`, `src/condoos/cofre.py`):
  - `aplicacao.situacao` agora é `rascunho`, `sombra` ou `producao` (texto livre é recusado por `validar` e pela config). Job que age fora do banco chama `ctx.exigir_producao(...)` e falha com mensagem clara fora de `producao`; `renderizar --producao` exige estado e prontidão.
  - `aplicar.py prontidao <id>` / `condoos prontidao <id>`: `privado.yaml` completo (sem branco, sem valor de exemplo, ids e e-mails no formato), memória sem lacuna, versão do núcleo, permissões e pasta de dados fora de nuvem. `condoos promover <id>` só avança de estado com prontidão ok.
  - Permissões: `privado.yaml`, `.env` e `data/<id>/` precisam ser 600/700 (`validar` e `prontidao` reprovam; `condoos corrigir-permissoes` conserta).
  - Pasta de dados em iCloud, OneDrive, Dropbox ou Google Drive: aviso fora de produção, recusa em produção. `CONDOOS_DATA` muda o local.
  - Cofre: variável `CONDOOS_<ID>_<NOME>` ou Keychain do macOS (`condoos cofre <id> <nome>`); o valor nunca vai para a linha de comando.
  - `varrer` agora também pega tokens (Google, Telegram, GitHub, chave de API, chave privada) e recusa arquivos de dado/segredo no Git (`.env`, `privado.yaml`, bancos, áudios, `*.pem`). `.pre-commit-config.yaml` com gitleaks e as duas verificações.
- Testes: `tests/test_seguranca.py` e `tests/test_fase0.py` (inclui escrita concorrente de 4 processos e recuperação com o notebook desligado).

## [0.4.0] — 2026-12-11 — memória gerada fiel à de produção

### Por quê
O `memoria/CLAUDE.md` gerado para o Green tinha ~3,5 KB; o de produção tem ~31 KB. Trocar um pelo outro perderia regras (contratos, financeiro, inadimplência, melhorias, estrutura do Drive, decisões datadas).

### Mudou
- `core/memoria/CLAUDE.md.tpl` reescrito com as 14 seções da memória de produção (Contexto, Prioridades, Regras de trabalho, Comunicados, Mensagens a terceiros, Fontes, Tarefas agendadas, E-mail semanal, Manutenção, Contratos, Material de limpeza, Melhorias e eventos extraordinários, Documentos, Estrutura do Drive) e o marcador de fim. As regras genéricas estão no núcleo; módulo desligado tira a seção.
- A memória gerada é **autossuficiente**: nenhuma referência a arquivo do repositório, porque as tarefas na nuvem não o leem. O que a tarefa precisa ler está no próprio texto ou em arquivo do Drive com id vindo do `privado.yaml`.
- `compras.limpeza.dia_fim` do Green: 27 → 24 e cron `20-24`, que é o que a tarefa em produção faz (a config da 0.3.0 divergia da memória de produção).

### Adicionado
- `condominios/<id>/regras-locais.md`: blocos `<!-- local: chave -->` com o que só existe naquele condomínio. Entra no modelo por `{{local.chave}}`; bloco ausente = texto genérico da seção. Nome de pessoa, e-mail, telefone e id ficam como `{{privado.*}}`.
- Variáveis novas: `gestao.ela`, `gestao.dela`, `gestao.sozinha`, `email_semanal.dia`, `email_semanal.paleta.primaria_nome`/`fundo_nome`/`destaque_nome`, `financeiro.inadimplencia_dias` (45), `local.*`.
- `scripts/check_fidelidade.py` + `condominios/<id>/fidelidade-excecoes.yaml` (o que é histórico e não precisa estar no gerado, com motivo) + `tests/test_fidelidade.py`.
- `aplicar.py`: `ler_locais`, `renderizar_memoria`; `validar` confere blocos e variáveis do `regras-locais.md`.
- Chaves novas no `privado.exemplo.yaml` do Green (advogado, arquivos, fornecedores, e demais ids e URLs que a memória cita).

### Como aplicar
- **Condomínio existente (config):** acrescentar `gestao.ela`, `gestao.dela`, `gestao.sozinha`, `email_semanal.dia`, `email_semanal.paleta.*_nome`, `financeiro.inadimplencia_dias`; subir `aplicacao.versao_core`. Regras que só existem no prédio vão para `regras-locais.md` (opcional).
- **Green Village:** a memória no Drive **não muda sozinha**. Para conferir: copiar o `CLAUDE.md` do Drive para `condominios/green-village/CLAUDE.atual.md` (fora do Git), manter o `privado.yaml` e rodar `python3 scripts/check_fidelidade.py`. Só depois da aprovação da síndica, gravar `saida/green-village/memoria/CLAUDE.md` como arquivo novo e mandar o antigo para a lixeira (`apply.md`).
- Diferenças intencionais do gerado em relação à produção: a linha 7 do cabeçalho (registro de edições) vira a versão do Condomínio OS; autoria e datas das decisões ficam em linhas "Datas e autoria"; a skill se chama `cotacao-fornecedores`; a seção "Ordem" do e-mail inclui Melhorias, que a seção 12 já exigia.
- A regra de busca da memória segue a da produção ("se vier mais de um, o mais recente"). `core/regras/memoria.md` e a nota 1 de `apply.md` (0.3.0) propõem "dois ativos = parar e avisar"; essa mudança continua dependendo da síndica.

## [0.3.0] — 2026-12-11 — núcleo genérico + configuração por condomínio

### Mudou
- Repositório reorganizado em **núcleo** (`core/`) e **condomínios** (`condominios/<id>/`). Tudo que é de um prédio virou variável `{{...}}` no núcleo e valor em `condominios/<id>/config.yaml`.
- Prompts das tarefas reescritos a partir da transcrição literal de 11/12/2026: `core/prompts/email-semanal.md` (4 passos completos, seções ligadas aos módulos), `compra-recorrente.md`, `gestao-documental.md` (versão recorrente proposta), `conferencia-email-semanal.md`, `paineis.md` e o procedimento manual `plano-b-site-administradora.md`.
- Regras divididas por assunto em `core/regras/` (princípios, aprovação e envio, planilhas, códigos, memória, conectores, comunicação, financeiro, cotações, manutenção e melhorias, documentos, segurança).
- Modelos de planilha em `core/planilhas/`: um `.md` por planilha (colunas, quem escreve, regras) e `.csv` com o cabeçalho. Novos: aba Fornecedores de Melhorias e Registro de documentos processados (colunas propostas).
- Skills e memória-modelo parametrizadas (`core/skills/`, `core/memoria/CLAUDE.md.tpl`); componentes do e-mail com paleta por condomínio (`core/email/componentes.md`); rótulo do gestor no Kanban parametrizado.
- Concordância de gênero do cargo (o síndico / a síndica, do/da, ao/à, pelo/pela) passou a ser parâmetro.

### Adicionado
- `condominios/green-village/config.yaml` com os parâmetros da tabela do handoff (seção 11), sem nomes de pessoas, e-mails, ids, CPF ou dados de moradores.
- `privado.yaml` por condomínio (fora do Git) para nomes, e-mails, ids de Drive, planilhas, tarefas e painéis; `privado.exemplo.yaml` versionado só com as chaves.
- `condominios/_exemplo/`: condomínio sintético com módulos diferentes (sem limpeza, melhorias e painéis), usado como molde e em teste.
- `ferramentas/aplicar.py`: `validar`, `renderizar`, `comparar` (diferença dos textos de um condomínio entre duas versões) e `varrer` (CPF, CNPJ, telefone, e-mail real, id do Google, id de tarefa, endereço de artefato, termos do condomínio no núcleo).
- `core/variaveis.md` (catálogo; a validação falha se faltar uma variável), `apply.md`, testes em `tests/test_aplicar.py`.

### Removido
- O pacote Python `condoos/` da 0.2.0 (tenants em JSON, renderizador HTML, sincronização do Kanban em Python, cálculo do financeiro, livro-razão de promoção), com seus esquemas, testes e documentos. A lógica de operação está agora nas regras e nos prompts; o código continua no histórico do Git (commit "Importa Condomínio OS v0.2.0").
- `promotion/ledger.json`: as promoções passam a ser registradas neste CHANGELOG (skill `promover-para-condominio-os`).

### Como aplicar
- Condomínio novo: `apply.md`, "Primeira aplicação".
- Green Village: `apply.md`, "Notas por versão → 0.3.0". A produção não muda sem aprovação da síndica.
- Migração de quem tinha `tenants/<id>/` na 0.2.0:

  | 0.2.0 | 0.3.0 |
  |---|---|
  | `tenants/<id>/tenant.json → identificacao` | `config.yaml → condominio` |
  | `governanca`, `regras.estilo.assinatura` | `gestao` |
  | `agenda[...]` | `email_semanal.cron`, `compras.limpeza.*` |
  | `regras.cotacao` | `cotacoes` |
  | `regras.mensagens.ddd_padrao`, `whatsapp` | `whatsapp.ddd_padrao` |
  | `financeiro.plano_contas` | `financeiro.plano_contas` (texto com o prefixo e o que entra em cada grupo) |
  | `relatorio.visual` | `email_semanal.paleta` |
  | `assembleias.quoruns` + memória | `normas.quoruns` (com artigos) |
  | `tenants/<id>/private/instance.json` | `condominios/<id>/privado.yaml` |

## [0.2.0] — 2026-12-11 — sync do Kanban e lições do handoff

### Adicionado
- Kanban → planilha: `condoos/kanban_sync.py` e gravação direta no `templates/interfaces/kanban.html` com o conector de planilhas; fallback por e-mail.
- `condoos/financeiro.py` (plano de contas parametrizado, alerta "financeiro não chegou"), `condoos/memoria.py` (busca com `trashed = false`, escritor único).
- Renderizador: `mailto_parts`, versão texto, cabeçalho em imagem, `lint_email_mobile`.
- Prompts-modelo extraídos dos prompts reais; skill `assembleia`; parâmetros do handoff no tenant; promoção `0002`.

### Corrigido
- Inventário: memória duplicada resolvida na origem; gestão documental foi tarefa única; skill de assembleia nunca foi salva.

## [0.1.0] — 2026-12-11 — primeira extração

### Adicionado
- Modelo multi-tenant (`tenants/<id>/tenant.json` + `private/`), agenda configurável, renderizador do relatório semanal, mind map e Kanban genéricos, 13 módulos, playbook, esquemas de planilha, skills, mecanismo de promoção com livro-razão e varredura de vazamento, dois condomínios sintéticos, Green Village registrado como primeira instância.
