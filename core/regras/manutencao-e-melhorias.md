# Manutenção e melhorias

## Manutenção
- Planilha com duas abas: Controle (itens, periodicidade, próxima data por fórmula) e Histórico (serviços feitos, o mais recente no topo). Ver `core/planilhas/manutencao.md`.
- Áudio ou relato {{gestao.do_cargo}} vira uma linha no Histórico e atualiza a "Última execução" do Controle. Serviço feito só entra com relato ou e-mail do prestador que comprove.
- Garantia de peça trocada só é lançada com NF, proposta ou relato.
- Itens "Sob demanda" não geram alerta.
- Mensagem ao prestador: com contrato de valor fixo ({{manutencao.contratos_valor_fixo}}), pedir só a data (e, sendo mensal, se a visita do mês já foi feita); sem contrato ({{manutencao.sem_contrato}}), pedir data e confirmar o valor.
- Fica fora da seção de manutenção: {{manutencao.nao_entra}}.

## Melhorias e eventos extraordinários
- Obra ou investimento fora da rotina entra em Melhorias (B#), não em Pendências.
- Separar FATO de ESTIMATIVA (coluna "Base da estimativa").
- Selos no e-mail pela prioridade: Segurança, Maior economia, Cobrança/Caixa; demais sem selo.
- Fornecedores achados na web entram sem avaliação: conferir CNPJ, CREA e referências antes de contratar.
- Tom: {{preferencias.tom_melhorias}}.
- Em decisões de assembleia, citar o quórum em poucas palavras (coluna "Quem decide e quórum").
