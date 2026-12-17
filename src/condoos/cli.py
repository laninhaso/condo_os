"""Linha de comando: `python -m condoos <comando> <id-do-condominio>` (com PYTHONPATH=src)."""
from __future__ import annotations

import argparse
import getpass
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy import func, select

from . import cofre, conciliacao, email_semanal, gmail, inadimplencia, inferencia, limpeza, llm, onboarding, propostas, relatos, tarefas  # noqa: F401 (tarefas registra os jobs)
from . import config as cfgmod
from . import db, jobs, modelos, painel, seguranca, vitrine
from .importador import importar
from .repositorio import Repositorio


def _agora(txt: str | None, cfg):
    return datetime.fromisoformat(txt).replace(tzinfo=cfg.fuso) if txt else datetime.now(cfg.fuso)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="condoos", description="Condomínio OS: motor determinístico")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nome, ajuda in (("migrar", "cria/atualiza o banco do condomínio"), ("jobs", "lista os jobs e o que está vencido"),
                        ("status", "tabelas e últimas execuções")):
        sub.add_parser(nome, help=ajuda).add_argument("condominio")
    sub.add_parser("prontidao", help="a instância está pronta para operar de verdade?").add_argument("condominio")
    sub.add_parser("corrigir-permissoes", help="deixa privado.yaml, .env e a pasta de dados só para o dono").add_argument("condominio")
    p = sub.add_parser("promover", help="avança o estado: rascunho -> sombra -> producao (exige prontidão)")
    p.add_argument("condominio")
    p.add_argument("--para", choices=seguranca.ESTADOS[1:], help="padrão: o próximo estado")
    p = sub.add_parser("inadimplencia", help="lê o PDF 'Unidades em débito' e grava as parcelas acima do limite")
    p.add_argument("condominio")
    p.add_argument("pdf", type=Path)
    p.add_argument("--ref", help="data de referência AAAA-MM-DD, se o PDF não trouxer")
    p.add_argument("--diagnostico", action="store_true", help="mostra o que foi entendido (só unidade, data e valor) e não grava")
    p = sub.add_parser("email-semanal", help="monta o e-mail da semana (arquivo em data/<id>/saida; --para envia um teste)")
    p.add_argument("condominio")
    p.add_argument("--agora", help="AAAA-MM-DDTHH:MM no fuso do condomínio")
    p.add_argument("--para", help="envia de verdade para este endereço, com prefixo [TESTE]")
    p = sub.add_parser("vitrine", help="monta a vitrine da gestão (o que foi feito) em data/<id>/saida; não envia")
    p.add_argument("condominio")
    p.add_argument("--agora", help="AAAA-MM-DDTHH:MM no fuso do condomínio")
    p.add_argument("--financeiro", type=Path, help="JSON com mes, receitas, despesas, fundo_valor, fundo_data, dividas_antigas, dividas_recentes, nota")
    p.add_argument("--voce-sabia", type=Path, help="JSON com texto e fonte (curadoria humana ou do LLM); sem ele o cartão sai")
    p.add_argument("--painel-url", default="", help="link do painel (fica fora do Git)")
    p.add_argument("--desde", help="AAAA-MM-DD: início da contagem da barra de pendências")
    p = sub.add_parser("painel-semana", help="monta o JSON v4 da semana do painel (curadoria por regras) e o CSV para a planilha semanal")
    p.add_argument("condominio")
    p.add_argument("--agora", help="AAAA-MM-DDTHH:MM no fuso do condomínio")
    p.add_argument("--conta-email", default="", help="conta Google que abre os botões de e-mail")
    p.add_argument("--validar", type=Path, help="só confere um JSON já pronto (feito por pessoa ou LLM)")
    p = sub.add_parser("limpeza", help="mostra o dia do pedido de limpeza e grava o pré-visualizar em data/<id>/saida (não envia)")
    p.add_argument("condominio")
    p.add_argument("--agora", help="AAAA-MM-DDTHH:MM no fuso do condomínio")
    p = sub.add_parser("telegram", help="escuta o bot do Telegram: coleta relatos, transcreve áudios (Whisper local) e aplica")
    p.add_argument("condominio")
    p.add_argument("--uma-vez", action="store_true", help="faz uma passada e sai (sem ficar escutando)")
    p.add_argument("--sem-voz", action="store_true", help="não transcreve áudios (ficam na fila)")
    sub.add_parser("propostas", help="lista as propostas abertas (sugestões que esperam aprovação)").add_argument("condominio")
    p = sub.add_parser("decidir", help="aprova ou rejeita uma proposta (só a aprovada age)")
    p.add_argument("condominio")
    p.add_argument("numero", type=int)
    p.add_argument("decisao", choices=["aprovar", "rejeitar"])
    p = sub.add_parser("sugerir", help="usa o LLM para propor pendências concluídas a partir dos relatos (só gera propostas)")
    p.add_argument("condominio")
    p = sub.add_parser("avaliar-llm", help="mede o acerto do LLM configurado no conjunto de avaliação")
    p.add_argument("condominio")
    p.add_argument("--casos", type=Path, default=cfgmod.RAIZ / "tests" / "fixtures" / "avaliacao_pendencias.json")
    p = sub.add_parser("conciliar", help="confere o extrato do banco (OFX/CSV) contra o relatório da administradora (CSV)")
    p.add_argument("condominio")
    p.add_argument("extrato", type=Path)
    p.add_argument("razao", type=Path)
    p.add_argument("--tolerancia", type=int, default=3, help="dias de diferença aceitos entre as datas (padrão 3)")
    p = sub.add_parser("gmail-autorizar", help="obtém o refresh token do Gmail e guarda no cofre")
    p.add_argument("condominio")
    sub.add_parser("gmail-operador", help="guarda no cofre o app OAuth do operador (uma vez, vale para todos os condomínios)").add_argument("condominio", nargs="?")
    sub.add_parser("gmail-convite", help="gera o link e a mensagem para a síndica autorizar o Gmail").add_argument("condominio")
    p = sub.add_parser("gmail-concluir", help="conclui a autorização com o endereço que a síndica devolveu")
    p.add_argument("condominio")
    p.add_argument("endereco", nargs="?", help="endereço colado (se omitido, é pedido sem eco)")
    p = sub.add_parser("cofre", help="guarda um segredo no Keychain (o valor é pedido sem eco)")
    p.add_argument("condominio")
    p.add_argument("nome")
    p = sub.add_parser("importar", help="importa CSVs das planilhas (idempotente)")
    p.add_argument("condominio")
    p.add_argument("pasta", type=Path)
    p = sub.add_parser("executar", help="roda o que venceu (recupera execuções perdidas)")
    p.add_argument("condominio")
    p.add_argument("--agora", help="AAAA-MM-DDTHH:MM no fuso do condomínio (testes)")
    p.add_argument("--job")
    p.add_argument("--forcar", action="store_true", help="repete mesmo se já houve execução ok")
    a = ap.parse_args(argv)

    try:
        if a.cmd == "gmail-operador":
            onboarding.guardar_app_operador(input("client_id do app OAuth: ").strip(), getpass.getpass("client_secret (sem eco): ").strip())
            print("app OAuth do operador guardado no cofre")
            return 0
        cfg = cfgmod.carregar(a.condominio)
        if a.cmd == "gmail-convite":
            link, msg = onboarding.criar_convite(cfg)
            print("--- mensagem para a síndica (copie tudo) ---\n" + msg + "\n---\nDepois, rode: condoos gmail-concluir " + cfg.id)
            return 0
        if a.cmd == "gmail-concluir":
            colado = a.endereco or getpass.getpass("endereço devolvido pela síndica (sem eco): ")
            print("conectado:", onboarding.concluir_convite(cfg, colado))
            return 0
        if a.cmd == "gmail-autorizar":
            return _autorizar_gmail(cfg)
        if a.cmd in ("prontidao", "corrigir-permissoes", "promover", "cofre"):
            return _comando_seguranca(a, cfg)
        _alertar_pasta_sincronizada(cfg)
        if a.cmd == "migrar":
            db.migrar(cfg.id)
            print(f"banco pronto em {db.caminho_banco(cfg.id)}")
            return 0
        db.migrar(cfg.id)  # idempotente: garante o esquema atual antes de qualquer outro comando
        repo = Repositorio(cfg.id)
        try:
            return _comando(a, cfg, repo)
        finally:
            repo.fechar()
    except (FileNotFoundError, ValueError, KeyError, gmail.ErroGmail) as e:  # ErroRelatorio e ErroEstado são ValueError
        print("ERRO", e, file=sys.stderr)
        return 2


def _escutar_telegram(a, cfg, repo) -> int:
    from datetime import datetime as _dt

    from . import telegram as tg
    from . import transcricao
    api = tg.Telegram(cfg.id)
    if not api.configurado:
        raise ValueError("telegram_token não está no cofre: rode `condoos cofre " + cfg.id + " telegram_token`")
    if not relatos.autorizados(cfg):
        raise ValueError("privado.yaml sem telegram.autorizados (ids numéricos de quem pode falar com o bot)")
    voz = None if a.sem_voz else transcricao.padrao(cfg)
    ia = llm.criar_backend(cfg)
    while True:
        r = relatos.passar(repo, cfg, api, voz, _dt.now(cfg.fuso), espera=0 if a.uma_vez else 30, llm=ia)
        print(f"novos={r.novos} ignorados={r.ignorados} transcritos={r.transcritos} aplicados={r.aplicados}", flush=True)
        for av in r.avisos:
            print("AVISO", av, file=sys.stderr)
        if a.uma_vez:
            return 0


def _alertar_pasta_sincronizada(cfg) -> None:
    achou = seguranca.caminho_sincronizado(cfgmod.pasta_dados(cfg.id))
    if achou:
        msg = (f"a pasta de dados {cfgmod.pasta_dados(cfg.id)} está dentro de uma pasta sincronizada ('{achou}'); "
               f"defina CONDOOS_DATA para um caminho fora da nuvem")
        if cfg.estado == "producao":
            raise ValueError("recusado em produção: " + msg)
        print("AVISO", msg, file=sys.stderr)


def _autorizar_gmail(cfg) -> int:
    """Autorização no navegador do próprio usuário; o código volta por um servidor local (127.0.0.1)."""
    import http.server
    import urllib.parse
    import webbrowser
    client_id = input("client_id do app OAuth (Google Cloud): ").strip()
    client_secret = getpass.getpass("client_secret (sem eco): ").strip()
    porta, achado = 8765, {}

    class Receptor(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            achado.update(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query))
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write("Pode fechar esta aba e voltar ao terminal.".encode())

        def log_message(self, *_):
            pass
    redirect = f"http://127.0.0.1:{porta}/"
    url = gmail.url_autorizacao(client_id, redirect)
    print("Abra este endereço e autorize com a conta do condomínio:\n", url)
    webbrowser.open(url)
    with http.server.HTTPServer(("127.0.0.1", porta), Receptor) as srv:
        srv.handle_request()
    if "code" not in achado:
        print("ERRO autorização cancelada ou sem código", file=sys.stderr)
        return 2
    token = gmail.trocar_codigo(cfg.id, client_id, client_secret, achado["code"][0], redirect)
    for nome, valor in (("gmail_client_id", client_id), ("gmail_client_secret", client_secret), ("gmail_refresh_token", token)):
        cofre.guardar(cfg.id, nome, valor)
    print("credenciais guardadas no Keychain")
    return 0


def _comando_seguranca(a, cfg) -> int:
    ap = seguranca.carregar_aplicar()
    pasta = cfgmod.pasta_condominios() / cfg.id
    if a.cmd == "prontidao":
        probs = ap.prontidao(cfg.id)
        for x in probs:
            print("PENDENTE", x)
        print("pronto" if not probs else f"{len(probs)} pendência(s)")
        return 1 if probs else 0
    if a.cmd == "corrigir-permissoes":
        feitos = seguranca.corrigir_permissoes(pasta, cfgmod.pasta_dados(cfg.id))
        for p in feitos:
            print("corrigido", p)
        print(f"{len(feitos)} caminho(s) corrigido(s)")
        return 0
    if a.cmd == "cofre":
        cofre.guardar(cfg.id, a.nome, getpass.getpass(f"valor de '{a.nome}' (sem eco): "))
        print("guardado no Keychain")
        return 0
    # promover
    atual = cfg.estado
    destino = a.para or (seguranca.ESTADOS[seguranca.ESTADOS.index(atual) + 1] if atual != "producao" else None)
    if destino is None or seguranca.ESTADOS.index(destino) <= seguranca.ESTADOS.index(atual):
        print(f"nada a promover: a instância já está em '{atual}'")
        return 1
    probs = ap.prontidao(cfg.id)
    if probs:
        for x in probs:
            print("PENDENTE", x)
        print(f"não promovida: {len(probs)} pendência(s) em 'prontidao'")
        return 1
    arq = pasta / "config.yaml"
    texto = arq.read_text(encoding="utf-8")
    novo, n = re.subn(r'(?m)^(  situacao:\s*).*$', rf'\g<1>"{destino}"', texto, count=1)
    if n != 1:
        raise ValueError(f"{arq}: não achei 'aplicacao.situacao' para alterar")
    arq.write_text(novo, encoding="utf-8")
    print(f"{cfg.id}: {atual} -> {destino}")
    return 0


def _comando(a, cfg, repo) -> int:
    if a.cmd == "importar":
        print(json.dumps(importar(repo, a.pasta), ensure_ascii=False, indent=2))
    elif a.cmd == "inadimplencia":
        ref = datetime.fromisoformat(a.ref).date() if a.ref else None
        if a.diagnostico:
            for texto in inadimplencia.textos_do_pdf(a.pdf):
                print(inadimplencia.diagnosticar(texto, ref), "\n---")
            return 0
        rel = inadimplencia.analisar_pdf(a.pdf, ref)
        print(json.dumps(inadimplencia.registrar(repo, cfg, rel, "cli"), ensure_ascii=False, indent=2))
    elif a.cmd == "email-semanal":
        agora = _agora(a.agora, cfg)
        para = a.para or tarefas.destinatario(cfg)
        msg = email_semanal.montar(repo, cfg, agora.date(), [para] if para else [], de=tarefas.destinatario(cfg),
                                   prefixo="[TESTE] " if a.para else "")
        print("arquivo:", email_semanal.gravar_arquivo(cfg, msg, f"email-semanal-{agora:%Y-%m-%d}"))
        if a.para:
            print("enviado, id", gmail.Gmail(cfg.id).enviar(msg))
    elif a.cmd == "vitrine":
        agora = _agora(a.agora, cfg)
        fin = vitrine.Financeiro.model_validate_json(a.financeiro.read_text(encoding="utf-8")) if a.financeiro else None
        vs = vitrine.VoceSabia.model_validate_json(a.voce_sabia.read_text(encoding="utf-8")) if a.voce_sabia else None
        desde = datetime.fromisoformat(a.desde).date() if a.desde else None
        dados = vitrine.montar_dados(repo, cfg, agora.date(), fin, vs, a.painel_url, desde)
        pasta = cfgmod.pasta_dados(cfg.id) / "saida"
        pasta.mkdir(parents=True, exist_ok=True)
        base = pasta / f"vitrine-{agora:%Y-%m-%d}"
        base.with_suffix(".html").write_text(vitrine.html(dados, cfg), encoding="utf-8")
        base.with_suffix(".txt").write_text(vitrine.texto(dados), encoding="utf-8")
        base.with_suffix(".json").write_text(dados.model_dump_json(indent=1), encoding="utf-8")
        print("arquivos:", base.with_suffix(".html"), base.with_suffix(".txt"), base.with_suffix(".json"))
    elif a.cmd == "painel-semana":
        if a.validar:
            sem = painel.validar(a.validar.read_text(encoding="utf-8"))
            print(f"ok: {len(sem.acoes)} ação(ões), {len(sem.itens)} item(ns), {len(sem.msgs)} mensagem(ns)")
            return 0
        agora = _agora(a.agora, cfg)
        texto_json = painel.para_json(painel.montar_semana(repo, cfg, agora.date(), a.conta_email))
        pasta = cfgmod.pasta_dados(cfg.id) / "saida"
        pasta.mkdir(parents=True, exist_ok=True)
        base = pasta / f"painel-semana-{agora:%Y-%m-%d}"
        base.with_suffix(".json").write_text(texto_json, encoding="utf-8")
        base.with_suffix(".csv").write_text(painel.para_csv(texto_json), encoding="utf-8")
        print("arquivos:", base.with_suffix(".json"), base.with_suffix(".csv"))
    elif a.cmd == "limpeza":
        agora = _agora(a.agora, cfg)
        pedido = limpeza.montar(repo, cfg, agora.date())
        conta = tarefas.destinatario(cfg)
        arq = email_semanal.gravar_arquivo(cfg, limpeza.mensagem_resumo(cfg, pedido, conta, []), f"limpeza-{agora:%Y-%m}")
        print(f"pedido de {pedido.mes_ref} previsto para {pedido.data_pedido:%d/%m/%Y}; {len(pedido.fornecedores)} fornecedor(es); arquivo: {arq}")
        for av in pedido.avisos:
            print("AVISO", av)
    elif a.cmd == "conciliar":
        banco, saldo = conciliacao.ler_arquivo(a.extrato)
        razao, _ = conciliacao.ler_arquivo(a.razao)
        texto = conciliacao.relatorio(conciliacao.conciliar(banco, razao, a.tolerancia, saldo))
        print(texto)
        pasta = cfgmod.pasta_dados(cfg.id) / "saida"
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / f"conciliacao-{_agora(None, cfg):%Y-%m-%d}.txt").write_text(texto, encoding="utf-8")
        return 0 if "NÃO FECHA" not in texto else 1
    elif a.cmd == "propostas":
        for p in propostas.abertas(repo):
            print(f"P{p.id} [{p.tipo}] {p.titulo} (risco {p.risco}, retorno {p.retorno}, origem {p.origem})")
    elif a.cmd == "decidir":
        print(propostas.decidir(repo, a.numero, a.decisao == "aprovar", "cli", _agora(None, cfg)))
    elif a.cmd in ("sugerir", "avaliar-llm"):
        backend = llm.criar_backend(cfg)
        if backend is None:
            raise ValueError("llm desligado: defina llm.backend, llm.modelo (e llm.url) na config")
        if a.cmd == "sugerir":
            print(json.dumps(inferencia.sugerir_concluidas(repo, cfg, backend, _agora(None, cfg)), ensure_ascii=False, indent=2))
        else:
            print(json.dumps(inferencia.avaliar(backend, json.loads(a.casos.read_text(encoding="utf-8"))), ensure_ascii=False, indent=2))
    elif a.cmd == "telegram":
        return _escutar_telegram(a, cfg, repo)
    elif a.cmd == "jobs":
        vencidos = {(j.nome, j.chave(d)) for j, d in jobs.devidos(repo, cfg, _agora(None, cfg))}
        for j in jobs.REGISTRO.values():
            print(f"{j.nome}\t{j.agenda(cfg) if j.agenda else '(sem agenda)'}\t"
                  f"{sum(1 for n, _ in vencidos if n == j.nome)} vencido(s)")
    elif a.cmd == "executar":
        agora = _agora(a.agora, cfg)
        if a.forcar and a.job:
            print(a.job, jobs.executar(repo, cfg, jobs.REGISTRO[a.job], agora, agora, forcar=True))
        else:
            for nome, chave, res in jobs.rodar_devidos(repo, cfg, agora, so=a.job):
                print(nome, chave, res)
    elif a.cmd == "status":
        with repo.leitura() as s:
            for tabela in (modelos.Pendencia, modelos.ManutencaoItem, modelos.Contrato, modelos.Fornecedor):
                print(f"{tabela.__tablename__}: {s.scalar(select(func.count()).select_from(tabela))}")
            for r in s.execute(select(modelos.JobRun).order_by(modelos.JobRun.id.desc()).limit(10)).scalars():
                print(f"{r.iniciado_em:%Y-%m-%d %H:%M} {r.job} {r.chave} {r.status} (tentativa {r.tentativas})")
                if r.resumo:
                    print(f"    {r.resumo}")
                if r.erro:
                    print(f"    ERRO: {r.erro.strip().splitlines()[-1]}")
    return 0
