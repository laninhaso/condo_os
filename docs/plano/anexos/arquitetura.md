# Anexo — Arquitetura (Arquiteto-chefe)

Cards ARQ-xx em `docs/plano/F*.md`. Fatos abaixo vêm do código v0.10.0.

## Fatos que sustentam o plano
- Um SQLite por condomínio em `data/<id>/condo.db`, WAL (`db.py`). O isolamento é por arquivo e não há teste que o prove.
- Escrita única: `Repositorio.escrita(origem)` devolve um `Escritor` com `upsert` e `adicionar`; não há exclusão; toda escrita grava `Auditoria`, mas só com `origem` em texto, sem ator, correlação ou tenant.
- Jobs: registro por decorador `@job`, idempotência por `(job, chave)` em `job_runs`, janela de recuperação de 7 dias, execução travada após 30 min. `executar` roda **um** condomínio; não há loop sobre vários, fila nem backoff.
- Seams já existentes: `llm.Backend` (Protocol), `administradora.Pagina`, `tarefas.criar_gmail`, cliente `Telegram`, `Config` com `model_extra`.
- Não existem: servidor web, usuários, papéis, chave de tenant no esquema, backup, agendador multi-tenant, fila, ator na auditoria.

## Arquitetura-alvo

```
APRESENTAÇÃO   CLI | painel web (FastAPI + Jinja) | Telegram/e-mail como Canal | espelho Sheets (somente leitura)
      │ só chama ↓
APLICAÇÃO      casos de uso = jobs + comandos; sem regra de negócio; recebem Contexto(tenant, ator, relógio)
      │
DOMÍNIO        funções puras e determinísticas: vencimentos, inadimplência, conciliação, financeiro, calendário
      │          (não importam gmail, llm, sheets, playwright; Decimal; relógio injetado)
PERSISTÊNCIA   modelos + Repositorio (única porta de escrita) + Alembic; SQLite agora, Postgres depois; Auditoria
INTEGRAÇÕES    portas com ≥2 implementações ou 1 falsa: ProvedorEmail | Administradora | Armazenamento | Canal | PlanilhaEspelho
INTELIGÊNCIA   ProvedorIA: anonimiza → valida (pydantic) → grava Proposta com origem → humano aprova
AGENDAMENTO    `condoos servir`: laço sobre tenants → fila no banco → executar() idempotente → saúde e alerta
```

O que muda: a fronteira do domínio passa a ser **verificada por teste**; `Contexto` ganha tenant e ator; surge um agendador que percorre tenants; Gmail e Drive viram plugins atrás de portas; Sheets vira espelho; entram API, painel e usuários. Tudo são adições, nenhuma reescrita.

## ADRs

| Decisão | Opções | Recomendação | Por quê | Reversibilidade |
|---|---|---|---|---|
| Chave de tenant | banco por tenant; schema por tenant; coluna + RLS | Agora: banco por tenant com guarda `meta.tenant_id` (ARQ-03). No Postgres: schema por tenant. Coluna + RLS só acima de centenas de tenants | `Repositorio(cid)` já mapeia 1:1; isolamento por estrutura é mais forte que por filtro | Média |
| Momento do Postgres | já; no 2º tenant real; só em escala | Só com necessidade operacional medida (ARQ-16), depois de API e usuários | SQLite em WAL aguenta um escritor por tenant; antecipar cria dois backends sem ganho | Alta se a suíte rodar nos dois |
| Framework web | FastAPI + Jinja; Flask; Django | FastAPI com templates no servidor | pydantic e Jinja já são dependências; menos JavaScript e menos superfície | Alta |
| Fila de jobs | tabela no banco; Celery/Redis; RQ | Tabela (evolução de `JobRun`) | Já há idempotência e recuperação; broker é infraestrutura que a diretriz proíbe sem necessidade | Alta |
| Agendador | cron por tenant; `condoos servir`; CronJob de Kubernetes | `condoos servir` em processo único (systemd ou container) | Tira a dependência do notebook; reaproveita `executar` | Alta |
| Eventos e auditoria | só `Auditoria`; outbox; event sourcing | `Auditoria` com ator e correlação; outbox só com consumidor real | Event sourcing é reescrita | Alta |
| Portas | interface para tudo; só com 2 impls ou 1 falsa; nenhuma | Só com 2 impls ou 1 falsa, com suíte de contrato compartilhada | Diretriz 10 | Alta |
| E-mail | Gmail; SMTP/IMAP; falsa | Gmail + falsa em memória | A falsa já paga a interface | Alta |
| Administradora | `model_extra`; porta formal | Porta com PDF por e-mail, portal e manual | Já são 3 caminhos reais | Alta |
| IA | direto no código; porta | Porta sobre `llm.Backend` com registro de chamadas; saída só vira `Proposta` | IA só lê, resume e sugere, com origem e revisão | Alta |
| Armazenamento | Drive; local/S3; ambos | Local como padrão, Drive como plugin | Tira o Drive do caminho crítico | Alta |
| Canais | só Telegram; Telegram + e-mail; WhatsApp | Telegram + e-mail; WhatsApp só pela API oficial após decisão (DEC-04) | A fila `relatos` já comporta canais | Alta |
| Espelho Sheets | fonte; espelho somente leitura | Espelho reconstruível (ARQ-08) | Diretriz 6.2 | Alta |

Vira registro formal: DEC-02 (chave de tenant), DEC-03 (hospedagem).
