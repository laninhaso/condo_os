"""Esquema do banco. Espelha os modelos de core/planilhas/*.md (colunas e dono de cada coluna).

Regra herdada das planilhas: nunca apagar linha. Não existe método de exclusão na camada de escrita;
o que sai de uso muda de status.
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, Index, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Pendencia(Base):
    """pendencias.md: M#, C#, L#, O#, E#."""
    __tablename__ = "pendencias"
    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(16), unique=True)
    processo: Mapped[str] = mapped_column(String(40))
    assunto: Mapped[str] = mapped_column(Text)
    situacao_atual: Mapped[str | None] = mapped_column(Text)
    proxima_acao: Mapped[str | None] = mapped_column(Text)
    contato: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="Aberto")  # Aberto | Em espera | Resolvido
    aberto_em: Mapped[date | None] = mapped_column(Date)
    atualizado_em: Mapped[date | None] = mapped_column(Date)
    historico: Mapped[str | None] = mapped_column(Text)  # "; dd/mm/aaaa: o que mudou (fonte: …)"


class ManutencaoItem(Base):
    """manutencao-controle: o que precisa de manutenção e quando."""
    __tablename__ = "manutencao_itens"
    id: Mapped[int] = mapped_column(primary_key=True)
    grupo: Mapped[str] = mapped_column(String(80))
    item: Mapped[str] = mapped_column(String(160))
    proxima_data: Mapped[date | None] = mapped_column(Date)
    situacao: Mapped[str | None] = mapped_column(String(40))
    ultima_execucao: Mapped[date | None] = mapped_column(Date)
    periodicidade_meses: Mapped[int | None]
    prestador: Mapped[str | None] = mapped_column(String(160))
    telefone: Mapped[str | None] = mapped_column(String(40))
    email_prestador: Mapped[str | None] = mapped_column(String(160))
    avisar_dias: Mapped[int | None]
    observacoes: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("grupo", "item"),)


class ManutencaoHistorico(Base):
    """manutencao-historico: serviços feitos e garantias das peças trocadas."""
    __tablename__ = "manutencao_historico"
    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[date | None] = mapped_column(Date)
    grupo: Mapped[str] = mapped_column(String(80))
    item: Mapped[str] = mapped_column(String(160))
    servico: Mapped[str] = mapped_column(Text)
    prestador: Mapped[str | None] = mapped_column(String(160))
    valor: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    situacao: Mapped[str | None] = mapped_column(String(40))
    garantia_nf: Mapped[str | None] = mapped_column(Text)
    obs: Mapped[str | None] = mapped_column(Text)
    garantia_ate: Mapped[date | None] = mapped_column(Date)
    __table_args__ = (UniqueConstraint("data", "grupo", "item", "servico"),)


class Contrato(Base):
    """contratos.md: A–I do gestor, J–P do sistema."""
    __tablename__ = "contratos"
    id: Mapped[int] = mapped_column(primary_key=True)
    o_que: Mapped[str] = mapped_column(String(160))
    prestador: Mapped[str] = mapped_column(String(160))
    valor: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    vencimento: Mapped[date | None] = mapped_column(Date)
    inicio: Mapped[date | None] = mapped_column(Date)
    renova_sozinho: Mapped[str | None] = mapped_column(String(20))
    aviso_previo: Mapped[str | None] = mapped_column(String(80))
    aviso_previo_dias: Mapped[int | None]
    contato: Mapped[str | None] = mapped_column(Text)
    observacao: Mapped[str | None] = mapped_column(Text)
    situacao: Mapped[str | None] = mapped_column(String(80))
    data_limite_aviso: Mapped[date | None] = mapped_column(Date)
    reajuste: Mapped[str | None] = mapped_column(Text)
    email_prestador: Mapped[str | None] = mapped_column(String(160))
    mercado: Mapped[str | None] = mapped_column(Text)
    pontos_atencao: Mapped[str | None] = mapped_column(Text)
    ultima_revisao: Mapped[date | None] = mapped_column(Date)
    __table_args__ = (UniqueConstraint("o_que", "prestador"),)


class Fornecedor(Base):
    """Fornecedores (material de limpeza, cotações)."""
    __tablename__ = "fornecedores"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(160), unique=True)
    telefone: Mapped[str | None] = mapped_column(String(40))
    email: Mapped[str | None] = mapped_column(String(160))
    categoria: Mapped[str | None] = mapped_column(String(60))
    preferencia: Mapped[str | None] = mapped_column(String(40))
    pagamento: Mapped[str | None] = mapped_column(String(80))
    observacao: Mapped[str | None] = mapped_column(Text)


class ItemLimpeza(Base):
    """Aba "Lista" da planilha de material de limpeza: uma linha por item ("2 galões de desinfetante")."""
    __tablename__ = "itens_limpeza"
    id: Mapped[int] = mapped_column(primary_key=True)
    descricao: Mapped[str] = mapped_column(String(200), unique=True)


class Cotacao(Base):
    __tablename__ = "cotacoes"
    id: Mapped[int] = mapped_column(primary_key=True)
    servico: Mapped[str] = mapped_column(String(160))
    empresa: Mapped[str] = mapped_column(String(160))
    valor: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    detalhes: Mapped[str | None] = mapped_column(Text)
    pedida_em: Mapped[date | None] = mapped_column(Date)
    respondida_em: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30), default="Pedida")
    __table_args__ = (UniqueConstraint("servico", "empresa"),)


class Inadimplencia(Base):
    """Parcelas em atraso acima do limite (`financeiro.inadimplencia_dias`), vindas do relatório da administradora.

    Só unidade, competência e valor: nunca nome de morador (LGPD). Uma linha por (unidade, competência, relatório).
    """
    __tablename__ = "inadimplencia"
    id: Mapped[int] = mapped_column(primary_key=True)
    unidade: Mapped[str] = mapped_column(String(20))
    competencia: Mapped[str] = mapped_column(String(7))  # AAAA-MM
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    ref_data: Mapped[date] = mapped_column(Date)  # data de referência do relatório
    vencimento: Mapped[date] = mapped_column(Date)
    dias_atraso: Mapped[int]
    __table_args__ = (UniqueConstraint("unidade", "competencia", "ref_data"),)


class Relato(Base):
    """Relatos da síndica (Telegram, fase 3). A tabela já existe para a fase 3 não precisar migrar a fundação."""
    __tablename__ = "relatos"
    id: Mapped[int] = mapped_column(primary_key=True)
    recebido_em: Mapped[datetime] = mapped_column(DateTime)
    canal: Mapped[str] = mapped_column(String(20))
    autor_ref: Mapped[str] = mapped_column(String(80))  # id do usuário no canal, nunca nome
    texto: Mapped[str | None] = mapped_column(Text)
    audio_ref: Mapped[str | None] = mapped_column(Text)
    processado: Mapped[bool] = mapped_column(default=False)
    update_id: Mapped[int | None] = mapped_column()  # id da atualização no canal: é o que impede registrar duas vezes
    erro: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("canal", "update_id"),)


class Proposta(Base):
    """Algo que o sistema (ou o LLM) sugere e que só vale depois de aprovado por uma pessoa. Sem aprovação, nada muda."""
    __tablename__ = "propostas"
    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(String(30))  # pendencia-concluida | regra | job | esquema
    titulo: Mapped[str] = mapped_column(String(200))
    alvo: Mapped[str | None] = mapped_column(String(40))  # ex.: código da pendência
    detalhes: Mapped[str | None] = mapped_column(Text)  # JSON: motivo, confiança, relato de origem, autor
    risco: Mapped[str] = mapped_column(String(10), default="baixo")    # baixo | medio | alto
    retorno: Mapped[str] = mapped_column(String(10), default="medio")  # baixo | medio | alto
    origem: Mapped[str] = mapped_column(String(10), default="llm")     # llm | humano
    estado: Mapped[str] = mapped_column(String(12), default="aberta")  # aberta | aprovada | rejeitada | aplicada
    criada_em: Mapped[datetime] = mapped_column(DateTime)
    decidida_em: Mapped[datetime | None] = mapped_column(DateTime)
    decidida_por: Mapped[str | None] = mapped_column(String(80))


class JobRun(Base):
    """Cada execução de job. (job, chave) é único: é isso que torna o job idempotente."""
    __tablename__ = "job_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    job: Mapped[str] = mapped_column(String(80))
    chave: Mapped[str] = mapped_column(String(120))  # ex.: semana ISO, data, mês
    status: Mapped[str] = mapped_column(String(20))  # executando | ok | erro
    tentativas: Mapped[int] = mapped_column(default=1)
    iniciado_em: Mapped[datetime] = mapped_column(DateTime)
    terminado_em: Mapped[datetime | None] = mapped_column(DateTime)
    resumo: Mapped[str | None] = mapped_column(Text)  # JSON: o que o job fez
    erro: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("job", "chave"),)


class Auditoria(Base):
    """Toda escrita da camada única deixa uma linha aqui: quem (origem), o quê, quando."""
    __tablename__ = "auditoria"
    id: Mapped[int] = mapped_column(primary_key=True)
    quando: Mapped[datetime] = mapped_column(DateTime)
    origem: Mapped[str] = mapped_column(String(80))  # job:<nome> | importacao | telegram | cli
    tabela: Mapped[str] = mapped_column(String(60))
    registro: Mapped[str] = mapped_column(String(160))
    acao: Mapped[str] = mapped_column(String(20))  # criou | alterou
    detalhes: Mapped[str | None] = mapped_column(Text)  # JSON campo → [antes, depois]
    __table_args__ = (Index("ix_auditoria_tabela_registro", "tabela", "registro"),)
