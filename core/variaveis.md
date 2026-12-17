# Catálogo de variáveis do núcleo

Toda variável usada em `core/` precisa estar aqui e ser definida por cada condomínio. `python3 ferramentas/aplicar.py validar` confere as duas coisas. Valores de exemplo entre aspas são ilustrativos.

**Onde mora cada valor:** `config.yaml` (versionado) para parâmetros não sensíveis; `privado.yaml` (fora do Git) para nomes de pessoas, e-mails, ids e endereços de painéis. CPF, senha e token não moram em lugar nenhum: o login do site da administradora fica só no `.env` do computador do gestor, e a config guarda apenas o nome da variável.

## aplicacao
| Variável | Significado |
|---|---|
| `aplicacao.versao_core` | versão do núcleo aplicada neste condomínio (igual a `VERSION` quando atualizado) |

`aplicacao.situacao` é o estado da instância: `rascunho` (montando), `sombra` (roda em paralelo, sem efeito real) ou `producao`. Só o motor usa; muda com `condoos promover`.

## condominio
| Variável | Significado | Exemplo |
|---|---|---|
| `condominio.id` | id da pasta em `condominios/` (não muda nunca) | "_exemplo" |
| `condominio.nome` | nome completo, como aparece nas mensagens | "Residencial das Flores" |
| `condominio.nome_curto` | nome curto (assunto do e-mail, títulos) | "Flores" |
| `condominio.cidade`, `condominio.uf` | cidade e UF | "Cidade Exemplo", "SP" |
| `condominio.tipo` | residencial, comercial ou misto | "residencial" |
| `condominio.blocos`, `condominio.unidades` | números | 2, 40 |
| `condominio.complexo` | complexo do qual faz parte (pode ficar vazio) | "" |
| `caracteristicas` | lista do que o prédio tem (elevadores, piscina…) | |

## gestao (concordância de gênero fica aqui)
| Variável | Significado | Exemplo |
|---|---|---|
| `gestao.cargo` | cargo de quem gere | "síndico" |
| `gestao.cargo_com_artigo` | com artigo, para frases | "o síndico" |
| `gestao.do_cargo`, `gestao.ao_cargo`, `gestao.pelo_cargo` | contrações (de/a/por + artigo) | "do síndico", "ao síndico", "pelo síndico" |
| `gestao.sozinha` | "sozinha"/"sozinho" (concordância em "decide sozinha") | "sozinho" |
| `gestao.ela`, `gestao.dela` | pronomes de quem gere ("ela"/"ele", "dela"/"dele") | "ele", "dele" |
| `gestao.assinatura_cargo` | linha de assinatura | "O Síndico" |
| `gestao.agradecimento` | fecho das mensagens | "Obrigado!" |
| `gestao.mandato_ate` | fim do mandato | "março de 2028" |
| `gestao.orgaos` | lista de órgãos (subsíndico, conselhos) | |

## calendario, whatsapp
| Variável | Significado |
|---|---|
| `calendario.feriados` | quais feriados contam para dia útil (texto) |
| `whatsapp.ddd_padrao` | DDD usado quando o telefone não tem |

Informativo: `calendario.fuso`.

## memoria
| Variável | Significado |
|---|---|
| `memoria.pasta_nome` | nome da pasta raiz do condomínio no Drive |
| `memoria.arquivo` | nome do arquivo de memória ("CLAUDE.md") |
| `memoria.arquivo_historico` | arquivo de histórico (só consulta) |
| `memoria.marcador_fim` | última linha obrigatória da memória |

## modulos (true/false)
`modulos.manutencao`, `modulos.contratos`, `modulos.cotacoes`, `modulos.limpeza`, `modulos.financeiro`, `modulos.melhorias`, `modulos.extraordinario`, `modulos.paineis`. Desligar um módulo tira as seções e regras dele dos textos renderizados. Informativos: `modulos.documentos`, `modulos.assembleias`.

## administradora, advogado, terceirizadas
| Variável | Significado |
|---|---|
| `administradora.nome` | nome da administradora |
| `administradora.site` | endereço público do site |
| `administradora.busca_gmail` | filtro do Gmail para os e-mails dela |
| `administradora.caminho_busca` | caminho no site até balancetes e prestações (plano B) |
| `administradora.login_env` | NOME da variável do `.env` com o identificador de acesso (nunca o valor) |
| `administradora.dia_cobranca` | dia do mês a partir do qual o financeiro que não chegou vira alerta |
| `advogado.canal` | como acionar o advogado |
| `terceirizadas` | lista de `{empresa, servico, quadro, regra}` |

Informativos: `administradora.existe`, `administradora.contatos_validos`.

## decisoes_encerradas, prioridades, preferencias
| Variável | Significado |
|---|---|
| `decisoes_encerradas` | lista de decisões que não se reabrem (com data) |
| `prioridades` | lista ordenada do gestor |
| `preferencias.tom_melhorias` | tom das análises de melhorias |
| `preferencias.nao_revelar` | o que nunca dizer em cotações |

## manutencao, cotacoes, compras
| Variável | Significado |
|---|---|
| `manutencao.contratos_valor_fixo` | serviços com contrato de valor fixo (mensagem pede só data) |
| `manutencao.sem_contrato` | serviços sem contrato (mensagem confirma valor) |
| `manutencao.nao_entra` | o que fica fora da seção de manutenção |
| `cotacoes.minimo_orcamentos` | quantos orçamentos pedir |
| `cotacoes.max_novos_por_semana` | limite de pedidos novos |
| `cotacoes.followup_dias` | dias até o follow-up |
| `cotacoes.prazo_resposta_dias` | prazo pedido ao fornecedor |
| `cotacoes.envio_autorizado_em` | data em que o gestor autorizou o envio direto de cotações |
| `cotacoes.rodizio_pesquisa` | contratos no rodízio de pesquisa de preço |
| `compras.limpeza.dia_inicio`, `compras.limpeza.dia_fim` | janela do pedido mensal |
| `compras.limpeza.hora`, `compras.limpeza.cron` | horário e cron da tarefa |
| `compras.limpeza.distribuidores` | quantas distribuidoras recebem |
| `compras.limpeza.pagamento_preferido` | forma de pagamento preferida |
| `compras.limpeza.observacao_fornecedores` | nota sobre fornecedores (pode ser vazia) |

## email_semanal, paineis
| Variável | Significado |
|---|---|
| `email_semanal.cron`, `email_semanal.dia_hora` | agenda da tarefa |
| `email_semanal.dia` | dia da semana do envio, em uma palavra ("segunda") |
| `email_semanal.fonte_visual` | onde está o template visual vigente |
| `email_semanal.cabecalho_email_salvo` | assunto do e-mail que guarda o cabeçalho |
| `email_semanal.paleta.primaria`, `email_semanal.paleta.fundo`, `email_semanal.paleta.destaque` | cores |
| `email_semanal.paleta.primaria_nome`, `email_semanal.paleta.fundo_nome`, `email_semanal.paleta.destaque_nome` | nome de cada cor, para o texto ("verde", "off-white", "dourados") |
| `paineis.atualizacao` | quando os painéis são atualizados |

## rotinas (0.10.0)
| Variável | Significado |
|---|---|
| `rotinas.emails` | horário da rotina que lê os e-mails e atualiza o painel ("dias úteis, 8h e 18h") |
| `rotinas.alertas` | horário da rotina de alertas e perguntas da semana (dispara nos dias úteis, age só no último) |
| `rotinas.conferencia_drive` | horário da conferência do Drive ("dias 1 e 15, 9h") |
| `rotinas.prefixo_alertas` | início fixo do assunto do e-mail de alertas; a rotina de e-mails reconhece as respostas por ele |
| `rotinas.prefixo_retorno` | início fixo do assunto do botão "Registrar retorno" |
| `vitrine.excluir_grupos_manutencao` | grupos fora do quadro "Manutenção no ano" (padrão: Seguro); lido pelo motor |
| `vitrine.nota_manutencao` | nota curta sob o quadro (ex.: onde está o seguro) |

## financeiro
| Variável | Significado |
|---|---|
| `financeiro.referencia`, `financeiro.comparar_com` | base do mês e da comparação |
| `financeiro.inadimplencia_dias` | só dívida com mais de N dias entra no e-mail (45) |
| `financeiro.balancete_colunas` | colunas do balancete da administradora |
| `financeiro.plano_contas.fundo_reserva`, `financeiro.plano_contas.rateio_deficit`, `financeiro.plano_contas.excluir_despesa` | contas especiais |
| `financeiro.plano_contas.pessoal`, `financeiro.plano_contas.consumos`, `financeiro.plano_contas.manutencoes`, `financeiro.plano_contas.administrativas` | prefixos dos grupos |
| `financeiro.ignorar_maiores` | o que não entra nas maiores despesas |
| `financeiro.rubricas_especiais` | rubricas próprias do condomínio |
| `financeiro.automacao_futura` | o que ainda não entra no e-mail |

## normas
| Variável | Significado |
|---|---|
| `normas.documentos` | onde estão convenção e regimento |
| `normas.capitulo`, `normas.ago`, `normas.convocacao` | capítulo aplicável, mês da AGO, forma e prazo de convocação |
| `normas.quoruns` | lista de `{tema, regra, artigo}` |

## seguranca
Não usada nos textos. `seguranca.termos_exclusivos`: termos do condomínio que a varredura proíbe no núcleo.

## privado (privado.yaml, fora do Git)
| Variável | Significado |
|---|---|
| `privado.gestor.nome`, `privado.gestor.nome_completo` | assinatura dos rascunhos e dos comunicados |
| `privado.conta.email_condominio` | Gmail do condomínio |
| `privado.administradora.contato_nome`, `privado.administradora.contato_email` | contato único da administradora |
| `privado.drive.pasta_raiz_id`, `privado.drive.financeiro_id`, `privado.drive.assembleias_id`, `privado.drive.contratos_id`, `privado.drive.propostas_id`, `privado.drive.operacional_id`, `privado.drive.planilhas_id`, `privado.drive.normativos_id`, `privado.drive.memoria_id`, `privado.drive.manutencao_id`, `privado.drive.comunicacao_id`, `privado.drive.template_email_id` | ids das pastas 01–09 e da pasta do template do e-mail |
| `privado.tarefas.email_semanal_id`, `privado.tarefas.compra_limpeza_id` | ids das tarefas agendadas (a memória os lista) |
| `privado.planilhas.pendencias_id`, `privado.planilhas.manutencao_id`, `privado.planilhas.contratos_id`, `privado.planilhas.limpeza_id`, `privado.planilhas.melhorias_id`, `privado.planilhas.historico_financeiro_id`, `privado.planilhas.registro_documentos_id` | ids das planilhas |
| `privado.documentos.mapa_documentos_id` | doc "Mapa documentos × controles" |
| `privado.paineis.mindmap_url`, `privado.paineis.kanban_url` | endereços dos painéis |
| `privado.paineis.painel_url` | endereço do painel ao vivo (0.10.0) |
| `privado.drive.backups_regras_id` | subpasta "Backups de regras" dentro da pasta de regras (0.10.0) |

## local (regras locais do condomínio)
`local.<chave>`: texto do bloco `<!-- local: <chave> -->` de `condominios/<id>/regras-locais.md`, já renderizado com as variáveis do próprio condomínio. É onde entram as regras que só existem naquele prédio (contexto, fontes, tarefas, contratos, decisões datadas). Bloco ausente ou vazio: o núcleo usa o texto genérico da seção. Chaves usadas hoje, todas em `core/memoria/CLAUDE.md.tpl`: `local.secao_1`, `local.secao_2`, `local.secao_3`, `local.secao_4`, `local.secao_6`, `local.secao_7`, `local.secao_8_financeiro`, `local.secao_8_pendencias`, `local.secao_8_visual`, `local.secao_9`, `local.secao_10`, `local.secao_11`, `local.secao_12`, `local.secao_13`, `local.secao_14_pastas`, `local.secao_14`. O `validar` falha se o `regras-locais.md` tiver bloco que o núcleo não usa ou variável que não exista.

Informativos: `privado.tarefas.*` (ids das tarefas agendadas, usados ao aplicar uma versão).
