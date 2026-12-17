# Procedimento manual: buscar o financeiro no site da administradora (plano B) — {{condominio.nome}}

> **Não é tarefa agendada.** Feito pelo projeto, numa conversa com acesso ao navegador do computador {{gestao.do_cargo}}, quando existe pendência aberta "Buscar … no site da administradora".

Pré-condições: a tarefa semanal criou a pendência O# (a partir do dia {{administradora.dia_cobranca}}); o computador {{gestao.do_cargo}} está alcançável.

1. **Coordenador:** a cada mensagem {{gestao.do_cargo}}, conferir se há pendência "Buscar … no site da administradora" aberta. Se houver e o computador estiver alcançável, abrir uma conversa que faz os passos abaixo e só avisa no fim.
2. Navegador do app: {{administradora.site}} → {{administradora.caminho_busca}}.
3. **Login:** ninguém digita senha. O identificador de acesso é lido do `.env` local (variável `{{administradora.login_env}}`) só na hora, e nunca é gravado em arquivo versionado, planilha, memória ou conversa.
4. Salvar o arquivo na pasta 01 — Financeiro (`{{privado.drive.financeiro_id}}`) com o nome padrão (`AAAA-MM Balancete.<ext>` ou `AAAA-MM Prestacao de contas.pdf`).
5. Avisar {{gestao.cargo_com_artigo}}. A tarefa semanal processa o arquivo e fecha a pendência.

A tarefa agendada nunca acessa o site.
