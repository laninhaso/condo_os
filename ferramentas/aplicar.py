#!/usr/bin/env python3
"""Aplica o núcleo do Condomínio OS a um condomínio.

Uso:
  python3 ferramentas/aplicar.py variaveis
  python3 ferramentas/aplicar.py validar [condominio ...]
  python3 ferramentas/aplicar.py renderizar <condominio> [--rascunho] [--saida DIR]
  python3 ferramentas/aplicar.py comparar <condominio> <ref-git>
  python3 ferramentas/aplicar.py varrer

Modelos do núcleo (core/) usam:
  {{caminho.da.variavel}}                 valor da config (listas viram "a, b, c")
  {{#se caminho}} ... {{senao}} ... {{/se}}
  {{#cada caminho}} ... {{item}} / {{item.campo}} ... {{/cada}}
Variáveis "privado.*" vêm de condominios/<id>/privado.yaml (ignorado pelo Git).
"""
from __future__ import annotations

import argparse
import difflib
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))  # para usar condoos.seguranca sem instalar o pacote
CORE = RAIZ / "core"
CONDOMINIOS = Path(os.environ.get("CONDOOS_CONDOMINIOS", RAIZ / "condominios"))
NAO_RENDERIZAR = {"README.md", "variaveis.md"}  # documentação do próprio núcleo
EXT_TEXTO = {".md", ".csv", ".json", ".html", ".tpl", ".txt", ".yaml"}

from condoos.config import pasta_dados  # noqa: E402
from condoos.seguranca import ESTADOS, ErroEstado, caminho_sincronizado, exigir_producao, verificar_permissoes  # noqa: E402

MARCA_LOCAL = re.compile(r"^<!--\s*local:\s*([a-z0-9_]+)\s*-->[ \t]*$", re.M)
TOKEN = re.compile(r"\{\{\s*([#/]?)\s*([^{}]*?)\s*\}\}")
CHAVE_SECRETA = re.compile(r"(senha|password|passwd|token|secret|segredo|api[_-]?key|cpf)", re.I)

PADROES_PROIBIDOS = {
    "CPF": re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
    "CNPJ": re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),
    "telefone": re.compile(r"\(?\b\d{2}\)?[\s.-]?9?\d{4}-\d{4}\b"),
    "e-mail": re.compile(r"[A-Za-z0-9._%+-]+@(?!exemplo\.com\b|example\.com\b|anthropic\.com\b)[A-Za-z0-9.-]+\.[a-z]{2,}"),
    "id do Google": re.compile(r"(?<![A-Za-z0-9_-])(?=[A-Za-z0-9_-]{28,}(?![A-Za-z0-9_-]))(?=[^ ]*\d)(?=[^ ]*[a-z])(?=[^ ]*[A-Z])[A-Za-z0-9_-]{28,}"),
    "tarefa agendada": re.compile(r"\btrig_[A-Za-z0-9]{10,}"),
    "artefato": re.compile(r"claude\.ai/artifact/[A-Za-z0-9]+"),
    "senha": re.compile(r"(?i)\bsenha\s*[:=]\s*\S+"),
    "chave privada": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "token OAuth do Google": re.compile(r"\b(ya29\.[A-Za-z0-9_-]{20,}|1//[A-Za-z0-9_-]{30,}|GOCSPX-[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{30,})"),
    "token de bot do Telegram": re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),
    "token do GitHub": re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    "chave de API": re.compile(r"\b(sk-[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16})\b"),
}

# nomes de arquivo que nunca entram no Git (dado, segredo ou áudio)
ARQUIVOS_PROIBIDOS = re.compile(
    r"(^|/)(\.env(\..*)?|privado\.yaml|CLAUDE\.atual\.md|credentials?\.json|client_secret.*\.json|token\.json|"
    r".*\.(db|sqlite3?|db-wal|db-shm|ogg|oga|opus|m4a|mp3|wav|pem|p12|key))$")
ARQUIVOS_PERMITIDOS = re.compile(r"(^|/)\.env\.(exemplo|example)$")


class ErroModelo(Exception):
    pass


# --------------------------------------------------------------------------- config

def carregar_yaml(caminho: Path) -> dict:
    if not caminho.exists():
        return {}
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    if not isinstance(dados, dict):
        raise ErroModelo(f"{caminho}: o arquivo precisa ser um mapa YAML")
    return dados


def carregar_condominio(cid: str, usar_exemplo_privado: bool = False) -> dict:
    pasta = CONDOMINIOS / cid
    if not (pasta / "config.yaml").exists():
        raise ErroModelo(f"condomínio '{cid}' não encontrado em {pasta}")
    cfg = carregar_yaml(pasta / "config.yaml")
    priv = carregar_yaml(pasta / "privado.yaml")
    if not priv and usar_exemplo_privado:
        priv = carregar_yaml(pasta / "privado.exemplo.yaml")
    cfg["privado"] = priv
    return cfg


def listar_condominios() -> list[str]:
    return sorted(p.name for p in CONDOMINIOS.iterdir() if (p / "config.yaml").exists())


def buscar(ctx: list[dict], caminho: str):
    """Procura o caminho pontilhado do escopo mais interno para o mais externo."""
    partes = caminho.split(".")
    for escopo in reversed(ctx):
        atual, achou = escopo, True
        for p in partes:
            if isinstance(atual, dict) and p in atual:
                atual = atual[p]
            else:
                achou = False
                break
        if achou:
            return True, atual
    return False, None


def vazio(valor) -> bool:
    return valor is None or valor == "" or valor == [] or valor == {}


def formatar(valor) -> str:
    if isinstance(valor, bool):
        return "sim" if valor else "não"
    if isinstance(valor, list):
        return ", ".join(formatar(v) for v in valor)
    if isinstance(valor, dict):
        raise ErroModelo("mapa usado como texto")
    return str(valor)


# --------------------------------------------------------------------------- modelo

def analisar(texto: str):
    """Transforma o texto em árvore: str | ("var", nome) | ("se"/"cada", nome, filhos, senao)."""
    raiz: list = []
    pilha = [("raiz", None, raiz, None)]
    pos = 0
    for m in TOKEN.finditer(texto):
        alvo = pilha[-1][2]
        if m.start() > pos:
            alvo.append(texto[pos:m.start()])
        pos = m.end()
        marca, conteudo = m.group(1), m.group(2)
        if marca == "#":
            tipo, _, nome = conteudo.partition(" ")
            if tipo not in ("se", "cada") or not nome.strip():
                raise ErroModelo(f"bloco inválido: {m.group(0)}")
            no = [tipo, nome.strip(), [], None]
            alvo.append(no)
            pilha.append((tipo, nome.strip(), no[2], no))
        elif marca == "/":
            if len(pilha) == 1 or pilha[-1][0] != conteudo.strip():
                raise ErroModelo(f"fechamento sem abertura: {m.group(0)}")
            pilha.pop()
        elif conteudo == "senao":
            if pilha[-1][0] != "se":
                raise ErroModelo("{{senao}} fora de {{#se}}")
            no = pilha[-1][3]
            no[3] = []
            pilha[-1] = ("se", no[1], no[3], no)
        else:
            alvo.append(("var", conteudo))
    if len(pilha) > 1:
        raise ErroModelo(f"bloco não fechado: {pilha[-1][0]} {pilha[-1][1]}")
    raiz.append(texto[pos:])
    return raiz


def variaveis_usadas(texto: str) -> set[str]:
    usadas: set[str] = set()

    def visitar(nos, locais):
        for no in nos:
            if isinstance(no, str):
                continue
            if no[0] == "var":
                nome = no[1]
                if nome.split(".")[0] not in locais:
                    usadas.add(nome)
            else:
                usadas.add(no[1])
                novos = locais | ({"item"} if no[0] == "cada" else set())
                visitar(no[2], novos)
                if no[0] == "se" and no[3]:
                    visitar(no[3], locais)

    visitar(analisar(texto), set())
    return usadas


def renderizar_texto(texto: str, cfg: dict, faltas: list[str], rascunho: bool) -> str:
    def rend(nos, ctx):
        saida = []
        for no in nos:
            if isinstance(no, str):
                saida.append(no)
            elif no[0] == "var":
                achou, valor = buscar(ctx, no[1])
                if not achou or vazio(valor):
                    faltas.append(no[1])
                    saida.append(f"— (preencher {no[1]})" if rascunho else f"{{{{{no[1]}}}}}")
                else:
                    saida.append(formatar(valor))
            elif no[0] == "se":
                achou, valor = buscar(ctx, no[1])
                if not achou:
                    faltas.append(no[1])
                if achou and not vazio(valor) and valor is not False:
                    saida.append(rend(no[2], ctx))
                elif no[3] is not None:
                    saida.append(rend(no[3], ctx))
            else:  # cada
                achou, valor = buscar(ctx, no[1])
                if not achou:
                    faltas.append(no[1])
                    continue
                for item in valor or []:
                    saida.append(rend(no[2], ctx + [{"item": item}]))
        return "".join(saida)

    return rend(analisar(texto), [cfg])


def ler_locais(cid: str) -> dict[str, str]:
    """Blocos `<!-- local: chave -->` de condominios/<id>/regras-locais.md (texto bruto, com variáveis)."""
    arq = CONDOMINIOS / cid / "regras-locais.md"
    if not arq.exists():
        return {}
    partes = MARCA_LOCAL.split(arq.read_text(encoding="utf-8"))
    blocos: dict[str, str] = {}
    for i in range(1, len(partes), 2):
        if partes[i] in blocos:
            raise ErroModelo(f"{arq}: bloco local '{partes[i]}' repetido")
        blocos[partes[i]] = partes[i + 1].strip("\n")
    return blocos


def chaves_local_usadas(base: Path | None = None) -> set[str]:
    """Chaves `local.<chave>` que o núcleo espera."""
    return {v.split(".", 1)[1] for v in todas_variaveis_core(base or CORE) if v.startswith("local.")}


def locais_renderizados(cid: str, cfg: dict, faltas: list[str], rascunho: bool, base: Path | None = None) -> dict[str, str]:
    """Todas as chaves que o núcleo usa (vazias se o condomínio não define) com o texto local já renderizado."""
    brutos = ler_locais(cid)
    saida = {k: "" for k in chaves_local_usadas(base)}
    for k, texto in brutos.items():
        saida[k] = renderizar_texto(texto, cfg, faltas, rascunho)
    return saida


def arquivos_core(base: Path = CORE):
    for p in sorted(base.rglob("*")):
        if p.is_file() and p.relative_to(base).as_posix() not in NAO_RENDERIZAR:
            yield p


def renderizar(cid: str, destino: Path | None = None, rascunho: bool = False,
               base: Path = CORE, cfg: dict | None = None) -> dict[str, list[str]]:
    cfg = dict(cfg if cfg is not None else carregar_condominio(cid))
    destino = destino or RAIZ / "saida" / cid
    faltas_por_arquivo: dict[str, list[str]] = {}
    faltas_local: list[str] = []
    cfg["local"] = locais_renderizados(cid, cfg, faltas_local, rascunho, base)
    if faltas_local:
        faltas_por_arquivo[f"condominios/{cid}/regras-locais.md"] = sorted(set(faltas_local))
    for p in arquivos_core(base):
        rel = p.relative_to(base)
        alvo = destino / (rel.with_suffix("") if p.suffix == ".tpl" else rel)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        if p.suffix in EXT_TEXTO:
            faltas: list[str] = []
            alvo.write_text(renderizar_texto(p.read_text(encoding="utf-8"), cfg, faltas, rascunho), encoding="utf-8")
            if faltas:
                faltas_por_arquivo[rel.as_posix()] = sorted(set(faltas))
        else:
            alvo.write_bytes(p.read_bytes())
    return faltas_por_arquivo


def renderizar_memoria(cid: str, rascunho: bool = False, cfg: dict | None = None) -> tuple[str, list[str]]:
    """Só a memória (`memoria/CLAUDE.md`) do condomínio: devolve (texto, variáveis que faltaram)."""
    cfg = dict(cfg if cfg is not None else carregar_condominio(cid))
    faltas: list[str] = []
    cfg["local"] = locais_renderizados(cid, cfg, faltas, rascunho)
    modelo = (CORE / "memoria" / "CLAUDE.md.tpl").read_text(encoding="utf-8")
    return renderizar_texto(modelo, cfg, faltas, rascunho), sorted(set(faltas))


# --------------------------------------------------------------------------- validação

def todas_variaveis_core(base: Path = CORE) -> dict[str, set[str]]:
    usos: dict[str, set[str]] = {}
    for p in arquivos_core(base):
        if p.suffix in EXT_TEXTO:
            for v in variaveis_usadas(p.read_text(encoding="utf-8")):
                usos.setdefault(v, set()).add(p.relative_to(base).as_posix())
    return usos


def chaves(d, prefixo=""):
    for k, v in (d or {}).items():
        caminho = f"{prefixo}{k}"
        if isinstance(v, dict) and v:
            yield from chaves(v, caminho + ".")
        else:
            yield caminho, v


def textos(d):
    if isinstance(d, dict):
        for v in d.values():
            yield from textos(v)
    elif isinstance(d, list):
        for v in d:
            yield from textos(v)
    elif isinstance(d, str):
        yield d


def validar_condominio(cid: str) -> list[str]:
    erros: list[str] = []
    pasta = CONDOMINIOS / cid
    cfg = carregar_yaml(pasta / "config.yaml")
    exemplo = carregar_yaml(pasta / "privado.exemplo.yaml")
    privado = carregar_yaml(pasta / "privado.yaml")
    versao = (RAIZ / "VERSION").read_text().strip()

    if cfg.get("condominio", {}).get("id") != cid:
        erros.append(f"{cid}: condominio.id precisa ser '{cid}'")
    aplicada = str(cfg.get("aplicacao", {}).get("versao_core", ""))
    if not aplicada:
        erros.append(f"{cid}: falta aplicacao.versao_core")
    elif aplicada != versao:
        erros.append(f"{cid}: aplicacao.versao_core = {aplicada}, núcleo = {versao} (ver apply.md)")
    situacao = cfg.get("aplicacao", {}).get("situacao")
    if situacao not in ESTADOS:
        erros.append(f"{cid}: aplicacao.situacao = {situacao!r}; precisa ser um de {', '.join(ESTADOS)}")
    for frouxo in verificar_permissoes(pasta, pasta_dados(cid)):
        erros.append(f"{cid}: {frouxo}")
    if "privado" in cfg:
        erros.append(f"{cid}: 'privado' não pode estar em config.yaml; use privado.yaml")
    if not (pasta / "privado.exemplo.yaml").exists():
        erros.append(f"{cid}: falta privado.exemplo.yaml (lista das chaves privadas, sem valores)")

    # segredos e dados pessoais: nunca em config.yaml; em privado só referências
    for origem, dados in (("config.yaml", cfg), ("privado.yaml", privado), ("privado.exemplo.yaml", exemplo)):
        for k, v in chaves(dados):
            if CHAVE_SECRETA.search(k.split(".")[-1]) and not vazio(v) and not k.endswith("_env"):
                erros.append(f"{cid}/{origem}: '{k}' parece segredo; guarde só o NOME da variável do .env (chave terminando em _env)")
    for nome, padrao in PADROES_PROIBIDOS.items():
        for t in textos(cfg):
            if padrao.search(t):
                erros.append(f"{cid}/config.yaml: {nome} encontrado ('{t[:60]}'); dados assim vão para privado.yaml")
                break

    if privado:
        faltando = {k for k, _ in chaves(exemplo)} - {k for k, _ in chaves(privado)}
        for k in sorted(faltando):
            erros.append(f"{cid}/privado.yaml: falta a chave {k} (ver privado.exemplo.yaml)")

    # toda variável do núcleo precisa existir na config (privado.* pelo exemplo)
    contexto = dict(cfg)
    contexto["privado"] = exemplo
    usadas_local = chaves_local_usadas()
    contexto["local"] = {k: "" for k in usadas_local}
    locais = ler_locais(cid)
    for k in sorted(set(locais) - usadas_local):
        erros.append(f"{cid}/regras-locais.md: bloco '{k}' não é usado pelo núcleo (core/memoria/CLAUDE.md.tpl)")
    for k, texto in sorted(locais.items()):
        for var in sorted(variaveis_usadas(texto)):
            achou, _ = buscar([contexto], var)
            if not achou:
                erros.append(f"{cid}/regras-locais.md ({k}): variável '{var}' não definida")
    for var, onde in sorted(todas_variaveis_core().items()):
        achou, _ = buscar([contexto], var)
        if not achou:
            erros.append(f"{cid}: variável '{var}' não definida (usada em {', '.join(sorted(onde))})")
    return erros


def validar_documentacao() -> list[str]:
    doc = (CORE / "variaveis.md").read_text(encoding="utf-8")
    documentadas = set(re.findall(r"`([a-z_][a-z0-9_.]*)`", doc))
    erros = []
    for var in sorted(todas_variaveis_core()):
        if var not in documentadas and not any(var.startswith(d + ".") for d in documentadas):
            erros.append(f"core/variaveis.md: variável '{var}' não documentada")
    return erros


def termos_exclusivos() -> list[str]:
    termos = []
    for cid in listar_condominios():
        pasta = CONDOMINIOS / cid
        cfg = carregar_yaml(pasta / "config.yaml")
        termos += cfg.get("seguranca", {}).get("termos_exclusivos", []) or []
        termos += [t for t in textos(carregar_yaml(pasta / "privado.yaml")) if len(t) >= 4]
    return sorted(set(termos))


def arquivos_versionados() -> list[Path]:
    try:
        saida = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=RAIZ,
                               capture_output=True, text=True, check=True).stdout
        return [RAIZ / nome for nome in saida.splitlines() if (RAIZ / nome).is_file()]
    except (subprocess.CalledProcessError, FileNotFoundError):
        return [p for p in RAIZ.rglob("*") if p.is_file() and ".git" not in p.parts]


def varrer() -> list[str]:
    problemas = []
    termos = termos_exclusivos()
    for p in arquivos_versionados():
        rel = p.relative_to(RAIZ).as_posix()
        if ARQUIVOS_PROIBIDOS.search(rel) and not ARQUIVOS_PERMITIDOS.search(rel):
            problemas.append(f"{rel}: arquivo de dado/segredo não pode entrar no Git (veja .gitignore)")
            continue
        if p.suffix not in EXT_TEXTO | {".py", ".sh", ""} or rel.startswith("saida/"):
            continue
        texto = p.read_text(encoding="utf-8", errors="ignore")
        for nome, padrao in PADROES_PROIBIDOS.items():
            for m in padrao.finditer(texto):
                linha = texto.count("\n", 0, m.start()) + 1
                problemas.append(f"{rel}:{linha}: {nome}: {m.group(0)[:40]}")
        if rel.startswith("core/"):
            for t in termos:
                if t.lower() in texto.lower():
                    problemas.append(f"{rel}: termo exclusivo de condomínio no núcleo: '{t}'")
    return problemas


# --------------------------------------------------------------------------- prontidão

PLACEHOLDER = re.compile(r"preencher|EXEMPLO|\bTODO\b|xxx", re.I)
FORMATO_ID = re.compile(r"^[A-Za-z0-9_-]{20,}$")


def prontidao(cid: str) -> list[str]:
    """O que impede a instância de operar de verdade. Vazio = pronta. É mais exigente que `validar`:
    `validar` diz que a configuração é coerente; `prontidao` diz que os dados reais estão lá."""
    problemas: list[str] = []
    pasta = CONDOMINIOS / cid
    modelo = cid.startswith("_")  # molde sintético: usa os valores do privado.exemplo.yaml
    cfg = carregar_condominio(cid, usar_exemplo_privado=modelo)
    priv = cfg["privado"]
    exemplo = carregar_yaml(pasta / "privado.exemplo.yaml")
    if cfg.get("aplicacao", {}).get("situacao") not in ESTADOS:
        problemas.append(f"aplicacao.situacao precisa ser um de {', '.join(ESTADOS)}")
    if not priv:
        return problemas + ["privado.yaml não existe (copie privado.exemplo.yaml e preencha)"]
    atuais = dict(chaves(priv))
    for k, _ in chaves(exemplo):
        if k not in atuais:
            problemas.append(f"privado.yaml: falta a chave {k}")
    for k, v in atuais.items():
        if vazio(v):
            problemas.append(f"privado.yaml: '{k}' está em branco")
        elif not modelo and isinstance(v, str) and PLACEHOLDER.search(v):
            problemas.append(f"privado.yaml: '{k}' ainda tem valor de exemplo ('{v[:30]}')")
        elif not vazio(v) and isinstance(v, str):
            ultimo = k.split(".")[-1]
            if ultimo.endswith("_id") and k.split(".")[0] in ("drive", "planilhas") and not modelo and not FORMATO_ID.match(v):
                problemas.append(f"privado.yaml: '{k}' não parece um id do Google")
            if ultimo.endswith("email") and "@" not in v:
                problemas.append(f"privado.yaml: '{k}' não parece um e-mail")
    _, faltas = renderizar_memoria(cid, rascunho=False, cfg=cfg)
    for f in faltas:
        problemas.append(f"memória: variável sem valor: {f}")
    if not modelo:
        problemas += verificar_permissoes(pasta, pasta_dados(cid))
        achou = caminho_sincronizado(pasta_dados(cid))
        if achou:
            problemas.append(f"pasta de dados {pasta_dados(cid)} está em pasta sincronizada ('{achou}'); "
                             f"defina CONDOOS_DATA para um caminho fora da nuvem")
    versao = (RAIZ / "VERSION").read_text().strip()
    if str(cfg.get("aplicacao", {}).get("versao_core", "")) != versao:
        problemas.append(f"aplicacao.versao_core diferente do núcleo ({versao})")
    return problemas


# --------------------------------------------------------------------------- comparar

def comparar(cid: str, ref: str) -> str:
    cfg = carregar_condominio(cid, usar_exemplo_privado=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        arq = subprocess.run(["git", "archive", ref, "core"], cwd=RAIZ, capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(arq)) as tar:
            # o arquivo vem de `git archive` do nosso próprio repositório; o filtro "data" existe a partir do 3.11.4
            if hasattr(tarfile, "data_filter"):
                tar.extractall(tmp / "antigo", filter="data")
            else:
                tar.extractall(tmp / "antigo")
        renderizar(cid, tmp / "r_antigo", rascunho=True, base=tmp / "antigo" / "core", cfg=cfg)
        renderizar(cid, tmp / "r_novo", rascunho=True, cfg=cfg)
        partes = []
        nomes = sorted({p.relative_to(d).as_posix() for d in (tmp / "r_antigo", tmp / "r_novo")
                        for p in d.rglob("*") if p.is_file()})
        for n in nomes:
            a, b = tmp / "r_antigo" / n, tmp / "r_novo" / n
            la = a.read_text(encoding="utf-8", errors="ignore").splitlines(True) if a.exists() else []
            lb = b.read_text(encoding="utf-8", errors="ignore").splitlines(True) if b.exists() else []
            partes += difflib.unified_diff(la, lb, f"{ref}/{n}", f"atual/{n}")
        return "".join(partes)


# --------------------------------------------------------------------------- CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("variaveis")
    v = sub.add_parser("validar")
    v.add_argument("condominios", nargs="*")
    r = sub.add_parser("renderizar")
    r.add_argument("condominio")
    r.add_argument("--rascunho", action="store_true", help="variável vazia vira '— (preencher …)'")
    r.add_argument("--saida", type=Path)
    r.add_argument("--producao", action="store_true", help="exige instância em 'producao' e prontidão ok")
    c = sub.add_parser("comparar")
    c.add_argument("condominio")
    c.add_argument("ref")
    sub.add_parser("varrer")
    pr = sub.add_parser("prontidao", help="a instância está pronta para operar de verdade?")
    pr.add_argument("condominio")
    a = ap.parse_args(argv)

    try:
        if a.cmd == "variaveis":
            for var, onde in sorted(todas_variaveis_core().items()):
                print(f"{var}\t{', '.join(sorted(onde))}")
            return 0
        if a.cmd == "validar":
            erros = validar_documentacao()
            for cid in a.condominios or listar_condominios():
                erros += validar_condominio(cid)
            erros += varrer()
            for e in erros:
                print("ERRO", e)
            print("ok" if not erros else f"{len(erros)} problema(s)")
            return 1 if erros else 0
        if a.cmd == "prontidao":
            probs = prontidao(a.condominio)
            for p in probs:
                print("PENDENTE", p)
            print("pronto" if not probs else f"{len(probs)} pendência(s)")
            return 1 if probs else 0
        if a.cmd == "renderizar":
            if a.producao:
                exigir_producao(carregar_condominio(a.condominio).get("aplicacao", {}).get("situacao", ""), "renderizar --producao")
                probs = prontidao(a.condominio)
                if probs:
                    raise ErroModelo("instância sem prontidão: " + "; ".join(probs[:3]))
            destino = a.saida or RAIZ / "saida" / a.condominio
            faltas = renderizar(a.condominio, destino, a.rascunho)
            for arq, vs in faltas.items():
                print(f"{'LACUNA' if a.rascunho else 'FALTA'} {arq}: {', '.join(vs)}")
            print(f"renderizado em {destino}")
            return 1 if faltas and not a.rascunho else 0
        if a.cmd == "comparar":
            print(comparar(a.condominio, a.ref) or "sem diferenças")
            return 0
        if a.cmd == "varrer":
            probs = varrer()
            for p in probs:
                print("ERRO", p)
            print("ok" if not probs else f"{len(probs)} problema(s)")
            return 1 if probs else 0
    except (ErroModelo, ErroEstado) as e:
        print("ERRO", e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
