# Roadmap arquitetural incremental

Data: 17/12/2026. Deriva de `docs/diretrizes-estrategicas.md` e `docs/diagnostico-arquitetural.md`. **É um plano, não uma autorização.** Nenhum item abaixo foi executado, e cada um precisa de aprovação antes de começar. Convive com o `plano.md` (tickets CO-xxx); onde um item já existe lá, é citado.

Regras do roadmap: sem reescrita; um passo por vez; cada passo entrega valor sozinho, é testado e não altera a produção do Green sem aprovação da síndica (estados `rascunho` → `sombra` → `producao`).

## Visão em ondas

```
Onda 0  Higiene e prova            (dias)      remove riscos baratos, prova o que já se afirma
Onda 1  Fonte única de verdade     (semanas)   o banco vira dono dos dados; Sheets vira espelho
Onda 2  Execução própria           (semanas)   agendador, servidor e jobs sem o Claude
Onda 3  Contratos de integração    (semanas)   administradora, e-mail, armazenamento, IA, canais
Onda 4  Multiusuário e interface   (meses)     usuários, papéis, painel web, portal
Onda 5  Escala e domínio completo  (meses)     Postgres, multi-tenant compartilhado, módulos novos
```

## Onda 0 — higiene e prova (baixo risco, alto retorno)

| ID | Item | Por quê | Depende | Risco |
|---|---|---|---|---|
| A0.1 | **Definir o repositório oficial** e destino do baseline importado (este repositório estava vazio; o CHANGELOG cita outro no GitHub) | Evitar dois históricos | — | Baixo; decisão do dono |
| A0.2 | Tornar o **teste de isolamento entre condomínios** real (CO-015): dois condomínios na mesma máquina, nenhum lê/escreve no outro | Diretriz 6.3 exige isolamento "testado" | — | Baixo |
| A0.3 | **Trocar `green-village` por `_exemplo`** nos testes e em `check_fidelidade.py` (padrão); manter o Green como regressão opcional | Diretriz 9: nenhuma decisão só para o Green | — | Baixo |
| A0.4 | Tirar **nomes de fornecedores concorrentes e do quadro de funcionários** do `config.yaml` versionado (para `privado.yaml` ou cadastro); renomear `login_env` para neutro | Dados de terceiros em arquivo versionado | A0.1 | Baixo; mexe em config do Green: **precisa de aprovação** |
| A0.5 | Consertar os links quebrados `.claude/skills/*` (`../../skills` → `../../core/skills`) | Skills de dev não carregam | — | Nulo |
| A0.6 | Teste "**opera sem administradora**" (`administradora.existe: false`) e "**opera sem LLM**" (sem `llm.backend`) rodando o fluxo semeado inteiro | Provar 2 e 4 em vez de afirmar | — | Baixo |
| A0.7 | **Backup cifrado e restauração** do banco (CO-014) | Hoje há uma cópia, num notebook | — | Médio (chave) |
| A0.8 | Verificação **estática** no CI: nenhum nome de condomínio/administradora em `src/` e `core/` (já há varredura; ampliar), e nenhuma escrita fora de `Repositorio` (CO-026) | Manter a regra viva | — | Baixo |
| A0.9 | Fechar as **4 decisões em aberto** do inventário (áudio, WhatsApp oficial, painel fora do Claude, memória curta) | Destravam o resto | — | Decisão do dono |

## Onda 1 — fonte única de verdade

Objetivo: o banco do motor é a verdade; o Google Sheets é espelho somente leitura (decisão 3 do plano; diretriz 6.2).

| ID | Item | Observação | Depende | Risco |
|---|---|---|---|---|
| A1.1 | Tabelas que **faltam**: Melhorias, Histórico financeiro, Registro de documentos, Alertas emitidos, Execuções (hoje só planilha); migrações Alembic | Esquema espelha `core/planilhas/*.md` | A0.1 | Médio |
| A1.2 | **Chave de tenant no esquema** (`condominio_id` em toda tabela de negócio, ou schema por condomínio), mesmo mantendo um banco por condomínio | Preparar o Postgres; hoje migrar exigiria reescrever tabelas | A0.2 | **Alto**: é o ponto de não retorno do esquema; decidir com cuidado, em uma migração só |
| A1.3 | **Importador completo** das planilhas atuais (idempotente, com relatório de diferenças) | `importador.py` hoje cobre só parte | A1.1 | Médio |
| A1.4 | **Espelho banco → Sheets** somente leitura (CO-027); reconstruível | Dá à síndica a visão a que está acostumada sem 2ª fonte | A1.3 | Médio |
| A1.5 | **Congelar a escrita manual** em planilha por condomínio, com data combinada e aprovação | Elimina 2 fontes de verdade | A1.4, aprovação | **Alto** (muda a produção) |
| A1.6 | Entidades de domínio que **não existem**: unidades, moradores/proprietários, fornecedores, contratos como cadastro, áreas comuns | Base de portal, reservas, inadimplência por unidade | A1.2 | Médio |

## Onda 2 — execução própria

Objetivo: produto roda sem sessão do Claude e sem notebook pessoal (diretriz 5).

| ID | Item | Observação | Depende | Risco |
|---|---|---|---|---|
| A2.1 | **Agendador central** que percorre os condomínios, com fila por tenant e retentativa/backoff, em cima do `executar` e do `job_runs` atuais | Evolui o que existe (CO-051/052) | A0.2 | Médio |
| A2.2 | **Serviço** (container/systemd) no lugar do `launchd` do Mac (CO-062); persistência fora do notebook | Hospedagem a decidir | A0.7 | Médio |
| A2.3 | **Log estruturado, `condoos saude`, alerta de falha** ao operador (CO-051) | Observabilidade mínima | A2.1 | Baixo |
| A2.4 | **Portar rotinas** do Claude para jobs, uma de cada vez, **em sombra com comparação**: vitrine/e-mail semanal (CO-035) → alertas semanais → compra recorrente → conferência de documentos | Ver `lacunas-producao-vs-produto.md` | A1.3 | Médio por rotina; **aprovação por rotina** |
| A2.5 | **Retornos por e-mail** na fila `relatos` (canal `email`), dedupe determinístico, sem LLM | Item 4 das lacunas | A1.1 | Médio |
| A2.6 | **Financeiro no motor** (balancete → grupos → variação → fundo de reserva; CO-020) e entrada da vitrine sem JSON manual | Remove a dependência de preparo manual | A1.1 | Médio |
| A2.7 | **Desligar** cada tarefa agendada do Claude depois do período em sombra, com aprovação | Reversível: manter o prompt como plano B | A2.4 | **Alto** (produção) |

## Onda 3 — contratos de integração (interfaces)

Só criar a abstração quando houver **duas** implementações reais ou uma falsa para teste (evita abstração teórica). Prioridade pelo que já dói.

| ID | Interface | Implementações iniciais | Observação |
|---|---|---|---|
| A3.1 | `ProvedorEmail` (enviar, buscar, anexo) | Gmail API (existe), falsa em memória (CO-031) | Permite SMTP/outro depois; testes sem rede |
| A3.2 | `Administradora` (inadimplência, balancete, extrato, solicitação) | **PDF por e-mail** (existe), **portal Playwright** (existe, config), **manual/síndico** (nula) | Formaliza a independência da Prosind; teste com "sem administradora" |
| A3.3 | `ProvedorIA` (completar, extrair, resumir) com **log, custo, fila e retentativa** | Compatível OpenAI/local (existe), **Anthropic nativo**, desligado | Registro de origem; saída sempre vira proposta (existe) |
| A3.4 | `Armazenamento` de documentos | Pasta local/S3, **Drive** como plugin | Tira o Drive do caminho crítico |
| A3.5 | `Canal` de mensagens (Telegram existe; e-mail; WhatsApp **oficial** se aprovado) | Fila `relatos` já comporta canais | Decisão 2 do inventário |
| A3.6 | `Banco` | SQLite (existe), **Postgres** (CO-056) | Rodar a suíte nos dois |
| A3.7 | `Bancos/Extratos` (OFX/CSV existe; Open Finance depois) | `conciliacao.py` | Sem pressa |

## Onda 4 — multiusuário e interface

| ID | Item | Observação | Depende | Risco |
|---|---|---|---|---|
| A4.1 | **Usuários, papéis e permissões** por condomínio (síndico, conselheiro, administradora, funcionário, prestador, morador); auditoria por usuário | Lacuna S1/S3 | A1.2 | **Alto** (segurança) |
| A4.2 | **Painel web próprio** (pendências, manutenção, financeiro, fila de relatos), servido pelo motor; mapeia o dashboard atual | Item 1 das lacunas; substitui o artefato do Claude | A1.3, A4.1 | Médio |
| A4.3 | **Relatórios e e-mails** gerados pelo produto, com histórico e reenvio | Já existe a base | A2.4 | Baixo |
| A4.4 | **Assistente conversacional** como camada opcional sobre o banco, citando origem | Diretriz 4.2 | A3.3 | Médio |
| A4.5 | **Portal do morador** (comunicados, solicitações, reservas, documentos, ocorrências) | Exige LGPD (CO-016) e A4.1 | A4.1, A1.6 | Alto |
| A4.6 | **LGPD operacional**: retenção, expurgo, bases legais, registro de tratamento (CO-016) | Pré-requisito do portal | — | Médio |

## Onda 5 — escala e domínio completo

| ID | Item | Observação |
|---|---|---|
| A5.1 | **Postgres** (CO-056) com um schema por condomínio ou chave de tenant + RLS; migração preservando ids, histórico e auditoria | Só quando houver necessidade operacional |
| A5.2 | Módulos da diretriz 7: financeiro completo (contas a pagar/receber, rateios, orçamento), governança (assembleias, atas, votações), obras e projetos, reservas | Por prioridade do dono |
| A5.3 | **Verificação do app Google** ou migração de escopos (CO-061/064) antes de ~50 condomínios | Bloqueio comercial |
| A5.4 | Faturamento e planos, onboarding autoatendido (`condoos novo`, CO-050) | Comercialização |

## Dependências críticas (caminho)

`A0.1` → `A0.2` → `A1.2` → `A1.3` → `A1.4` → `A1.5` → `A2.4` → `A2.7`
`A1.2` → `A4.1` → `A4.2` → `A4.5`
`A3.x` seguem a necessidade de `A2.x`/`A4.x`; não preceder.

## Riscos principais e mitigação

| Risco | Mitigação |
|---|---|
| Quebrar a produção do Green durante a transição | Estados `rascunho`/`sombra`/`producao`; comparação por seção (CO-035); aprovação por rotina; manter prompt do Claude como plano B |
| Escolher mal a chave de tenant (A1.2) | Decisão isolada, documentada, com prova de conceito em `_exemplo` antes de aplicar |
| Duas fontes de verdade durante a migração | Janela curta com data combinada; espelho somente leitura (A1.4) antes de congelar (A1.5) |
| Abstração demais | Interface só com 2 implementações ou 1 falsa para teste; ver diretriz 10 |
| Custo/limite de IA | Camada com log e cota (A3.3); todo caminho tem versão sem IA (A0.6) |
| Dados pessoais (LGPD) | Política e expurgo (A4.6) antes do portal; anonimização antes de qualquer LLM (já existe) |
| Hospedar o produto de um notebook | A2.2 antes de qualquer segundo condomínio real (CO-058) |

## Pendências que precisam do dono

1. Qual é o **repositório oficial** e se este deve virar a origem.
2. Aprovar a **Onda 0** (nenhum item toca produção, exceto A0.4, que mexe em config do Green).
3. As quatro decisões em aberto do inventário (áudio, WhatsApp oficial, painel fora do Claude, memória curta).
4. Onde hospedar (Onda 2) e qual banco gerenciado.
