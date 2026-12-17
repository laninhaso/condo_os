# CLAUDE.md — Condomínio OS (repositório do produto)

- Leia `README.md`, `core/README.md` e `apply.md` antes de mudar algo.
- `core/` é genérico: nada de nomes de condomínio, pessoas, fornecedores, e-mails, telefones, ids ou valores. O que muda por condomínio vira variável `{{...}}`, documentada em `core/variaveis.md`, com valor em `condominios/<id>/config.yaml` (ou `privado.yaml`, se for nome, e-mail ou id) e valor sintético em `condominios/_exemplo/`.
- Nunca grave CPF, senha, token ou dado de morador em arquivo do repositório. `privado.yaml` e `saida/` são ignorados pelo Git; não os force.
- Antes de commitar: `scripts/checar.sh` (validar + testes + ruff; para no primeiro erro). Nunca commite se falhar.
- Mudou o núcleo: suba `VERSION`, registre no `CHANGELOG.md` com a parte "Como aplicar" e atualize `aplicacao.versao_core` das configs; ajuste `apply.md` se o procedimento mudar.
- Não toque na produção de nenhum condomínio (Drive, planilhas, tarefas agendadas, memória) e não faça push sem autorização do dono.
- Novidades do Green Village: skill `core/skills/promover-para-condominio-os/SKILL.md`.

## Diretrizes estratégicas (17/12/2026): leia antes de qualquer funcionalidade

Fonte: `docs/diretrizes-estrategicas.md`. Estado atual: `docs/diagnostico-arquitetural.md`. Plano: `docs/roadmap-arquitetural.md`. Produção × produto: `docs/lacunas-producao-vs-produto.md`. **A diretriz não autoriza refatorar, migrar banco, trocar o Sheets, criar infraestrutura nem mudar a produção.** Ela orienta as decisões.

O Condo OS é o produto: Claude, Anthropic, Prosind, Google Sheets e o Claude Code são recursos substituíveis.

Antes de implementar, responda (e registre no PR/CHANGELOG quando a resposta for "não"):
1. Já existe? (`src/condoos/`, `core/`, `plano.md`)
2. Funciona em outro condomínio sem mexer no código? Se não, que variável vira config ou cadastro?
3. Depende de Prosind, Sheets/Drive, Claude ou outro fornecedor? Isso só pode ficar num conector explicitamente identificado, atrás de interface.
4. Funciona sem LLM? Regra de negócio é determinística. IA só em leitura de documento, interpretação de e-mail, resumo e sugestão, sempre com validação, origem registrada e revisão humana; nada vindo de IA é fato confirmado.
5. Funciona sem sessão do Claude Code aberta (agendador, fila, notificação do próprio produto)?
6. Preserva isolamento entre condomínios (um tenant nunca lê o outro) e é testado?
7. Preserva as instâncias existentes (Green, Yellow, `_exemplo`)?

Regras permanentes:
- Nenhuma regra de negócio em fórmula ou formato de planilha; Sheets/Drive são espelho ou conector, não arquitetura.
- Nenhuma decisão tomada só para resolver uma particularidade do Green Village. Testes novos usam `_exemplo`.
- Prosind (e qualquer administradora) só aparece em config da instância ou em conector identificado, nunca em nome de variável, regra ou módulo essencial.
- Funcionalidade de produção hoje feita por prompt do Claude (dashboard, e-mail semanal, alertas, processamento de retornos) é funcionalidade do produto: ao tocá-la, o alvo é o motor determinístico, com o prompt como plano B.
- Dependência inadequada encontrada: não corrija por conta própria; registre em `docs/roadmap-arquitetural.md` (seção da onda correspondente) com o porquê.
- Sem abstração teórica: interface nova só com duas implementações ou uma falsa para teste. Mudança incremental, testada, sem reescrita.
- Mudou só documentação: não suba `VERSION`.
