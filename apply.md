# Como aplicar uma versão do Condomínio OS num condomínio

O repositório tem duas partes:

- **Núcleo** (`core/`): regras, prompts das tarefas agendadas, modelos de planilha, skills, memória-modelo, e-mail e painéis, com variáveis `{{...}}`. A versão do núcleo está em `VERSION`; o que muda em cada versão está no `CHANGELOG.md`.
- **Condomínio** (`condominios/<id>/`): `config.yaml` (parâmetros não sensíveis, versionado), `privado.yaml` (nomes, e-mails e ids; fora do Git, só no computador de quem aplica) e `privado.exemplo.yaml` (a lista das chaves privadas, sem valores).

**Aplicar** uma versão é: renderizar o núcleo com a config do condomínio (`saida/<id>/`, fora do Git), comparar com o que está rodando e levar cada texto ao lugar dele (memória no Drive, prompts das tarefas agendadas, skills da conta, planilhas, painéis), sempre com a aprovação do gestor. A versão aplicada fica registrada em `aplicacao.versao_core` do `config.yaml`.

Nada aqui roda sozinho na produção. A ferramenta só gera texto e confere; quem leva o texto ao Drive ou à tarefa é uma pessoa ou uma conversa do projeto, com aprovação.

## Pré-requisitos

```bash
python3 -m pip install -r requirements.txt
```

```bash
cp condominios/<id>/privado.exemplo.yaml condominios/<id>/privado.yaml
```

Preencha `privado.yaml` à mão. Ele nunca leva CPF, senha ou token: o identificador do site da administradora fica só no `.env` do computador do gestor (ver `.env.example`), e a config guarda apenas o nome da variável (`administradora.login_env`).

## Comandos

```bash
python3 ferramentas/aplicar.py validar
```
Confere todas as configs contra o núcleo (variável usada e não definida, versão aplicada diferente de `VERSION`, chave privada faltando, segredo ou e-mail no `config.yaml`) e varre o repositório atrás de CPF, CNPJ, telefone, e-mail real, id do Google, id de tarefa, endereço de artefato e termos de condomínio dentro do núcleo.

```bash
python3 ferramentas/aplicar.py renderizar <id>
```
Gera `saida/<id>/` com os textos prontos. Falha se faltar alguma variável. Com `--rascunho`, o que falta aparece como `— (preencher …)`, no espírito do princípio das lacunas.

```bash
python3 ferramentas/aplicar.py comparar <id> <ref-git>
```
Mostra, para esse condomínio, a diferença entre os textos renderizados na versão `<ref-git>` (um commit ou tag) e na atual. É o que diz exatamente o que muda na memória, nos prompts e nas skills dele.

```bash
python3 -m unittest discover -s tests
```

## Primeira aplicação num condomínio novo

1. **Criar a pasta.** `cp -r condominios/_exemplo condominios/<id>` (id em minúsculas com hífens; não muda nunca). Preencha `config.yaml` (o catálogo das variáveis está em `core/variaveis.md`) e liste em `seguranca.termos_exclusivos` os nomes do condomínio, da administradora e das empresas dele. Troque o `privado.exemplo.yaml` por um com as mesmas chaves e valores vazios; preencha o `privado.yaml` local.
2. **Conta Google própria** do condomínio, com verificação em duas etapas. Conectores Drive, Sheets e Gmail só nela.
3. **Drive e planilhas.** Crie a pasta raiz e as pastas 01–09 (`core/regras/documentos.md`) e as planilhas a partir de `core/planilhas/*.csv`, pelo conector (para ele poder atualizá-las depois). Anote os ids no `privado.yaml`.
4. **Convenção e regimento** em Markdown na pasta 06. Extraia capítulo, AGO, convocação e quóruns (com artigos) para `normas` da config.
5. **Validar e renderizar.** `validar <id>` e `renderizar <id>` até não faltar nada.
6. **Memória.** Grave `saida/<id>/memoria/CLAUDE.md` na raiz da pasta do condomínio. Confira que há um único arquivo ativo e que a última linha é o marcador de fim. O que só vale para o prédio (contexto, fontes, contratos, decisões datadas) vai em `condominios/<id>/regras-locais.md`; se já existe uma memória em produção, siga "Trocar uma memória em produção" abaixo.
7. **Tarefas agendadas.** Crie uma tarefa por prompt de `saida/<id>/prompts/` cujo módulo esteja ligado, com o cron da config: e-mail semanal (`email-semanal.md`), compra recorrente (`compra-recorrente.md`, se `modulos.limpeza`). A gestão documental (`gestao-documental.md`) é opcional. O plano B (`plano-b-site-administradora.md`) e os painéis (`paineis.md`) não são tarefas agendadas: vão para as instruções do projeto.
8. **Skills.** Instale as de `saida/<id>/skills/` na conta do condomínio.
9. **Teste.** Dispare o e-mail semanal pedindo o prefixo "[TESTE]" e confira com `saida/<id>/prompts/conferencia-email-semanal.md`.
10. **Registrar.** `aplicacao.versao_core` = versão aplicada. Commit (o `privado.yaml` e a `saida/` ficam de fora sozinhos).

## Atualizar um condomínio para uma versão nova

1. **Ler o CHANGELOG** de todas as versões entre a aplicada (`aplicacao.versao_core`) e a nova, em especial a parte "Como aplicar" de cada uma.
2. **Atualizar a config.** `validar <id>` lista as variáveis novas que faltam. Preencha `config.yaml` (e o `privado.yaml` local, se a versão criou chave privada) e suba `aplicacao.versao_core`.
3. **Ver o que muda.** `comparar <id> <commit ou tag da versão aplicada>`. Separe o diff por destino:

   | Arquivo renderizado | Destino | Como aplicar |
   |---|---|---|
   | `memoria/CLAUDE.md` | memória no Drive | só a conversa dona grava, uma por vez; atualizar = criar novo + mandar o antigo para a lixeira; conferir que ficou um único ativo com o marcador de fim. Preserve as decisões datadas da seção 8: elas são do condomínio, não do núcleo |
   | `prompts/*.md` de tarefa agendada | texto da tarefa | **só com aprovação explícita do gestor** (cartão de aprovação). Editar a tarefa existente, mantendo o mesmo id; nunca criar uma duplicada nem pausar a produção |
   | `prompts/paineis.md`, `prompts/plano-b-site-administradora.md` | instruções do projeto | atualizar as instruções do projeto |
   | `skills/*/SKILL.md` | skills da conta | reinstalar a skill com o texto novo |
   | `planilhas/*.md` e `.csv` | planilhas | nunca alterar colunas, fórmulas ou linhas existentes. Coluna nova só no fim, com aprovação; planilha nova pelo conector |
   | `interfaces/*.html` | painéis | regenerar na próxima atualização semanal |
   | `regras/*.md`, `email/componentes.md` | referência das conversas e das tarefas | sem ação direta; entram pela memória e pelos prompts |

4. **Testar.** Disparo com prefixo "[TESTE]" e conferência. Se algo sair errado, volte o texto da tarefa ao anterior (o `comparar` mostra os dois lados) e registre o problema.
5. **Registrar.** Commit da config com a versão nova; se houve decisão do gestor, ela vai datada na memória.

## Trocar uma memória em produção

A memória gerada só substitui a que está no Drive depois de conferida.

1. Copie o `CLAUDE.md` do Drive para `condominios/<id>/CLAUDE.atual.md` (fora do Git: traz nomes, e-mails e ids) e mantenha o `privado.yaml` preenchido.
2. `python3 scripts/check_fidelidade.py <id>`. Ele renderiza a memória e procura cada regra do atual na mesma seção do gerado. Falha se faltar regra, valor, data ou id; se a renderização tiver lacuna; se o texto citar arquivo do repositório; ou se uma exceção de `fidelidade-excecoes.yaml` não casar mais.
3. O que for histórico ou obsoleto entra em `condominios/<id>/fidelidade-excecoes.yaml`, com motivo. Isso é decisão do gestor, não do script.
4. Só então: gravar o arquivo novo, mandar o antigo para a lixeira e conferir que ficou um único ativo com o marcador de fim (e, no Green, com a aprovação da síndica).

## Green Village: regras de proteção

O Green Village é a instância de referência e a operação dele não pode parar. Até a síndica aprovar a troca, **a produção continua nos prompts originais** e o núcleo renderizado serve de comparação.

- Não pausar, alterar ou duplicar as tarefas "E-mail semanal do condomínio" e "Pedido mensal de material de limpeza" (ids em `privado.yaml → tarefas`). Qualquer mudança no texto delas passa pelo cartão de aprovação da síndica.
- Não mover nem renomear a memória, as pastas 01–09 ou as planilhas de produção; não alterar colunas nem fórmulas.
- Não substituir o `componentes.md` da pasta "Template e-mail semanal" nem o e-mail "[NÃO APAGAR] Cabeçalho do e-mail semanal". O visual vigente é o dele (`email_semanal.fonte_visual`).
- Não copiar dados reais, CPF, e-mails pessoais ou dados de moradores para o repositório.

## Estados e prontidão da instância

1. `aplicacao.situacao` = `rascunho` (montando), `sombra` (roda em paralelo, sem efeito real) ou `producao`.
2. `python3 ferramentas/aplicar.py prontidao <id>` lista o que falta (valores em branco ou de exemplo, memória com lacuna, permissão frouxa, dados em pasta sincronizada). Vazio = pronta.
3. `condoos promover <id>` avança um estado e só funciona com a prontidão ok. Nada com efeito real (e-mail, mensagem, escrita no Drive) roda fora de `producao`.
4. Antes de colocar dados reais: `condoos corrigir-permissoes <id>` e, se a pasta do repositório estiver em iCloud/OneDrive/Dropbox/Drive, `export CONDOOS_DATA=~/condoos-data`.
5. Segredos (token do Gmail, bot do Telegram): `condoos cofre <id> <nome>` (Keychain) ou variável `CONDOOS_<ID>_<NOME>`. Nunca em arquivo do repositório.
6. Opcional: `pip install pre-commit && pre-commit install` roda a varredura e o gitleaks antes de cada commit.

## Notas por versão

### 0.10.0
- `aplicacao.versao_core` = `0.10.0`; blocos `rotinas:` e `vitrine:` na config; `drive.backups_regras_id` e `paineis.painel_url` no `privado.yaml`.
- Os módulos de `core/memoria/modulos/` e os prompts novos são **modelos**: num condomínio que já opera (como o primeiro), compare com os arquivos vivos antes de trocar qualquer coisa; nunca substitua um módulo em produção sem aprovação.
- Motor: `condoos vitrine <id>` e `condoos painel-semana <id>` só geram arquivos em `data/<id>/saida/`; nada é enviado.

### 0.9.0
- `aplicacao.versao_core` = `0.9.0`. Conciliação: `condoos conciliar <id> extrato.ofx razao.csv`. Portal da administradora é opcional (ver CHANGELOG); confira os seletores com uma execução em `sombra`.

### 0.8.0
- `condoos migrar <id>` (tabela `propostas`), `aplicacao.versao_core` = `0.8.0`. LLM opcional: bloco `llm:` na config (ver CHANGELOG); meça com `condoos avaliar-llm <id>` antes de ligar.

### 0.7.0
- `pip install -e '.[voz]'`, `condoos migrar <id>` (colunas novas em `relatos`), `aplicacao.versao_core` = `0.7.0`.
- Telegram é opcional: guarde `telegram_token` no cofre e liste `telegram.autorizados` no `privado.yaml`; teste com `condoos telegram <id> --uma-vez`.

### 0.6.0
- `condoos migrar <id>` (tabela `itens_limpeza`), `aplicacao.versao_core` = `0.6.0`.
- Preencha `calendario.feriados_locais` com os feriados estaduais e municipais (conferir na fonte oficial); o motor já calcula os nacionais.
- Pedido de limpeza: importe a lista e os fornecedores (`condoos importar`), ligue `modulos.limpeza` e confira com `condoos limpeza <id>`.

### 0.5.0
- `pip install -e .` e `condoos migrar <id>` (tabela nova de inadimplência). `aplicacao.versao_core` = `0.5.0`.
- Defina `aplicacao.situacao` (Green: `sombra`) e passe pelo "Estados e prontidão" acima. Em `sombra` o e-mail semanal vira arquivo em `data/<id>/saida/` e nada é enviado; a produção do Green continua nos prompts atuais.
- Gmail: crie o app OAuth do operador no Google Cloud (tipo "App para computador", publicado em "In production"; em "Testing" o token expira em 7 dias), rode `condoos gmail-operador` uma vez e, para cada condomínio, `condoos gmail-convite <id>` e `condoos gmail-concluir <id>`. Passo a passo e quem faz o quê: `docs/onboarding-cliente.md`. (`gmail-autorizar` continua existindo para quem autoriza no próprio computador.)
- Confirme `financeiro.dia_vencimento` (dia em que a taxa vence): ele define os dias de atraso da inadimplência.

### 0.4.0
- **Condomínio novo e existentes:** acrescentar na config as variáveis novas (lista no `CHANGELOG.md`); `validar` aponta o que falta.
- **Green Village:** a memória de produção continua valendo. O gerado está fiel a ela (`scripts/check_fidelidade.py`) e a troca segue "Trocar uma memória em produção". Os prompts das tarefas não mudam nesta versão; vale conferir antes da troca que eles também não citam arquivo do repositório (hoje `core/prompts/email-semanal.md` cita `core/regras/*.md`).

### 0.3.0
- **Condomínio novo:** primeira aplicação completa (seção acima).
- **Green Village:** aplicar = preencher o `privado.yaml` local, `renderizar green-village` e comparar `saida/green-village/prompts/email-semanal.md` e `compra-recorrente.md` com os prompts em produção. Diferenças intencionais do núcleo em relação à produção, que só entram com aprovação da síndica:
  1. busca da memória com `trashed = false` e "dois ativos = parar e avisar" (a produção pega o mais recente);
  2. a seção DESIGN do prompt antigo sai: o visual fica no `componentes.md` do Drive, como a memória já determina;
  3. a convenção é lida da pasta 06, não da subpasta Documentos;
  4. valores, nomes e contatos que estavam escritos no prompt passam a vir da memória e das planilhas;
  5. gestão documental como tarefa recorrente (`gestao-documental.md`): hoje rodou uma vez só; criar é decisão da síndica;
  6. skill de assembleia: proposta e nunca salva na conta; o texto está em `saida/green-village/skills/assembleia/`;
  7. os botões dizem "Cobrar a administradora" e "Pedir à administradora" em vez de citar o nome do contato (o destinatário continua sendo o contato único do `privado.yaml`).
  Pendências do levantamento de 11/12/2026 que continuam valendo: arquivos na "nova pasta" e duplicados que o conector não consegue mover (a síndica move à mão).
- **Quem usava a 0.2.0** (`tenants/<id>/`): migrar para `condominios/<id>/` conforme a tabela da entrada 0.3.0 do `CHANGELOG.md`.
