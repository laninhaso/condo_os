# Memória operacional: onde mora cada informação

## Arquitetura
- **Planilha = dados** (datas, valores, contatos, prazos, periodicidades, listas, status, links). **Drive = documentos** originais. **Memória e módulos de regras = regras** (como consultar, interpretar e atualizar). Se um dado existe na planilha e numa regra, a planilha vale.
- Nunca criar lista paralela de prazos, contatos ou valores em regra, prompt ou mensagem fixa. Dados fixos de identificação (endereço, unidades, mandato, órgãos, administradora, advogado, canais, links de painéis, decisões duradouras) ficam na aba **Cadastro do condomínio** da planilha de Pendências (`core/planilhas/cadastro-condominio.md`). Equipamentos ficam na aba **Equipamentos** da Manutenção.
- A memória (`{{memoria.arquivo}}`) é curta: contexto, prioridades, regras gerais, fontes (ids), estrutura do Drive e uma tabela "quando ler cada módulo". Assuntos longos vão para módulos `regras-*.md` na mesma pasta, lidos só quando a tarefa exige (`core/memoria/modulos/`). Tarefa agendada: memória + só o módulo da sua responsabilidade.
- O **mapa de correspondência** (`mapa-correspondencia.md`) diz onde cada informação nova é gravada e quem lê cada faixa de cada planilha. Mudou uma fonte (aba, coluna, faixa lida pelo painel): atualizar o mapa no mesmo dia.

## Informação nova (relato, e-mail, documento, conversa)
1. Separar cada informação (um relato pode ter cadastro + manutenção + pagamento).
2. Dizer se é nova, correção ou complemento.
3. Consultar o mapa: planilha, aba, colunas, e quem lê aquela faixa.
4. Procurar o registro existente; nunca duplicar.
5. Gravar na fonte oficial e no histórico ligado (correção = anotação datada com valor antigo e origem).
6. Conferir se o painel já mostra a mudança.
7. Responder: o que foi registrado, onde, e o que ficou pendente.
- Sem campo próprio: não enfiar em coluna sem relação; propor o campo (nome, aba, quem lê, impacto). Aba nova não quebra leitores; inserir, mover ou renomear coluna ou aba lida pelo painel ou por rotina exige aprovação de quem mantém o sistema.

## Versão dos arquivos de regras e concorrência
O conector do Drive não edita conteúdo. Toda mudança em memória ou módulo:
1. baixar a versão mais recente e anotar modifiedTime/etag;
2. alterar só em cima dela;
3. criar o arquivo novo na pasta de regras, em texto puro (`text/markdown`, sem conversão);
4. renomear o antigo para `<nome> (backup AAAA-MM-DD hhmm).md` passando o etag (recusou = outra sessão mudou: baixar de novo e refazer) e movê-lo para a subpasta "Backups de regras";
5. confirmar que só existe UM arquivo com o nome oficial na pasta. **Nunca lixeira**: lixeira só por decisão {{gestao.do_cargo}}.
- Ao mover os arquivos de regras de pasta, deixar na pasta antiga **apontadores** (arquivos curtos com o mesmo nome que mandam ler a nova pasta) até todas as rotinas serem atualizadas. Apontador não é regra e não conta na conferência de "um só arquivo".
- O conector só move ou apaga o que ele mesmo criou. Se não conseguir, registrar pendência; nunca contornar.
