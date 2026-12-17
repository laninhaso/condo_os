# CLAUDE.md — Condomínio OS (repositório do produto)

- Leia `README.md`, `core/README.md` e `apply.md` antes de mudar algo.
- `core/` é genérico: nada de nomes de condomínio, pessoas, fornecedores, e-mails, telefones, ids ou valores. O que muda por condomínio vira variável `{{...}}`, documentada em `core/variaveis.md`, com valor em `condominios/<id>/config.yaml` (ou `privado.yaml`, se for nome, e-mail ou id) e valor sintético em `condominios/_exemplo/`.
- Nunca grave CPF, senha, token ou dado de morador em arquivo do repositório. `privado.yaml` e `saida/` são ignorados pelo Git; não os force.
- Antes de commitar: `scripts/checar.sh` (validar + testes + ruff; para no primeiro erro). Nunca commite se falhar.
- Mudou o núcleo: suba `VERSION`, registre no `CHANGELOG.md` com a parte "Como aplicar" e atualize `aplicacao.versao_core` das configs; ajuste `apply.md` se o procedimento mudar.
- Não toque na produção de nenhum condomínio (Drive, planilhas, tarefas agendadas, memória) e não faça push sem autorização do dono.
- Novidades do Green Village: skill `core/skills/promover-para-condominio-os/SKILL.md`.
