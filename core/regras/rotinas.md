# Rotinas agendadas: padrão comum

Vale para toda tarefa agendada do {{condominio.nome}}. Aprendido na operação real entre 11 e 15/12/2026.

## Desenho
- **Uma responsabilidade por rotina.** Hoje são cinco: e-mails que atualizam o painel ({{rotinas.emails}}), alertas e perguntas da semana ({{rotinas.alertas}}), vitrine da gestão ({{email_semanal.dia_hora}}){{#se modulos.limpeza}}, pedido mensal de material de limpeza{{/se}} e conferência do Drive ({{rotinas.conferencia_drive}}).
- **Sessão nova a cada disparo.** A rotina não depende de conversa anterior: tudo que ela precisa está nas planilhas e nos arquivos de regras do Drive. Sessão persistente acumula contexto e custo.
- **Prompt curto e fixo.** O prompt só diz o passo 0 (verificação barata) e qual arquivo de regras ler. Não repete ids de planilha, pasta ou arquivo de regras: os ids de planilhas ficam na memória (`{{memoria.arquivo}}`), os de pastas no módulo de processamento de e-mails. Rotina criada pela API não tem o prompt editável pelas ferramentas: muda-se o comportamento editando o módulo de regras.
- **Arquivos de regras achados por título e pasta, nunca por id.** Cada edição cria um arquivo com id novo. Busca: `title = '<nome>' and parentId = '<pasta de regras>' and trashed = false`; se vier mais de um, o de modifiedTime mais recente; conferir a última linha "FIM ...".

## Verificação barata (passo 0, antes de ler qualquer regra)
1. A data: rotina que só age em certos dias (último dia útil da semana, dia do pedido mensal) confere o calendário primeiro e, se não for o dia, encerra.
2. Mudança: a rotina de e-mails busca conversas novas desde o **corte** da última execução OK, descarta pelo assunto e remetente sem abrir (o que a própria caixa envia a si mesma, propaganda) e faz o dedupe pelos ids já registrados.
3. Nada a fazer: grava UMA linha na aba Execuções e encerra, sem ler a memória nem os módulos. Só com trabalho real a rotina carrega a memória e o módulo necessário.

## Execuções (aba do Registro de documentos processados)
- Toda execução grava uma linha: Rotina | Início | Fim | Resultado (OK / Parcial / Falha) | Corte | Resumo. Inclusive as que encerram cedo: dia útil sem linha = falha de agendamento (a conferência do Drive e a vitrine avisam).
- Antes de gravar, ler as últimas linhas: rotina "Em andamento" há menos de 60 minutos = encerrar e tentar na próxima (duas rotinas nunca mexem na mesma planilha ao mesmo tempo).
- O corte só avança se não houve Falha; com Falha ou Pendente, para antes da mensagem mais antiga não resolvida. Reprocessar nunca duplica.

## Teste
- Disparo único com "TESTE" no início: assunto com "[TESTE] ", nada é gravado, o resumo diz o que teria gravado.

## Quando migrar para o motor Python
Cada rotina tem equivalente determinístico em `src/condoos` (jobs com `job_runs`, idempotentes, com recuperação de execução perdida). A rotina do Claude vira plano B quando o job equivalente passar no modo sombra.
