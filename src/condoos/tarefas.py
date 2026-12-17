"""Jobs da fase 1: vencimentos, inadimplência (PDF no Gmail) e e-mail semanal.

Ordem de registro = ordem de dependência (o e-mail lê o que os outros gravaram), e é a ordem em que a recuperação os roda.
"""
from __future__ import annotations

import re
from datetime import timedelta

from . import administradora, email_semanal, inadimplencia, limpeza, localizador, vencimentos
from .gmail import Gmail
from .jobs import Contexto, chave_mes, chave_semana, job


def criar_gmail(ctx: Contexto) -> Gmail:
    """Ponto único de criação do cliente (os testes substituem por um falso)."""
    return Gmail(ctx.config.id)


@job("vencimentos", agenda=lambda cfg: f"CRON_TZ={cfg.calendario.fuso} 0 6 * * *")
def job_vencimentos(ctx: Contexto) -> dict:
    return vencimentos.atualizar(ctx.repo, ctx.config, ctx.agora.date(), ctx.origem)


@job("inadimplencia", agenda=lambda cfg: f"CRON_TZ={cfg.calendario.fuso} 30 6 * * *")
def job_inadimplencia(ctx: Contexto) -> dict:
    """Acha o relatório entre os anexos recentes por probabilidade (ver localizador.py). Sem credencial: avisa e segue."""
    gmail = criar_gmail(ctx)
    if not gmail.configurado:
        ctx.avisos.append("Gmail não configurado: inadimplência não atualizada")
        return {"lido": False}
    adm = (ctx.config.model_extra or {}).get("administradora", {})
    busca = adm.get("busca_gmail", "")
    desde = (ctx.agora.date() - timedelta(days=45)).strftime("%Y/%m/%d")
    dominio = re.sub(r"^from:", "", busca.split()[0]) if busca.startswith("from:") else ""
    ja, _ = inadimplencia.ultimo_relatorio(ctx.repo)
    escolhido, avisos, candidatos = localizador.localizar(gmail, f"{busca} has:attachment filename:pdf after:{desde}".strip(),
                                                          ctx.agora.date(), dominio, ja)
    ctx.avisos.extend(avisos)
    resumo = {"lido": False, "candidatos": [{"arquivo": c.nome, "probabilidade": round(c.probabilidade, 2)} for c in candidatos[:5]]}
    if escolhido is None:
        return resumo
    resumo.update(lido=True, escolhido=escolhido.nome, probabilidade=round(escolhido.probabilidade, 2), motivos=escolhido.razoes,
                  **inadimplencia.registrar(ctx.repo, ctx.config, escolhido.relatorio, ctx.origem))
    return resumo


def destinatario(cfg) -> str:
    return (cfg.privado.get("conta") or {}).get("email_condominio", "")


@job("email-semanal", agenda=lambda cfg: cfg.email_semanal.cron, chave=chave_semana)
def job_email_semanal(ctx: Contexto) -> dict:
    """Mesma montagem em qualquer estado. Só em `producao` a mensagem sai pelo Gmail; nos outros fica em data/<id>/saida/."""
    para = destinatario(ctx.config)
    if not para:
        raise ValueError("privado.yaml sem conta.email_condominio (destinatário do e-mail semanal)")
    msg = email_semanal.montar(ctx.repo, ctx.config, ctx.agora.date(), [para], de=para)
    nome = f"email-semanal-{ctx.chave}"
    if ctx.config.estado == "producao":
        id_msg = criar_gmail(ctx).enviar(msg)
        return {"destino": "gmail", "mensagem": id_msg, "assunto": msg.assunto}
    arq = email_semanal.gravar_arquivo(ctx.config, msg, nome)
    return {"destino": "arquivo", "arquivo": str(arq), "assunto": msg.assunto}


def _agenda_limpeza(cfg):
    if not cfg.modulos.get("limpeza"):
        return None
    return ((cfg.model_extra or {}).get("compras", {}) or {}).get("limpeza", {}).get("cron")


@job("limpeza-pedido", agenda=_agenda_limpeza, chave=chave_mes, pronto=limpeza.janela_aberta)
def job_limpeza_pedido(ctx: Contexto) -> dict:
    """Primeiro dia útil a partir do dia configurado. Em `producao`: e-mail aos fornecedores com e-mail e resumo ao condomínio
    (sem repetir o que já está na caixa de enviados); nos outros estados, tudo vira arquivo em data/<id>/saida/."""
    cfg = ctx.config
    conta = destinatario(cfg)
    if not conta:
        raise ValueError("privado.yaml sem conta.email_condominio")
    hoje = ctx.agora.date()
    pedido = limpeza.montar(ctx.repo, cfg, hoje)
    atraso = (hoje - pedido.data_pedido).days
    if atraso > 3:
        ctx.avisos.append(f"pedido atrasado {atraso} dias (previsto para {pedido.data_pedido:%d/%m})")
    ctx.avisos.extend(pedido.avisos)
    resumo = {"mes": pedido.mes_ref, "data_prevista": pedido.data_pedido.isoformat(), "fornecedores": len(pedido.fornecedores)}
    por_email = [f["email"] for f in pedido.fornecedores if f["email"]]
    if cfg.estado != "producao":
        msg = limpeza.mensagem_resumo(cfg, pedido, conta, por_email)
        arq = email_semanal.gravar_arquivo(cfg, msg, f"limpeza-{hoje.year}-{hoje.month:02d}")
        return {**resumo, "destino": "arquivo", "arquivo": str(arq), "enviaria_por_email": len(por_email)}
    gmail = criar_gmail(ctx)
    enviados = []
    for email in por_email:
        assunto = limpeza.assunto_fornecedor(cfg, pedido)
        if gmail.buscar(f'in:sent to:{email} subject:"{assunto}"', 1):
            enviados.append(email)  # já saiu (execução anterior interrompida): não repete
            continue
        gmail.enviar(limpeza.mensagem_fornecedor(cfg, pedido, email, conta))
        enviados.append(email)
    resumo_msg = limpeza.mensagem_resumo(cfg, pedido, conta, enviados)
    if not gmail.buscar(f'in:sent to:{conta} subject:"{limpeza.assunto_resumo(pedido)}"', 1):
        gmail.enviar(resumo_msg)
    return {**resumo, "destino": "gmail", "enviados_por_email": len(enviados)}


def criar_pagina(ctx: Contexto):
    """Ponto único de criação do navegador (os testes substituem por uma página falsa)."""
    return administradora.PaginaPlaywright()


def _agenda_balancete(cfg):
    if not cfg.modulos.get("balancete"):
        return None
    return administradora.portal_config(cfg).get("cron")


@job("balancete", agenda=_agenda_balancete, chave=chave_mes)
def job_balancete(ctx: Contexto) -> dict:
    """Baixa o balancete do mês anterior no portal da administradora. Se o PDF já está na pasta (baixado à mão, plano B), não faz nada.
    Em `rascunho` nunca abre o portal."""
    anterior = ctx.agendado_para.replace(day=1) - timedelta(days=1)
    competencia = f"{anterior.year}-{anterior.month:02d}"
    ja = administradora.arquivo_do_mes(ctx.config.id, competencia)
    if ja.exists():
        return {"competencia": competencia, "baixado": False, "motivo": "arquivo já existe"}
    if ctx.config.estado == "rascunho":
        ctx.avisos.append("rascunho: portal da administradora não é acessado")
        return {"competencia": competencia, "baixado": False}
    pagina = criar_pagina(ctx)
    try:
        arq = administradora.baixar_balancete(ctx.config, competencia, pagina)
    finally:
        if hasattr(pagina, "fechar"):
            pagina.fechar()
    return {"competencia": competencia, "baixado": True, "arquivo": arq.name}
