# Condo OS — Diretrizes estratégicas de produto e arquitetura

**Status:** diretriz estratégica aprovada (registrada em 17/12/2026)
**Natureza:** orientação permanente para decisões futuras de produto, arquitetura e desenvolvimento.
**Importante:** este documento **não autoriza** implementação ou refatoração imediata. Estabelece a direção que orienta a evolução do Condo OS.

Documentos derivados: `docs/diagnostico-arquitetural.md`, `docs/roadmap-arquitetural.md`, `docs/lacunas-producao-vs-produto.md`. O resumo operacional para sessões de desenvolvimento está no `CLAUDE.md`.

---

## 1. Visão do produto

O Condo OS deve evoluir para uma plataforma independente, completa e inteligente de gestão condominial. Não queremos um painel administrativo, um conjunto de planilhas automatizadas ou uma interface para consultar informações de uma administradora. Queremos um sistema capaz de administrar, acompanhar e apoiar a operação de um condomínio de ponta a ponta.

Atende: síndicos profissionais e orgânicos; conselheiros; administradoras; gestores operacionais; funcionários e prestadores (conforme permissões); moradores e proprietários.

A plataforma deve ser comercializável e utilizável por condomínios diferentes, com estruturas, administradoras, fornecedores, processos, documentos e regras próprias.

**Princípio fundamental:** o Condo OS é o produto. Claude Code, Anthropic, Prosind, Google Sheets e qualquer outro fornecedor ou ferramenta são recursos substituíveis, nunca a identidade ou a dependência estrutural do produto.

## 2. Independência total da Prosind

O Condo OS deve ser completamente independente da Prosind. A Prosind é apenas a administradora do condomínio usado como ambiente inicial de desenvolvimento e validação. Não deve existir dependência estrutural, funcional ou comercial dela.

- Nenhum módulo essencial pode exigir a Prosind.
- Nenhum processo pode pressupor que o condomínio a utiliza.
- Nenhum campo, variável, rotina ou regra de negócio é específico da Prosind, salvo em um conector explicitamente identificado.
- Os dados vêm de fontes configuráveis.
- O sistema funciona com outra administradora, com administração própria ou com gestão direta pelo síndico.
- A integração com administradoras é modular e substituível.

Se um condomínio deixar a Prosind e contratar outra administradora, o Condo OS continua funcionando sem reconstrução. A Prosind pode ser uma integração opcional, como qualquer outro fornecedor.

## 3. Generalização de variáveis e regras de negócio

Generalizar é princípio permanente. O código não deve ser preenchido com exceções, nomes específicos, valores fixos ou regras derivadas de um único condomínio. Toda variável de contexto é parametrizável. Exemplos: nome, endereço e identificação do condomínio; blocos, unidades, apartamentos e vagas; administradora; síndico e conselho; fornecedores e prestadores; contatos e responsáveis; contas bancárias; categorias financeiras; contratos e vencimentos; frequências de manutenção; áreas comuns; regras de reservas; calendários e feriados; e-mails e canais de comunicação; horários e frequências de tarefas agendadas; políticas de notificação; convenção e regimento interno.

Essas informações pertencem a configurações, cadastros ou modelos de dados apropriados, não ao código.

**Regra de desenvolvimento.** Para toda nova funcionalidade, perguntar: *"Esta implementação funcionaria em outro condomínio, sem alterações no código?"* Se não, identificar a variável ou regra a generalizar antes de considerar a funcionalidade concluída. Não confundir generalização com excesso de abstração: a arquitetura é simples e proporcional às necessidades reais.

## 4. Independência de LLMs e inteligência artificial

O Condo OS não pode depender de um LLM para suas funções essenciais. A IA é camada complementar de inteligência, não o motor obrigatório. O sistema continua operando quando: Claude está indisponível; o limite de um modelo é atingido; a API de um provedor está fora do ar; o modelo é substituído; o custo de IA se torna proibitivo; o condomínio decide não usar IA.

### 4.1 O que funciona sem IA (determinístico, executado pelo próprio sistema)
Cadastro e atualização de informações; unidades e moradores; contratos; vencimentos; manutenção; pendências e tarefas; cálculos financeiros; rateios e conferências; agendamentos e recorrências; indicadores; alertas e notificações baseados em regras; histórico de alterações; permissões; relatórios estruturados; envio de mensagens previamente aprovadas; processamento de tarefas em fila. Nada disso exige interpretação de linguagem natural por LLM.

### 4.2 Onde a IA agrega valor
Leitura e interpretação de documentos; extração de contratos e atas; interpretação de e-mails e mensagens; resumo de acontecimentos; identificação de possíveis inconsistências; consulta conversacional aos dados; preparação de respostas e comunicações; análise qualitativa de despesas; identificação de tendências; sugestão de providências; preparação de relatórios gerenciais.

### 4.3 Independência de fornecedores de IA
Criar futuramente uma camada de abstração de provedores de IA. O sistema não fica acoplado ao Claude/Anthropic; deve ser possível usar, substituir ou combinar provedores, inclusive modelos locais. Funcionalidades de IA têm: interfaces padronizadas; tratamento de indisponibilidade; controle de custos e utilização; logs de execução; filas e retentativas; validação dos resultados; registro da origem das informações; possibilidade de revisão humana. **Nenhuma resposta de IA é tratada automaticamente como fato confirmado.**

## 5. Independência do Claude Code como ambiente de execução

Claude Code é ferramenta de desenvolvimento, e continuará sendo. O produto final não depende dele para funcionar. O sistema tem infraestrutura própria de execução: aplicação e interface; serviços de backend; agendador de tarefas; processamento em segundo plano; persistência; notificações; geração e distribuição de relatórios; monitoramento e logs.

As tarefas agendadas, o dashboard e o e-mail semanal de accomplishments já desenvolvidos são **funcionalidades do produto**, não capacidades exclusivas do ambiente Claude Code. O sistema as executa independentemente de uma sessão de desenvolvimento estar aberta.

## 6. Evolução da arquitetura e escalabilidade

Preservar a arquitetura atual enquanto for adequada; preparar evolução gradual. **Sem reescrita prematura.**

### 6.1 Separação de responsabilidades (progressiva)
1. Núcleo de domínio: regras de negócio e entidades condominiais.
2. Aplicação: casos de uso e fluxos operacionais.
3. Persistência: armazenamento e recuperação.
4. Integrações: administradoras, bancos, e-mail, WhatsApp e outros.
5. Inteligência: LLMs, extração documental, análises.
6. Agendamento: tarefas recorrentes e segundo plano.
7. Apresentação: dashboards, interfaces e relatórios.

Regras de negócio não dependem diretamente de interface, planilha ou provedor de IA.

### 6.2 Persistência
Google Sheets e Drive podem continuar durante a transição, mas não são a persistência definitiva. O produto se prepara para banco relacional, preferencialmente PostgreSQL, quando o crescimento justificar. A migração preserva identificadores, histórico, integridade referencial, relacionamentos, auditoria e isolamento entre condomínios. Evitar regras de negócio em fórmulas ou estruturas particulares de planilhas.

### 6.3 Multi-tenant
Vários condomínios em uma plataforma, cada um com seus cadastros, usuários e permissões, documentos, configurações, fornecedores, contratos, dados financeiros, tarefas, relatórios e histórico. O isolamento é obrigatório e **testado**. Nenhuma consulta, relatório, automação ou operação acessa dados de outro condomínio sem autorização explícita.

### 6.4 Integrações substituíveis
Interfaces de integração para: administradoras, bancos, e-mail, WhatsApp, armazenamento documental, assinatura eletrônica, provedores de IA. Trocar fornecedor não exige alterar o núcleo de domínio.

## 7. Evolução funcional do produto

Cobrir toda a operação condominial, de forma gradual e por prioridade.

- **Administração:** condomínios, blocos, unidades; proprietários e moradores; síndicos e conselheiros; prestadores e fornecedores; documentos e cadastros.
- **Financeiro:** receitas e despesas; contas a pagar e receber; rateios; orçamento; inadimplência; conciliação bancária; fundo de reserva; prestação de contas; análise financeira.
- **Operação:** manutenção preventiva e corretiva; ocorrências e chamados; inspeções; contratos; cotações; compras; obras e projetos; funcionários e prestadores.
- **Moradores:** portal; comunicados; solicitações; reservas de áreas comuns; consulta de documentos; acompanhamento de ocorrências; histórico de comunicações.
- **Governança:** assembleias; atas; deliberações; votações; decisões do conselho; acompanhamento de providências.
- **Inteligência gerencial:** dashboard executivo; relatórios periódicos; e-mail semanal de accomplishments; alertas de riscos; tendências; recomendações; assistente conversacional.

## 8. Preservar o diferencial

Gestão orientada a pendências; identificação de próximos passos; acompanhamento de responsáveis; histórico de acontecimentos; automações periódicas; dashboard de gestão; relatórios semanais de accomplishments; consulta contextualizada a documentos; preparação de comunicações; integração entre informações e providências.

O Condo OS não é só um sistema onde o usuário registra informações: **é um sistema que ajuda a garantir que as coisas aconteçam.**

## 9. Princípios permanentes de desenvolvimento

1. Generalização antes de especialização.
2. Independência de administradoras.
3. Independência de provedores de IA.
4. Independência do Claude Code em produção.
5. Regras de negócio determinísticas sempre que possível.
6. Separação entre domínio e integrações.
7. Multi-tenancy seguro.
8. Dados estruturados e portáveis.
9. Auditoria e rastreabilidade.
10. Automação resiliente.
11. Simplicidade arquitetural.
12. Testabilidade.
13. Segurança e privacidade desde o início.
14. Evolução incremental, sem reescritas desnecessárias.

Toda funcionalidade considera reutilização em diferentes condomínios. Nenhuma decisão é tomada exclusivamente para resolver uma particularidade do Green Village.

## 10. Diretrizes para o Claude Code

Antes de implementar uma funcionalidade:
1. Verificar se ela já existe.
2. Identificar se está generalizada ou presa a um condomínio.
3. Identificar dependências de Prosind, Google Sheets, Claude ou outros fornecedores.
4. Avaliar se depende desnecessariamente de um LLM.
5. Considerar como funcionaria em outro condomínio.
6. Considerar como funcionaria sem IA.
7. Considerar escalabilidade e segurança multi-tenant.
8. Verificar se a mudança preserva a compatibilidade com as instâncias existentes.

Dependência arquitetural inadequada encontrada é registrada como oportunidade de evolução (em `docs/roadmap-arquitetural.md`). Sem abstrações ou migrações por razões teóricas; mudanças incrementais, justificadas e testadas.

## 11. Orientação imediata (17/12/2026)

**Não** fazer: refatoração geral; migração de banco; substituição do Google Sheets; novos serviços ou infraestrutura sem necessidade; reescrita de módulos; alteração de funcionalidades em produção. Esta diretriz não autoriza modificar o comportamento atual do sistema.

Trabalho imediato: (A) registrar a diretriz no repositório; (B) atualizar o `CLAUDE.md`; (C) diagnosticar o código frente às diretrizes; (D) documento de diagnóstico; (E) roadmap incremental sem executá-lo; (F) identificar o que da produção ainda precisa entrar no produto generalizado (dashboard, automações agendadas, e-mail semanal, processamento de retornos).

## 12. Visão final

Um produto que qualquer condomínio brasileiro possa usar, independentemente da administradora; com vida própria, dados próprios, processos próprios e execução independente. A IA amplia as capacidades, mas não determina a existência. A tecnologia serve ao produto, e não o contrário.

**O Condo OS deve ser capaz de operar, crescer e evoluir independentemente de qualquer administradora, fornecedor de IA ou ferramenta específica de desenvolvimento.**
