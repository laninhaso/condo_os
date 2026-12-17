# Condomínio OS

Gestão condominial com o Claude: regras, prompts de tarefas agendadas, modelos de planilha, skills, memória e e-mail semanal, escritos uma vez no **núcleo** e aplicados a cada condomínio por uma **configuração** própria. O Ed. Green Village é a primeira instância e o lugar onde as novidades nascem.

> Versão **0.10.0** (`VERSION`). Repositório privado. Ver `CHANGELOG.md`.
>
> **Direção do produto:** `docs/diretrizes-estrategicas.md` (independente de administradora, de provedor de IA e do Claude Code). Diagnóstico: `docs/diagnostico-arquitetural.md`; roadmap: `docs/roadmap-arquitetural.md`; **plano de cards: `docs/plano-going-forward.md`**.

## Estrutura

| Caminho | O que é |
|---|---|
| `core/` | núcleo genérico com variáveis `{{...}}`: `regras/`, `prompts/`, `planilhas/`, `skills/`, `memoria/`, `email/`, `interfaces/`. Catálogo de variáveis em `core/variaveis.md` |
| `condominios/<id>/config.yaml` | parâmetros não sensíveis de um condomínio (versionado) |
| `condominios/<id>/regras-locais.md` | regras que só existem naquele condomínio e entram na memória dele (versionado, sem dado sensível: usa `{{privado.*}}`) |
| `condominios/<id>/privado.yaml` | nomes, e-mails, ids de Drive, planilhas, tarefas e painéis (**fora do Git**); as chaves estão em `privado.exemplo.yaml` |
| `condominios/_exemplo/` | condomínio sintético: molde para um novo e base dos testes |
| `scripts/check_fidelidade.py` | confere que a memória gerada não perde nenhuma regra da memória de produção |
| `src/condoos/` | motor determinístico (banco, escrita única, jobs, importador); ver `plano.md` |
| `ferramentas/aplicar.py` | valida, renderiza, compara versões e varre dados sensíveis |
| `apply.md` | como aplicar cada versão num condomínio |
| `CHANGELOG.md` | o que mudou em cada versão e como aplicar |

## Em 60 segundos

```bash
python3 -m pip install -r requirements.txt
```

```bash
python3 ferramentas/aplicar.py validar
```

```bash
python3 ferramentas/aplicar.py renderizar green-village --rascunho
```

```bash
python3 -m unittest discover -s tests
```

O `renderizar` grava em `saida/green-village/` (fora do Git) a memória, os prompts, as skills e os modelos de planilha prontos para o Green Village. Sem o `privado.yaml`, ids e contatos aparecem como `— (preencher …)`.

## Regras do repositório

- Nada de CPF, senha, token ou dado de morador em lugar nenhum. Nomes, e-mails e ids só no `privado.yaml` local.
- O núcleo não cita nenhum condomínio: `validar` falha se aparecer um termo de `seguranca.termos_exclusivos` dentro de `core/`.
- A produção do Green Village só muda com aprovação da síndica (`apply.md`, "Green Village: regras de proteção").

Requisitos: Python 3.11+ (testado em 3.11, 3.12 e 3.13 pelo CI). Instalação: `python3 -m pip install -e .` (ou `-r requirements.txt`). A operação usa o Claude (tarefas agendadas, projeto e skills) e os conectores Google Drive, Sheets e Gmail da conta do próprio condomínio.
