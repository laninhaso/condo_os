# Painel {{gestao.do_cargo}} (artefato ao vivo)

Página privada que {{gestao.cargo_com_artigo}} abre logada na própria conta; lê as planilhas pelo conector Google de quem abre e **não guarda dados no código**. Mesmo conteúdo e visual da antiga versão completa do e-mail semanal, com:

- ao lado de cada item com código: **✓ Concluído** e uma caixa de texto ("Enviar") que vai sempre para o Claude;
- **AO VIVO**: Concluído some o item, grava o status (Pendências G = Resolvido; Melhorias N = Concluído) e o histórico, e puxa o próximo da fila; relato livre é processado na própria página (o Claude reescreve o item e grava só Situação, Próxima ação, Status, Última atualização e Histórico); pedido estrutural vira "Proposta para o dev" e não é aplicado;
- fila em Relatos (`core/planilhas/relatos.md`): salva primeiro, processa depois; no limite de uso o retorno fica "pendente" e a página tenta de novo em 15, 30 e 60 minutos;
- **Pergunte ao Claude**: caixa no topo que responde lendo planilhas e documentos do Drive (inclusive convenção e regimento), sempre com a fonte, e diz "Não encontrei isso nos registros do condomínio" quando falta dado; não grava nada;
- visão `#manutencao-AAAA-MM`: detalhamento dos gastos de manutenção do mês (Histórico financeiro, lançamentos de manutenção do balancete, Histórico da manutenção), com a mesma regra do quadro da vitrine para os números baterem;
- cache no aparelho (abre na hora) e gravação em segundo plano;
- cabeçalho com foto do prédio (arquivo do próprio artefato) e texto em CSS, igual ao e-mail.

Nunca apaga linha nem mexe em custos, quóruns e planos de melhorias.

## Replicar num condomínio novo
1. Exportar o HTML do painel em produção e trocar ids de planilha, nome do condomínio, nome da administradora e do banco pelas variáveis deste núcleo antes de versionar (o HTML do Green ainda não está no repositório: ver CHANGELOG 0.10.0, pendências).
2. Publicar como artefato privado na conta de quem opera; o conector Google dessa conta precisa ser o do condomínio.
3. Registrar o link na aba Cadastro do condomínio (categoria Links) e em `privado.paineis.painel_url`.

## Limite conhecido
O painel depende do runtime de artefatos do Claude (conector e capacidade de chamar o modelo no plano de quem abre). No plano de longo prazo (motor Python + LLM local) ele vira uma página local servida pelo `condoos`, lendo o banco; a fila Relatos já tem o formato para isso.
