---
name: promover-para-condominio-os
description: Leva para o núcleo do Condomínio OS as novidades criadas na operação real do {{condominio.nome}} desde a última promoção. Use quando pedirem "promova as novidades para o Condomínio OS". Classifica cada mudança (núcleo, parâmetro, exclusiva do condomínio, não generalizar), generaliza, valida e registra no CHANGELOG.
---

# Promover novidades do {{condominio.nome}} para o núcleo

Você não copia arquivos. Examina o que mudou na operação (memória `{{memoria.arquivo}}`, prompts das tarefas, skills da conta, cabeçalhos das planilhas, painéis), decide o que serve a outros condomínios, **generaliza** e incorpora ao núcleo.

## Limites
Pode: ler a origem (somente leitura), alterar `core/`, `condominios/{{condominio.id}}/config.yaml`, docs e testes, rodar a validação. Não pode: alterar a produção do condomínio (Drive, planilhas, tarefas, memória); ler linhas de planilhas, e-mails, contratos ou balancetes (só estrutura e cabeçalhos); fazer push sem autorização. Na dúvida entre genérico e particular: não exportar e registrar como pendência.

## Classificação (obrigatória, com justificativa)
- **A — núcleo:** regra, prompt, modelo de planilha ou componente reutilizável → `core/`, com variáveis (chaves duplas) no lugar do que é do condomínio.
- **B — parâmetro:** útil, mas hoje fixo → nova variável em `core/variaveis.md`, valor em `condominios/<id>/config.yaml` (ou `privado.yaml`, se for nome, e-mail ou id), e valor sintético em `condominios/_exemplo/`.
- **C — exclusiva do condomínio:** contratos, finanças, contatos, documentos, convenção, dados pessoais. Nunca vai ao núcleo.
- **D — não generalizar:** exceção que não deve virar regra. Registrar o porquê.

## Procedimento
1. Listar o que mudou desde a última entrada de promoção no `CHANGELOG.md`.
2. Classificar cada item (A/B/C/D) por escrito.
3. Generalizar A e B. Exemplos sempre sintéticos.
4. `python3 ferramentas/aplicar.py validar` (variáveis definidas e documentadas, varredura sem dados pessoais nem termos exclusivos no núcleo) e `python3 -m unittest discover -s tests`.
5. Subir a versão em `VERSION` (SemVer), registrar no `CHANGELOG.md` (com a seção "Como aplicar") e atualizar `apply.md` se o procedimento mudar.
6. Commit local. Relatório: o que virou núcleo, parâmetro, ficou no condomínio ou não foi generalizado, e o que precisa de decisão.

## Armadilhas
- Memória sempre com `trashed = false`; dois ativos = parar e pedir reconciliação.
- Handoff anexado: extrair a lógica, descartar valores, ids, nomes e contatos; ele não é copiado para o repositório.
- Emojis podem chegar corrompidos na leitura; não gravar texto corrompido.
