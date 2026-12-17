# Núcleo do Condomínio OS

Tudo que vale para qualquer condomínio: regras, prompts das tarefas agendadas, modelos de planilha, skills, a memória-modelo, as regras do e-mail semanal e os painéis. Nada aqui cita um condomínio real. O que muda de um prédio para outro entra como variável `{{...}}`, preenchida por `condominios/<id>/config.yaml` (e `privado.yaml`, fora do Git).

| Pasta | Conteúdo |
|---|---|
| `regras/` | regras transversais, aprovação e envio, planilhas, memória, conectores, comunicação, financeiro, cotações, manutenção, melhorias, documentos, segurança |
| `prompts/` | texto das tarefas agendadas (e-mail semanal, compra recorrente, gestão documental, painéis, conferência) e do procedimento manual do plano B |
| `planilhas/` | um modelo por planilha: colunas, quem escreve em cada coluna, regras; `.csv` com o cabeçalho para importar |
| `skills/` | skills do Claude (cotação, assembleia, onboarding, promoção de novidades) |
| `memoria/` | modelo da memória única do condomínio (`CLAUDE.md.tpl`) |
| `email/` | componentes e regras de compatibilidade do e-mail semanal |
| `interfaces/` | mind map e Kanban "Próximos passos" (HTML orientado a dados) |

## Variáveis

- `{{caminho.da.variavel}}`: valor da config. Lista vira "a, b, c".
- `{{#se caminho}} … {{senao}} … {{/se}}`: trecho só para quem tem o módulo ou o dado.
- `{{#cada caminho}} … {{item.campo}} … {{/cada}}`: repete para cada item da lista.
- `privado.*`: vem de `condominios/<id>/privado.yaml`, que não é versionado.

O catálogo completo, com o que cada variável significa, está em `variaveis.md`. `python3 ferramentas/aplicar.py validar` falha se o núcleo usar uma variável que não está documentada ali ou que algum condomínio não define.

## O que não entra aqui

Dados de um condomínio (contratos, valores, telefones, fornecedores, pendências, artigos da convenção dele), nomes de pessoas, e-mails, ids de Drive, CPF, senhas. `python3 ferramentas/aplicar.py varrer` procura esses padrões e os termos listados em `seguranca.termos_exclusivos` de cada config.

Como levar uma versão do núcleo a um condomínio: `../apply.md`.
