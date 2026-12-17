"""Localiza, entre os e-mails recentes, o PDF que provavelmente é o relatório de inadimplência.

Não há nome nem layout padrão, então cada anexo recebe uma probabilidade (soma de pesos, depois sigmoide):
  1. metadados: palavras no nome do arquivo e no assunto, remetente = administradora, recência, tipo PDF;
  2. conteúdo: vocabulário e estrutura do texto do PDF (unidade, débito, parcela, vencimento, quantidade de valores e competências);
  3. prova real: o analisador conseguiu montar unidades, parcelas e valores com as contas fechando (+ peso forte).
Escolhe o de maior probabilidade acima do limite; se dois relatórios plausíveis diferem, vence o de data de referência mais nova.
Nada é gravado sem passar pelo analisador (que recusa o que não fecha). Sem LLM: o conteúdo do PDF nunca sai da máquina.
"""
from __future__ import annotations

import math
import re
import tempfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import inadimplencia

LIMITE_PROBABILIDADE = 0.7
MAX_MENSAGENS = 25
MAX_PDFS = 12
TAMANHO_MAXIMO = 8 * 1024 * 1024
VIES = -2.0  # sem nenhum sinal, a probabilidade é baixa

POSITIVAS_NOME = re.compile(r"inadimpl|d[ée]bito|devedor|em[_ -]?atraso|atrasad|cobran[cç]a|pend[êe]ncia|unidades", re.I)
NEGATIVAS_NOME = re.compile(r"balancete|presta[cç][aã]o|ata\b|boleto|nota[_ -]?fiscal|\bnf\b|contrato|comprovante|folha", re.I)
POSITIVAS_TEXTO = re.compile(r"d[ée]bito|inadimpl|devedor|em\s+atraso|em\s+aberto|vencid", re.I)
UNIDADE_TEXTO = re.compile(r"\b(?:unidade|apto?\.?|apartamento|casa|lote)\b", re.I)
ESTRUTURA_TEXTO = re.compile(r"parcela|vencimento|compet[êe]ncia|refer[êe]ncia", re.I)
NEGATIVAS_TEXTO = re.compile(r"balancete|receitas?\b|despesas?\b|saldo\s+anterior|fundo\s+de\s+reserva|demonstrativo\s+financeiro|c[oó]digo\s+de\s+barras", re.I)


@dataclass
class Candidato:
    id_msg: str
    nome: str
    id_anexo: str
    assunto: str = ""
    remetente: str = ""
    data: date | None = None
    mime: str = ""
    tamanho: int = 0
    pontos: float = VIES
    razoes: list[str] = field(default_factory=list)
    relatorio: inadimplencia.Relatorio | None = None

    @property
    def probabilidade(self) -> float:
        return 1 / (1 + math.exp(-self.pontos))

    def somar(self, valor: float, razao: str) -> None:
        self.pontos += valor
        self.razoes.append(f"{valor:+.1f} {razao}")


def pontuar_metadados(c: Candidato, dominio_administradora: str, hoje: date) -> None:
    if c.mime and "pdf" not in c.mime.lower() and not c.nome.lower().endswith(".pdf"):
        c.somar(-9, "não é PDF")
        return
    if POSITIVAS_NOME.search(c.nome):
        c.somar(2.0, "nome do arquivo lembra inadimplência")
    if NEGATIVAS_NOME.search(c.nome):
        c.somar(-2.5, "nome do arquivo lembra outro documento")
    if POSITIVAS_NOME.search(c.assunto):
        c.somar(1.0, "assunto lembra inadimplência")
    if NEGATIVAS_NOME.search(c.assunto):
        c.somar(-1.0, "assunto lembra outro documento")
    if dominio_administradora and dominio_administradora.lower() in c.remetente.lower():
        c.somar(1.5, "remetente é a administradora")
    if c.data and 0 <= (hoje - c.data).days <= 40:
        c.somar(0.5, "recente")


def pontuar_conteudo(c: Candidato, texto: str) -> None:
    sinais = len(POSITIVAS_TEXTO.findall(texto))
    if sinais:
        c.somar(min(2.0, 0.7 * sinais), "texto fala de débito/inadimplência")
    if UNIDADE_TEXTO.search(texto):
        c.somar(0.8, "texto fala de unidade")
    if ESTRUTURA_TEXTO.search(texto):
        c.somar(0.5, "texto tem parcela/vencimento/competência")
    fichas = inadimplencia._fichas(texto)
    valores = sum(1 for f in fichas if f.tipo == "valor")
    comps = sum(1 for f in fichas if f.tipo in ("comp", "data"))
    if valores >= 3 and comps >= 3:
        c.somar(1.0, f"estrutura de tabela ({valores} valores, {comps} datas/competências)")
    ruins = len(NEGATIVAS_TEXTO.findall(texto))
    if ruins:
        c.somar(-min(3.0, 1.0 * ruins), "texto fala de balancete/despesas")


def provar(c: Candidato, texto_ref: date | None, caminho: Path) -> None:
    try:
        c.relatorio = inadimplencia.analisar_pdf(caminho, texto_ref)
        c.somar(4.0, f"o analisador leu {len(c.relatorio.linhas)} unidade(s) com as contas fechando")
    except inadimplencia.ErroRelatorio:
        c.somar(-1.0, "o analisador não conseguiu ler como relatório de débitos")


def localizar(gmail, consulta: str, hoje: date, dominio_administradora: str = "", ja_registrado: date | None = None):
    """Devolve (escolhido|None, avisos, candidatos). `gmail` precisa de buscar(), mensagem() e baixar_anexo()."""
    avisos: list[str] = []
    candidatos: list[Candidato] = []
    for id_msg in gmail.buscar(consulta, MAX_MENSAGENS):
        m = gmail.mensagem(id_msg)
        for a in m["anexos"]:
            c = Candidato(id_msg, a["nome"], a["id_anexo"], m.get("assunto", ""), m.get("de", ""), m.get("data"),
                          a.get("mime", ""), a.get("tamanho", 0))
            pontuar_metadados(c, dominio_administradora, hoje)
            if c.pontos > -8 and (not c.tamanho or c.tamanho <= TAMANHO_MAXIMO):
                candidatos.append(c)
    candidatos.sort(key=lambda c: -c.pontos)
    for c in candidatos[:MAX_PDFS]:
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "anexo.pdf"
            arq.write_bytes(gmail.baixar_anexo(c.id_msg, c.id_anexo))
            try:
                for texto in inadimplencia.textos_do_pdf(arq):
                    pontuar_conteudo(c, texto)
                    break
            except inadimplencia.ErroRelatorio:
                c.somar(-3.0, "PDF sem texto")
                continue
            provar(c, c.data, arq)
    aceitos = [c for c in candidatos if c.relatorio and c.probabilidade >= LIMITE_PROBABILIDADE]
    if not aceitos:
        avisos.append("nenhum anexo recente parece ser o relatório de inadimplência" if candidatos
                      else "nenhum PDF recente na caixa de entrada")
        return None, avisos, candidatos
    aceitos.sort(key=lambda c: (c.relatorio.ref_data, c.probabilidade), reverse=True)
    escolhido = aceitos[0]
    if len({c.relatorio.ref_data for c in aceitos}) > 1:
        avisos.append("mais de um relatório plausível; usei o de data de referência mais recente")
    if ja_registrado and escolhido.relatorio.ref_data <= ja_registrado:
        avisos.append(f"o relatório mais recente ({escolhido.relatorio.ref_data:%d/%m/%Y}) já estava registrado")
        return None, avisos, candidatos
    return escolhido, avisos, candidatos
