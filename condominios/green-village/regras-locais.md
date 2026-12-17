<!--
Regras locais do Ed. Green Village: tudo que é só deste condomínio e entra na memória renderizada
(`memoria/CLAUDE.md`). O texto é versionado; dado sensível (nome de pessoa, e-mail, telefone, id do Google,
endereço de painel) vem de variáveis privado.*, que moram em privado.yaml (fora do Git).
Cada bloco local: chave preenche o espaço local.chave do núcleo (core/memoria/CLAUDE.md.tpl).
Bloco vazio ou ausente: o núcleo usa o texto genérico da seção.
-->

<!-- local: secao_1 -->
- Síndica {{privado.gestor.nome}}. Ed. Green Village, Rua Gentios, 40, BH/MG; 56 unidades residenciais (complexo Village Cidade Jardim, com o Village Mall). Mandato até out/2027. Subsíndico, conselho fiscal e consultivo.
- Administradora Prosind: {{privado.administradora.contato_nome}}, {{privado.administradora.contato_email}} (único e-mail válido da Prosind).
- Advogado do condomínio: {{privado.advogado.nome}} ({{privado.advogado.escritorio}}, credenciado da Prosind). REGRA ({{privado.gestor.nome}}, 10/12/2026): nunca contatar o advogado diretamente; o caminho padrão é pedir à {{privado.administradora.contato_nome}} que o acione. Rascunhos sobre cobrança judicial, execução ou usucapião vão para a {{privado.administradora.contato_nome}}.
- Portaria e limpeza: Saniservis (4 porteiros 12x36 + 2 faxineiras 5x2; funcionários dela, não próprios). Decisão: continuar com ela; não avaliar outras empresas.
- Moradores: grupo de WhatsApp e {{privado.conta.email_condominio}}. Projeto só do condomínio.

<!-- local: secao_2 -->
1. Manutenção, estoque e contratos. 2. Estruturas da garagem. 3. Fundo de reserva: existe no papel (R$ 106.590,94 em out/2026), mas está quase todo comprometido cobrindo a conta ordinária (−R$ 94.753,59); sobram ~R$ 11,8 mil livres. 4. Geração de caixa e redução de despesas.

<!-- local: secao_3 -->
- Datas e autoria das regras acima: economia de tokens ({{privado.gestor.nome}}, 11/12/2026).

<!-- local: secao_4 -->
- Datas e autoria das regras acima: assinatura dos comunicados ({{privado.gestor.nome}}, 11/12/2026).

<!-- local: secao_6 -->
| O quê | Id |
|---|---|
| Manutenção (abas Controle e Histórico) | {{privado.planilhas.manutencao_id}} |
| Contratos (aba Página1; A–I dela, J–P nossas) | {{privado.planilhas.contratos_id}} |
| Material de limpeza (abas Lista e Fornecedor) | {{privado.planilhas.limpeza_id}} |
| Pendências da semana (aba Pendências) | {{privado.planilhas.pendencias_id}} |
| Melhorias e eventos extraordinários (abas Melhorias, Fornecedores, Payback aquecimento, Payback fotovoltaica, Rateio) | {{privado.planilhas.melhorias_id}} |
| Pasta 01 — Financeiro (antiga "Financeiro"; mesmo id) | {{privado.drive.financeiro_id}} |
| Histórico financeiro (aba Histórico, A:Q; base do Financeiro) | {{privado.planilhas.historico_financeiro_id}} |
| Balancete nov/2026 | {{privado.arquivos.balancete_nov_2026_id}} |
| Prestação de contas out/2026 (na pasta 01; o duplicado 1B_y7... foi para a lixeira em 10/12/2026) | {{privado.arquivos.prestacao_out_2026_id}} |
| Subpasta Documentos (restou só DBE 15/12/2025, a classificar) | {{privado.drive.documentos_subpasta_id}} |
| Pasta Template e-mail semanal | {{privado.drive.template_email_id}} |
- NÃO usar: {{privado.arquivos.planilha_dez_parcial_id}} (dez/2026 parcial); artefato {{privado.arquivos.artefato_manutencao_antigo}} (manutenção antiga); aba "Financeiro" da planilha de Pendências.
- Mind map {{privado.paineis.mindmap_url}} e Próximos passos {{privado.paineis.kanban_url}}; cópias HTML locais em {{privado.paineis.copias_locais}} (atualizadas juntas, semanalmente). Se os links mudarem, registrar aqui.
- Fundamentação do seguro: {{privado.paineis.seguro_url}}

<!-- local: secao_7 -->
- E-mail semanal: {{privado.tarefas.email_semanal_id}}, segunda 7h43 (Brasília), Gmail do condomínio para ele mesmo. Dona: conversa "Remodelar e-mail semanal do condomínio". Lê este arquivo a cada execução. Mudar o prompt só com card de aprovação dela. Novo visual (seção 8 "Visual") aprovado por ela em 10/12/2026 e vale sobre qualquer instrução de visual do prompt da tarefa.
- Material de limpeza: {{privado.tarefas.compra_limpeza_id}} (desde 11/12/2026; sessão nova a cada disparo), 8h37 dos dias 20 a 24; confere a data antes de ler qualquer coisa e age só no dia 20 ou no próximo dia útil (feriados nacional, MG, BH). A antiga {{privado.tarefas.compra_limpeza_antiga_id}} está desligada. O prompt dessa tarefa não pode ser editado pelas ferramentas: para mudar, criar outra e desligar esta.

<!-- local: secao_8_financeiro -->
- Datas e autoria (financeiro): título só "Financeiro" no novo visual de 10/12/2026; inadimplência fora dos cartões ({{privado.gestor.nome}}, 11/12/2026); fallback do financeiro mensal aprovado pela {{privado.gestor.nome}} em 10/12/2026.
- Inadimplência, fonte e casos ({{privado.gestor.nome}}, 11/12/2026; substitui a regra anterior): o PDF "Unidades em débito" chega todo dia 10 de {{privado.administradora.remetente_relatorios}} (o mais recente). Débitos de muitos anos (ex.: Apto 1101, taxas de 2008/2009) levam a nota curta "verificar prescrição com a {{privado.administradora.contato_nome}}". Vaga 111: remeter a B7 (Melhorias).
- Site da Prosind (confirmado pela {{privado.gestor.nome}} em 10/12/2026): https://www.prosind.com.br/sitenovo/index.asp. Este endereço SUBSTITUI o https://www.prosind.com.br citado no prompt da tarefa, no link "Site da Prosind ↗" do alerta e no contato da pendência.

<!-- local: secao_8_pendencias -->
- Datas e autoria (pendências): página Próximos passos ({{privado.gestor.nome}}, 10/12/2026); conferir o que já foi feito ({{privado.gestor.nome}}, 11/12/2026).
- O15 e O16 ({{privado.gestor.nome}}, 11/12/2026): entram no e-mail semanal em 📌 Outros pontos enquanto abertos, uma linha cada com link direto do Google Docs. O15 "Perguntas à {{privado.administradora.contato_nome}} sobre a prestação de contas de set/2026": link "Abrir perguntas ↗" ({{privado.documentos.perguntas_prestacao_url}}) e botão "Pedir à {{privado.administradora.contato_nome}}" (mailto {{privado.administradora.contato_email}}, formato {{privado.administradora.contato_nome}}, pedindo resposta às perguntas do documento, com o link no corpo). O16 "Modernização da Convenção e do Regimento": link "Abrir minuta ↗" ({{privado.documentos.minuta_convencao_url}}) e o texto "Avaliar a minuta e, se concordar, convocar assembleia para a alteração (Convenção: 2/3 das frações, CC 1.351)". Sem botão no O16. Saem quando a síndica disser que fez (ou pela página Próximos passos).
- O relatório "Unidades em débito" chega todo dia 10, de {{privado.administradora.remetente_relatorios}} (PDF "Unidades Débito GREEN dd-mm-aaaa"; 1º em 10/12/2026). É a fonte da inadimplência do mês no Financeiro; se o PDF não abrir, lacuna e Pontos de atenção. Abertas relevantes: O5 (conferência balancete x contratos, próxima automação); O7 (extintores/AVCB, em espera até o projeto de incêndio).

<!-- local: secao_8_visual -->
- Datas e autoria (visual): novo visual aprovado pela {{privado.gestor.nome}} em 10/12/2026; cabeçalho modelo B aprovado pela {{privado.gestor.nome}} em 11/12/2026.

<!-- local: secao_9 -->
- Datas e autoria (manutenção): coluna J do Histórico criada em 10/12/2026 a pedido da {{privado.gestor.nome}}.
- Jardinagem trimestral (prestador: {{privado.fornecedores.jardinagem_contato}}, desde 12/2026). SPDA a cada 36 meses. Caixa d'água semestral (aviso 30 dias). Sob demanda, sem alerta: portão eletrônico, quadro de força ({{privado.fornecedores.quadro_forca}}), filtro e bomba da piscina. Piscina ({{privado.fornecedores.piscina_contato}}): R$ 385/mês.
- Elevadores Atlas: final 77 = 17010044877, final 78 = 17010077878 (confirmar). Dedetização: não revelar o valor anterior em cotações.

<!-- local: secao_10 -->
- Saniservis, contrato 224/99, 3º aditivo: rescisão sem ônus com 30 dias de aviso escrito, vedada nos 60 dias antes do dissídio de janeiro; não contratar os porteiros dela por 6 meses (multa = 1 rescisão por funcionário); guias de INSS com a NF. Valor da planilha = líquido; custo bruto na coluna N (recalcular com o balancete nov/2026).
- GV Energia termina em 02/03/2027; depois, Cemig.
- Prosind (contrato 20/06/2011, PDF na pasta "nova pasta" (id {{privado.drive.nova_pasta_id}}, raiz do Drive), id {{privado.arquivos.contrato_administradora_id}}): 30 dias de aviso, sem multa; reajuste pelo dissídio SESCON/MG em maio; vence dia 20; em DEZEMBRO cobra 13ª de 60% do honorário; assembleia/conselho com presença dela = 60% do SM por reunião. Ela deve controlar contratos, fiscalizar a Saniservis e entregar balancete na 2ª quinzena (cl. 1ª).
- Paraíso das Bombas (contrato 11/06/2026, PDF na pasta "nova pasta", id {{privado.arquivos.contrato_bombas_id}}): R$ 210/mês, sem peças, bombas de incêndio fora; IGP-M em junho; 30 dias de aviso. Pendente (10/12/2026): mensalidade não aparece no balancete nov/2026 e a razão social do balancete difere da do contrato; confirmar com a {{privado.administradora.contato_nome}}.
- Seguro Allianz (Multiseg, {{privado.fornecedores.corretor_contato}}), vigência até 09/01/2027; a AGO aprova seguro e valor (convenção, Cap. D, art. 28). Categoria "Residencial com Comércio" pode estar certa: perguntar à corretora antes de mudar.

<!-- local: secao_11 -->
- Fornecedores: Zipzap {{privado.fornecedores.zipzap_tel}} (preferência 1); Distribuidora BH {{privado.fornecedores.distribuidora_bh_tel}}; Triângulo {{privado.fornecedores.triangulo_tel}} e {{privado.fornecedores.triangulo_email}} (pode receber por e-mail). Boleto pós-pago.

<!-- local: secao_12 -->
- Itens abertos (B#): B1 pilares do pilotis + rampa, B2 boilers/solar + fotovoltaica, B3 fachada, B4 facial + tag veicular, B5 base de recarga de carro elétrico, B6 infiltração da cobertura, B7 vaga 111 da Construtora Liderança: R$ 7.671,95 em 118 parcelas desde mar/2017 (extrato Prosind 10/12/2026); cálculo do escritório do advogado em 03/12/2026: R$ 15.457,21 com correção, juros, multa e 10% de honorários; próximo passo: pedir à {{privado.administradora.contato_nome}} que acione o {{privado.advogado.tratamento}} para executar o débito ou propor usucapião e trazer a vaga para visitantes; no e-mail semanal, o B7 leva botão mailto para a {{privado.administradora.contato_nome}}, no formato dela.
- Datas e autoria (melhorias): seção no e-mail semanal APROVADA pela {{privado.gestor.nome}} em 10/12/2026 (vale sobre o prompt da tarefa, que manda seguir a decisão datada mais recente); estilo pedido por ela em 10/12/2026; fornecedores da aba Fornecedores vieram de busca na web em 10/12/2026.
- Na Pauta da próxima assembleia (Outros pontos), rampa/pilotis vira só "B1 (ver Melhorias)".
- Pontos de atenção das melhorias ({{privado.gestor.nome}}, 10/12/2026): vão para a seção ⚠️ Pontos de atenção do e-mail semanal, uma linha curta cada, enquanto o item estiver aberto. Hoje: (1) B7: R$ 3.400,04 da dívida da vaga 111 (58 parcelas de mar/2017 a nov/2021) já têm mais de 5 anos e podem prescrever; pedir logo à {{privado.administradora.contato_nome}} que acione o {{privado.advogado.tratamento}}. (2) B2: a economia dos boilers é no gás, não na luz; confirmar com a Manut. (3) B2: fotovoltaica própria reduz o benefício do Cemig SIM (C6); ler o contrato antes. (4) B2: no telhado há área reservada à construtora (Convenção art. 31) que a fotovoltaica não pode usar. (5) B1: o laudo/ART deve dizer que é recuperação, não mudança na estrutura (mudança pede unanimidade, art. 22). (6) B4: reconhecimento facial precisa de opção para quem não quiser cadastrar o rosto (LGPD). (7) Cobranças: a multa de 10% da convenção (art. 27) passa do limite legal de 2%; cobrar 2%.
- B2: gás Gasmig ~R$ 13 mil/mês x luz ~R$ 3 mil/mês (demais pontos do B2 estão nos Pontos de atenção acima).
- Quóruns (Convenção cap. D): maioria simples dos presentes (art. 22, caput); unanimidade para fachada e modificação na estrutura (art. 22); 2/3 dos proprietários para regimento, voluptuárias e destino de área comum (art. 23); úteis: maioria dos condôminos (CC 1.341, II). Conselho consultivo autoriza despesas extraordinárias (art. 18). Rateio: apto tipo 1,711%, cobertura 2,522%, vaga 0,094% (art. 24.1).

<!-- local: secao_13 -->
Convenção; Regulamento Interno; Ata AGO/AGE 30/09/2026; Instruções aos moradores; Manual de faxina; Cronograma (CSV); DBE 15/12/2025; Proposta GW 498-2026; Proposta Saniservis SAS/188-A/25; 3º aditivo 224/99; Apólice Allianz Condomínio; resumo de contratos (cópia 08/12/2026). Contratos Prosind e Paraíso das Bombas estão na raiz do Drive (ids na seção 10), não nesta subpasta.
- Modernização da Convenção e do Regulamento Interno (Google Docs, id {{privado.documentos.minuta_convencao_id}}, criado em 10/12/2026 a pedido da {{privado.gestor.nome}}): resumo, minuta artigo por artigo (C1–C6 convenção, R1–R12 regimento, D1 alçadas) e edital da AGE. Situação: rascunho; antes de convocar, revisão jurídica via {{privado.administradora.contato_nome}}, contagem dos 2/3 (66 ou 56 unidades) e valores em aberto. Convocação continua por carta (art. 20) até a mudança ser aprovada.

<!-- local: secao_14_pastas -->
- Dentro da pasta Green Village ({{privado.drive.pasta_raiz_id}}): 01 — Financeiro ({{privado.drive.financeiro_id}}) · 02 — Assembleias ({{privado.drive.assembleias_id}}; subpasta 2026: ata AGO/AGE 30/09/2026 e minuta de modernização/edital AGE) · 03 — Contratos e Fornecedores ({{privado.drive.contratos_id}}; subpasta Propostas e cotações {{privado.drive.propostas_id}}: GW 498-2026, Saniservis SAS-188-A-25, Azul Service dez/2026; apólice Allianz, 3º aditivo Saniservis, resumo de contratos) · 04 — Gestão Operacional ({{privado.drive.operacional_id}}: instruções aos moradores, manual de faxina) · 05 — Planilhas de Gestão ({{privado.drive.planilhas_id}}: Melhorias e Pendências; as demais planilhas, ver abaixo) · 06 — Documentos Institucionais e Normativos ({{privado.drive.normativos_id}}: convenção e regimento .md) · 07 — Memória do Claude ({{privado.drive.memoria_id}}: registro de processados, mapa documentos x controles) · 08 — Manutenção e Melhorias ({{privado.drive.manutencao_id}}: cronograma) · 09 — Comunicação ({{privado.drive.comunicacao_id}}).

<!-- local: secao_14 -->
- Datas e autoria (Drive): estrutura criada em 10/12/2026.
- Os arquivos da pasta "nova pasta" (raiz do Drive, id {{privado.drive.nova_pasta_id}}) NÃO podem ser movidos por Claude: planilhas Manutenção, Contratos, Estoque de limpeza, Balancete nov/2026 completo; PDFs Prosind, Paraíso das Bombas, Saniservis, convenção, regimento, manual de normas, apólice, COND 2025, Unidades em débito 11/12/2026. Os ids não mudam; as referências acima continuam valendo. A {{privado.gestor.nome}} move à mão para 05, 03, 06, 01 se quiser.
- Duplicados nessa pasta (Claude não consegue apagar): Manual de faxina .md, Instruções básicas .md e apólice PDF 2026 (já existem organizados em 04 e 03).
- Pendente: DBE 15/12/2025 (subpasta Documentos) sem classificação.
- Proposta não solicitada Azul Service (portaria/ASG, dez/2026): arquivada em 03; sem lançamento em planilha porque vale a decisão de manter a Saniservis (seção 1).
