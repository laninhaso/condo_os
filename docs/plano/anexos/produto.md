# Anexo — Produto (Head de Produto)

Os cards PRD-xx estão em `docs/plano/F*.md`. Aqui ficam as definições que os orientam. Não foi lida a produção real; o que se afirma da produção vem de `docs/lacunas-producao-vs-produto.md`.

## Personas e prioridade

| Persona | Papel no plano | Jornada que paga o produto |
|---|---|---|
| Síndica orgânica do Green (cliente zero) | Valida paridade e aprova cada rotina (regra do `apply.md`) | Abre o painel, vê 3 ações e 3 pontos de atenção, registra relato por Telegram ou e-mail, recebe a vitrine semanal. Zero tarefa agendada do Claude |
| Síndico profissional multi-condomínio | Comprador do MVP | Onboarding de um condomínio em menos de 30 min; visão consolidada; alertas sem abrir 5 planilhas |
| Conselheiro | Leitor com permissão restrita | Vitrine e financeiro em leitura, sem nome nem inadimplência individual |
| Administradora | Fonte de dados, nunca dependência | Entrega balancete e inadimplência (PDF por e-mail, portal ou manual) por conector |
| Morador | Fase tardia; exige papéis e LGPD antes | Comunicados, solicitação, reserva, consulta de documento |

Ordem: síndica Green, síndico profissional, conselheiro, administradora, morador.

## Definições

**Paridade com a produção** = cada rotina que hoje depende do Claude roda no motor, com saída comparada em modo sombra por no mínimo 4 semanas e aprovação da síndica: vitrine semanal, alertas no último dia útil, processamento de retornos por e-mail, painel sem artefato do Claude.

**MVP vendável** = paridade + o que um 2º condomínio exige sem mexer no código: onboarding guiado, isolamento testado, backup e restauração, serviço fora do notebook, painel web com login por papel, LGPD mínima, e um condomínio real não-Green rodando 30 dias.

Fora do MVP: cobrança e faturamento, assembleias, portal do morador, Postgres.

## Ordem de entrega por valor

1. Harness e provas (F0, F1): sem isso o resto não é seguro.
2. Vitrine, financeiro e alertas em sombra: primeiro valor visível à síndica.
3. Retornos por e-mail.
4. Painel web.
5. 2º condomínio.
6. Papéis e portal.
7. Governança e comercialização.

## O que não fazer agora

Migrar para Postgres sem medição; trocar o Sheets antes do importador e do espelho; portal do morador antes de papéis e LGPD; WhatsApp não oficial; reativar áudio sem decisão (DEC-04); interface sem 2ª implementação ou falsa; cobrança antes de um 2º condomínio real; desligar tarefa do Claude sem sombra e aprovação; qualquer decisão motivada só por particularidade do Green.

## Perguntas ao dono (viraram cards DEC-)

Repositório oficial (DEC-01); áudio e WhatsApp (DEC-04); hospedagem (DEC-03); qual é o 2º condomínio (DEC-05); quem faz a revisão humana de segurança dos papéis e do portal, já que o desenvolvimento é por agentes (DEC-01 e DEC-06); se a síndica aceita 4 semanas de sombra por rotina e o desligamento reversível (PRD-05, PRD-07).
