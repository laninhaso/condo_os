---
name: onboarding-novo-condominio
description: Conduz a implantação de um novo condomínio no Condomínio OS — cria condominios/<id>/config.yaml e privado.yaml, estrutura do Drive, planilhas, memória e tarefas — com checklist e validação. Use quando o usuário disser que vai implantar um novo condomínio.
---

# Onboarding de novo condomínio

Siga `apply.md` ("Primeira aplicação num condomínio novo"). Uma etapa por vez, perguntas curtas.

1. Copie `condominios/_exemplo/` para `condominios/<id>/` (id em minúsculas com hífens; não muda nunca). Pergunte e preencha `config.yaml`: identificação, gestão (cargo, artigo, assinatura, agradecimento), calendário e feriados, DDD, administradora (sem login nem senha; só o nome da variável do `.env`), módulos, características, regras de cotação, agenda das tarefas, paleta, plano de contas, normas da convenção (com artigos), prioridades, decisões encerradas, `seguranca.termos_exclusivos`.
2. Conta Google própria do condomínio, com verificação em duas etapas; conectores Drive, Sheets e Gmail só nela. Nunca peça, grave ou repita senha, token ou CPF.
3. Crie as pastas 01–09 (`core/regras/documentos.md`) e as planilhas a partir de `core/planilhas/*.csv`, **pelo conector**. Registre ids, e-mails e nomes em `privado.yaml` (fora do Git).
4. Convenção e regimento em Markdown na pasta 06; extraia quóruns, convocação e prazos para `normas` da config, citando artigos.
5. Rode `python3 ferramentas/aplicar.py validar <id>` e `renderizar <id>`. Crie a memória a partir de `saida/<id>/memoria/CLAUDE.md` e grave-a no Drive.
6. Crie as tarefas agendadas com os textos de `saida/<id>/prompts/` (e-mail semanal com envio só para o próprio condomínio; compra recorrente se o módulo de limpeza estiver ativo). Instale as skills de `saida/<id>/skills/`.
7. Primeiro e-mail como teste (prefixo "[TESTE]"). Registre em `aplicacao.versao_core` a versão aplicada.

Nunca copie dados de outro condomínio. Nunca reutilize conta, pasta ou planilha de outro condomínio.
