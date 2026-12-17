# Rotina: painéis (mind map e Kanban "Próximos passos") — {{condominio.nome}}

> Atualização: {{paineis.atualizacao}}, depois do e-mail semanal; nunca a cada mudança. Na origem, quem atualiza é uma conversa dedicada, não uma tarefa agendada.

1. Ler Pendências, Melhorias, Manutenção e Contratos (só o necessário: código, título, status, prazo, quem decide).
2. Montar o JSON de dados:
   - **Mind map:** árvore `{t, d, k, ch, dep}` (k: `a` ativo, `p` potencial, `o` pendência, `w` espera, `z` encerrado), uma categoria por módulo ativo.
   - **Kanban:** `colunas` por prioridade (3) e `tarefas {p, c, t, w, who, d, v, q, dep}` (q: `s` {{gestao.cargo}}, `c` conselho, `a` assembleia). Cartões resolvidos saem.
   - Regras de sincronização do Kanban: Pendências (aba "Pendências", código A, status G, aberto em H, atualização I, histórico J; concluído = "Resolvido") e Melhorias (código `^B\d+$`, aba "Melhorias", código A, status N, aberto em O, atualização P, histórico Q; concluído = "Concluído"); desmarcar volta para "Aberto". Ids: `{{privado.planilhas.pendencias_id}}` e `{{privado.planilhas.melhorias_id}}`. Endereço do fallback: {{privado.conta.email_condominio}}.
3. Gerar o HTML a partir de `core/interfaces/mindmap.html` e `core/interfaces/kanban.html`, trocando `__TITLE__` pelo título e `__CONDOOS_PAYLOAD__` pelo JSON.
4. Publicar como artefato **privado ou restrito** (os painéis têm telefones, valores e inadimplência). Se o endereço mudar, registrar na memória. Endereços atuais: {{privado.paineis.mindmap_url}} · {{privado.paineis.kanban_url}}.
5. **Fechar pendência pelo Kanban:** com login no Claude, a página grava direto na planilha (concluído, nota datada no histórico; desmarcar volta para "Aberto"). Sem login (o caso normal, abrindo pelo Gmail), o botão "Enviar por e-mail" manda ao próprio condomínio o assunto `[Próximos passos] Concluídas: CÓDIGOS | Reabertas: CÓDIGOS`, aplicado pela tarefa semanal antes de montar o e-mail.
