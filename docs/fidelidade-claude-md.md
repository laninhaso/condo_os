# Memória gerada × memória de produção (Green Village)

Problema: o `CLAUDE.md` gerado tinha ~3,5 KB e o de produção ~31 KB. Substituir um pelo outro perderia regras.
Resultado na 0.4.0: o gerado tem ~31 KB e `scripts/check_fidelidade.py` confere cada uma das 99 regras (linhas) do atual.

Destinos: **N** núcleo (`core/memoria/CLAUDE.md.tpl`, genérico, com `{{...}}`) · **L** local (`condominios/green-village/regras-locais.md`; nome, e-mail, telefone e id vêm de `{{privado.*}}`, no `privado.yaml` fora do Git) · **O** obsoleta/histórica (não entra; está em `fidelidade-excecoes.yaml` com motivo).

| Seção do atual | Regra | Destino |
|---|---|---|
| Cabeçalho | título, "única memória", pasta/conta/id, procedimento de leitura, atualização pela nuvem | N |
| Cabeçalho | registro de edições ("Enxugado em…, última regra…, fundido em…") | **O** (vira a versão do Condomínio OS) |
| 1 Contexto | síndica, endereço, unidades, complexo, mandato; administradora e contato único; advogado e regra "nunca contatar direto"; portaria/limpeza e decisão de manter; canais dos moradores | L (o núcleo tem texto genérico alternativo vindo da config) |
| 2 Prioridades | quatro prioridades com os números do fundo de reserva | L |
| 3 Regras de trabalho | procurar antes de perguntar; atualizar planilhas e painéis em lote; conferir convenção e citar artigo; o que decide sozinho × assembleia; ART/RRT, 3 orçamentos; não inventar; economia de tokens | N (autoria e data da economia de tokens: L) |
| 4 Comunicados | tom para moradores e assinatura; atas e editais; rascunhos à administradora | N (data da assinatura: L) |
| 5 Mensagens a terceiros | cotação autorizada; prestadores atuais só com aprovação; WhatsApp `wa.me` | N |
| 6 Fontes | tabela de ids (planilhas, pastas, balancete, prestação, subpasta); "NÃO usar"; links dos painéis e cópias locais; fundamentação do seguro | L (o núcleo tem a tabela genérica alternativa) |
| 7 Tarefas agendadas | e-mail semanal (id, horário, conversa dona, aprovação); limpeza (id, janela 20–24, tarefa antiga desligada) | L (idem) |
| 8 Estrutura | assunto, ordem das seções, ações da semana, "Abrir planilha", serviço com valor em contrato, sem avisos técnicos, princípio das lacunas | N |
| 8 Orçamentos | linha por empresa, recomendação, follow-up | N |
| 8 Financeiro | base e referência; comparação; cinco cartões; arquivamento semanal; fallback do mês que não chegou; busca no site só pelo projeto; só criar arquivo na pasta Financeiro | N |
| 8 Financeiro | inadimplência: só dívida antiga, por unidade, sem nome | N (limite de 45 dias vira `financeiro.inadimplencia_dias`) |
| 8 Financeiro | inadimplência: fonte (PDF do dia 10), Apto 1101, Vaga 111; endereço do site que substitui o do prompt | L |
| 8 Extraordinário | varrer a caixa de entrada e criar E# | N |
| 8 Pendências | concluídas pela página Próximos passos; conferir o que já foi feito; códigos e status; relato vira planilha | N |
| 8 Pendências | O15 e O16 (links e botões); fonte da inadimplência, O5, O7 | L |
| 8 Pendências | justificativa "erro do teste: O10 e O12…"; "O10 e O12 RESOLVIDOS" | **O** (trechos) |
| 8 Visual | template permanente, estilo e paleta, emojis dos títulos, selos, cabeçalho modelo B, links diretos, fontes ≥ 13px | N (cores e nomes das cores: config) |
| 8 Visual | "substitui as regras visuais anteriores, inclusive…", marca "NOVO" | **O** (trechos) |
| 9 Manutenção | colunas do Controle e do Histórico, regras de linha nova, áudio vira linha | N |
| 9 Manutenção | jardinagem, SPDA, caixa d'água, sob demanda, piscina, elevadores, dedetização | L |
| 10 Contratos | Saniservis, GV Energia, administradora, bombas, seguro | L |
| 11 Material de limpeza | fornecedores, telefones, pagamento | L |
| 12 Melhorias | definição de B#; seção semanal no e-mail; estilo; status; fato × estimativa | N |
| 12 Melhorias | itens B1–B7, Pauta da assembleia, pontos de atenção, B2 gás, quóruns da convenção | L |
| 12 Melhorias | "Conteúdo de referência: e-mail de teste…", "O antigo O3 foi movido para B1" | **O** (trechos) |
| 13 Documentos | lista de documentos; minuta de modernização da convenção | L |
| 14 Drive | tarefa de gestão documental; CLAUDE.md fica na pasta raiz; limite do conector | N |
| 14 Drive | pastas 01–09 com ids e conteúdo; arquivos que o Claude não move; duplicados; DBE; proposta não solicitada | L (o núcleo tem a lista 01–09 genérica alternativa) |

Anotações de título descartadas (não são regras): "(criada em 10/12/2026)", "(reorganizados em 10/12/2026…)". As datas e autorias de decisões saíram do meio das regras genéricas e estão em linhas "Datas e autoria…" de cada seção.

## Pontos para decidir
1. **Busca da memória:** a produção diz "se vier mais de um, o mais recente"; `core/regras/memoria.md` e a nota 1 do `apply.md` (0.3.0) propõem "parar e avisar". O gerado segue a produção.
2. **Prompts não são autossuficientes:** `core/prompts/email-semanal.md` manda ler `core/regras/*.md` (repositório). A memória está limpa; os prompts, não.
3. **Dados datados na memória** (ex.: saldo do fundo de reserva de out/2026) deveriam viver na planilha de histórico financeiro. Mantive porque são regra ativa hoje.
4. **Endereço do site da administradora:** a memória "substitui" o do prompt de produção; sai quando o prompt for trocado.
5. **Config do Green corrigida:** limpeza 20–27 → 20–24 (produção).
