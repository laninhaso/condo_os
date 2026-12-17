# Plano going forward do Condo OS

Data: 17/12/2026. Produzido por um time simulado de quatro especialistas (Produto, Arquitetura, Harness/DevEx e Qualidade-Segurança-Confiabilidade), cada um lendo o repositório de forma independente; a consolidação eliminou sobreposições e resolveu divergências (§5). **É um plano, não uma autorização:** nada aqui altera código, config ou produção. Os cards estão em `docs/plano/`, com índice gerado em `docs/plano/INDICE.md`.

## 1. Premissa e ponto de partida

O projeto sai do Claude Code **como um zip, as is**, vai para o GitHub e cresce lá. Tudo que o plano precisa está no zip: este documento, `docs/plano/`, o validador `ferramentas/cards.py` e o teste `tests/test_cards.py`.

Ponto de partida (v0.10.0, ver `docs/diagnostico-arquitetural.md`): o motor Python é determinístico e bem generalizado; a produção real ainda é um conjunto de prompts do Claude sobre Gmail, Drive e Sheets; não há usuários, interface própria, servidor, nem harness de agentes (`.claude/` só tem symlinks quebrados).

## 2. Para onde vamos

Dois destinos que se reforçam:

**O produto** (diretrizes de 17/12): independente de administradora, de provedor de IA e do Claude Code; multi-tenant testado; banco como fonte de verdade; execução em serviço próprio; painel web e portal com papéis; paridade total com o que a produção faz hoje.

**O sistema de construção** (o que o repositório ECC inspira): o produto é construído por agentes Claude Code com muita autonomia, **sob a regra "o modelo sugere, o código decide"**. Toda regra do `CLAUDE.md` que um script consegue checar vira hook local e job de CI; o CI é a autoridade porque hook local se contorna. O que o agente aprende vira teste, hook ou regra, nunca só texto, e sempre com aprovação humana.

## 3. O que adotamos do ECC, e o que não

Fonte: leitura do README do repositório público (versão citada 2.2.3); **diretórios internos, workflows e testes não foram abertos**, e os números do ECC (quantidade de agentes, skills, testes, cobertura) vêm de resumo e não foram verificados.

| Adotado | Como entra aqui |
|---|---|
| Hooks determinísticos (PreToolUse, PostToolUse, Stop, SessionStart) | HAR-04, HAR-05; repetidos no CI |
| Bloqueio de comandos destrutivos (GateGuard) | `guarda_destrutivo` (HAR-04) |
| TDD com evidência e loop de verificação antes de concluir | DoD de todo card; `parada_honesta` |
| Revisor em contexto novo; revisor de segurança acionado por caminho | HAR-06, HAR-09 |
| Subagentes com ferramentas restritas; worktrees em paralelo | HAR-06, HAR-10 |
| Auditoria da própria configuração de agentes no CI | QSE-03, HAR-07 |
| Aprendizado contínuo ("instincts") | HAR-11, mas com **contagem** no lugar de nota de modelo e **promoção só com humano** |
| Evals de skills | HAR-13, QSE-12 |
| Poucos MCPs, orçamento de contexto | HAR-03, HAR-06 (`orcamento_contexto.py`) |

| Não adotado | Por quê |
|---|---|
| Dezenas de agentes e comandos, revisores por linguagem | O projeto é Python; cada descrição consome contexto em toda sessão. Entram 4 agentes e 5 comandos |
| Promoção automática de aprendizado | Contradiz a diretriz "nada vindo de IA é fato confirmado" |
| Perfis de hook (minimal/standard/strict) | Segurança não é opcional; perfil único, o estrito |
| Distribuição como plugin; MCPs extras | O produto não é o harness. Gmail, Drive e Sheets ficam desligados no ambiente de desenvolvimento |
| Orquestração dependente de runtime externo | Worktrees e a Action própria bastam |

Detalhes do desenho em `docs/plano/anexos/harness.md`.

## 4. Fases

| Fase | Objetivo | Saída verificável | Cards |
|---|---|---|---|
| **F0** Bootstrap e harness | Zip no GitHub, CI verde, harness que bloqueia por código | Um agente abre PR de card; hooks e CI barram violações; baseline de métricas | `docs/plano/F0-…` |
| **F1** Fundação e provas | Transformar as diretrizes em testes; migração e backup; piloto do harness | Isolamento, "sem LLM", "sem administradora" e domínio puro provados; 1 card real feito pelo harness | `docs/plano/F1-…` |
| **F2** Fonte única de verdade | Banco dono dos dados; Sheets vira espelho; portas de integração | Apagar o espelho e regerar dá o mesmo conteúdo; nenhum job conhece Gmail, Drive ou Sheets | `docs/plano/F2-…` |
| **F3** Execução própria | Rotinas do Claude portadas ao motor, em serviço próprio, em sombra | 9 de 9 rotinas sem sessão do Claude; 2º condomínio real isolado | `docs/plano/F3-…` |
| **F4** Multiusuário e interface | Papéis, painel web, LGPD, portal | Login por papel; painel substitui o artefato; portal só liga com RIPD | `docs/plano/F4-…` |
| **F5** Escala e módulos | Financeiro ampliado, governança, Postgres se medido, comercialização | Condicional ao que F3 e F4 mostrarem | `docs/plano/F5-…` |

57 cards no total (inclui 6 decisões do dono, os cards `DEC-`). O índice com dependências, "desbloqueia", ondas de paralelismo e caminho crítico é gerado por código: `python3 ferramentas/cards.py --escrever`.

**Prazos.** Esforço P/M/G é só ordenação. O piso de calendário vem do modo sombra: 4 semanas consecutivas sem divergência por rotina (PRD-05, PRD-06) e 30 dias do 2º condomínio (PRD-08). Nenhum agente encurta isso, então F3 leva no mínimo alguns meses de relógio mesmo que o código fique pronto antes.

## 5. Divergências entre os especialistas e como foram resolvidas

| Tema | Posições | Decisão do plano |
|---|---|---|
| Chave de tenant | Roadmap original e QA: `condominio_id` em toda tabela já. Arquitetura: manter banco por condomínio com guarda `meta.tenant_id`; coluna só com Postgres compartilhado | **DEC-02** decide. Recomendação do plano: a da arquitetura (isolamento por estrutura é mais forte que por filtro, e a coluna agora é custo sem benefício). QSE-10 fica **condicional** em F5 |
| Cobertura mínima | QA propôs 85% global e 90% nos módulos de negócio | O piso inicial é a cobertura **medida** no baseline e só sobe (QSE-01); 85% e 90% são a meta. Impor 85% sem medir quebraria o CI no primeiro dia |
| Testes | QA sugeriu pytest | Mantém `unittest`; pytest só como executor se não exigir reescrita. `hypothesis` e mutação entram como dependência de desenvolvimento |
| Quem faz o piloto do harness | Harness propôs um card pequeno na F3 | Antecipado para F1 (HAR-14), usando ARQ-02; um harness não validado não deve construir a F2 |
| Backup | Arquitetura em F1, QA em F2 | F1 (QSE-09): é pré-requisito de qualquer migração de dados reais |
| Linter de arquitetura | Harness (HAR-08) e Arquitetura (ARQ-04) descreviam o mesmo | Fundidos em ARQ-04; a lista de nomes proibidos fica em QSE-02 e HAR-04 |
| Painel web | Produto e Arquitetura | Fundidos em ARQ-15; depende de DEC-04 (painel fora do Claude) |
| Interfaces | Várias portas propostas | Só entram com duas implementações ou uma falsa (diretriz 10); ARQ-09 e ARQ-13 declaram quais |

## 6. Decisões que só o dono pode tomar (cards `DEC-`)

| Card | Decisão | Bloqueia |
|---|---|---|
| DEC-01 | Repositório oficial; visibilidade e plano do GitHub; teto de gasto da API dos agentes; auto-merge; guarda da lista de nomes proibidos | Todo o F0 |
| DEC-02 | Chave de tenant e momento do Postgres | ARQ-06 em diante |
| DEC-03 | Hospedagem e operação do serviço | ARQ-10 |
| DEC-04 | Áudio, WhatsApp oficial, painel fora do Claude, memória curta | ARQ-12, ARQ-15 |
| DEC-05 | Qual é o 2º condomínio real e quando entra | PRD-08 |
| DEC-06 | Encarregado, bases legais, retenção, contrato de operador | QSE-14, portal |

Além das decisões, **cards de produção** (PRD-04, PRD-07) só se fecham com a síndica: congelar planilha e desligar tarefas do Claude. E há pontos em que o agente nunca decide sozinho, em `docs/plano/anexos/seguranca-e-qualidade.md` §4.

## 7. Como executar cada card

**Definition of Ready.** Resumo e critérios de aceite verificáveis (comando e saída); dependências já na `main` (`python3 ferramentas/cards.py --pronto ID`); arquivos tocados sem conflito com card ativo; as 7 perguntas da diretriz respondidas; risco classificado (se alto, aprovação humana prevista); nada exige produção, segredo real ou decisão aberta; orçamento de turnos e tokens definido.

**Definition of Done.** Cada critério de aceite tem evidência colada no PR; `scripts/checar.sh` e `ci-ok` verdes; testes novos usam `_exemplo`; mudou `core/` → VERSION, CHANGELOG com "Como aplicar", `versao_core`; só documentação → VERSION intacta; dívida encontrada vai para `docs/roadmap-arquitetural.md`, não é corrigida por conta própria; revisão em contexto novo aprovada; retro de 3 linhas; `docs/plano/concluidos.txt` e as linhas `Desbloqueia` atualizados.

**Paralelismo.** Um card, um agente, um worktree; no máximo 3 em paralelo no início, subindo só se a taxa de conflito e de retrabalho permitir (HAR-10). O índice mostra as ondas que podem ir em paralelo.

## 8. Métricas

**Produto** (coleta automática, sem dado pessoal; PRD-02):
1. Rotinas de produção executadas sem sessão do Claude: de 5 de 9 para 9 de 9.
2. Tempo de onboarding de um condomínio: menos de 30 min até `prontidao` verde.
3. Divergência da vitrine nova contra a de produção: zero seções por 4 semanas seguidas.
4. Pendências fechadas por rotina automática, com taxa de correção humana abaixo de 10%.
5. Horas de síndico poupadas (diário de tempo antes e depois, 2 semanas cada).
6. Testes de isolamento entre condomínios: 100% verdes.
7. Falha de job notificada em menos de 1 h.

**Harness** (HAR-07, HAR-15):
1. Taxa de bloqueio por hook (estável e baixa).
2. Rodadas de CI até verde por card (meta ≤ 2).
3. Retrabalho de revisão (achados por PR e % corrigidos na primeira volta).
4. Lead time e custo por card (tokens e dólares).
5. Violações que passaram pelos hooks e chegaram ao CI (meta 0; cada uma vira lição).
6. Orçamento de contexto (descrições de agentes, skills e regras) e tamanho do `CLAUDE.md`.
7. Escore dos evals contra o baseline, e fração de lições promovidas a código.
8. Conflito entre cards paralelos e reversões de merge.

## 9. Como os cards são escritos e validados

Formato fixo em `docs/plano/F*.md`: `### ID — Título` e os campos Fase, Origem, Resumo, Entregáveis, Aceite (itens numerados), Depende de, Desbloqueia, Esforço, Agente-pronto, Risco. O validador `ferramentas/cards.py` confere: ids únicos, campos obrigatórios, dependência existente, ausência de ciclo, dependência nunca em fase posterior, mínimo de 3 critérios de aceite (1 nas decisões). Ele preenche a linha `Desbloqueia` e gera `docs/plano/INDICE.md`. `tests/test_cards.py` roda no CI e falha se o plano e o índice ficarem inconsistentes.

## 10. Para começar depois do zip

1. Descompactar numa pasta nova; **antes** do `git init`, rodar `python3 -I ferramentas/aplicar.py varrer` e `scripts/checar.sh`.
2. Responder DEC-01 (§6) e executar HAR-01: repositório, commit único de baseline, tag.
3. A partir daí, cada card entra como issue; a ordem é a do índice. Os cards de F0 podem ser feitos numa sessão interativa do Claude Code antes de existir a Action de agentes (HAR-09).

## 11. Anexos (o que cada especialista entregou)

- `docs/plano/anexos/produto.md`: personas, MVP vendável, paridade, o que não fazer.
- `docs/plano/anexos/arquitetura.md`: arquitetura-alvo e ADRs.
- `docs/plano/anexos/harness.md`: desenho de `.claude/`, hooks, ciclo de self-improvement, Actions seguras.
- `docs/plano/anexos/seguranca-e-qualidade.md`: pirâmide de testes, gates, STRIDE, LGPD, confiabilidade.
