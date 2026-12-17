# Memória do condomínio

> Desde a 0.10.0 a memória é curta e os assuntos longos ficam em módulos `regras-*.md` na mesma pasta de regras (modelos em `core/memoria/modulos/`). Arquitetura, informação nova e versão dos arquivos: `memoria-operacional.md`. Rotinas: `rotinas.md`.

- A memória oficial e ÚNICA é o arquivo `{{memoria.arquivo}}` na raiz da pasta "{{memoria.pasta_nome}}" do Drive do condomínio. Ao lado fica `{{memoria.arquivo_historico}}`, só para consulta: guarda histórico e decisões superadas e nunca vale como regra. As tarefas não o leem.
- Outras cópias (arquivos de projeto, memória do Claude Code local) não valem.
- Modelo: `core/memoria/CLAUDE.md.tpl` (14 seções fixas; o que só vale para um prédio vem de `condominios/<id>/regras-locais.md`). A memória gerada é autossuficiente: não cita arquivo do repositório, porque a tarefa na nuvem não o lê. `scripts/check_fidelidade.py` confere que ela não perde regra da memória em produção. Regra nova entra **datada** (dd/mm/aaaa). A última linha é `{{memoria.marcador_fim}}`.

## Ler

1. Buscar sempre por título, nunca por id (o id muda a cada atualização): `title = '{{memoria.arquivo}}' and parentId = '{{privado.drive.pasta_raiz_id}}' and trashed = false`. Sem `trashed = false` o Drive devolve também os arquivos da lixeira.
2. Se vierem dois ou mais ativos: **parar e avisar** (pendência de reconciliação). Não escolher "o mais recente" sem comparar.
3. Ler com `download_file_content`. O `read_file_content` volta vazio por alguns minutos depois de cada troca e pode cortar arquivos grandes.
4. Conferir que a última linha é `{{memoria.marcador_fim}}`. Se faltar, esperar e repetir a busca uma vez. Se ainda falhar, seguir o prompt da tarefa e avisar em Pontos de atenção.

## Gravar

- O conector do Drive não edita conteúdo: atualizar = criar um arquivo novo e mover o antigo, renomeado como backup, para a subpasta "Backups de regras". **Nunca lixeira** (desde 0.10.0; protocolo completo em `memoria-operacional.md`).
- **Um escritor por vez.** Duas sessões gravando em paralelo já geraram duas versões divergentes que precisaram ser fundidas. Só a conversa dona da memória grava; tarefas agendadas só leem.
- Depois de gravar, conferir que existe um único ativo e que a última linha é o marcador.
