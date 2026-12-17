#!/usr/bin/env python3
"""Confere se a memória gerada (core + regras locais) não perde nenhuma regra da memória de produção.

Uso:
  python3 scripts/check_fidelidade.py [condominio]        (padrão: green-village)
  python3 scripts/check_fidelidade.py green-village -v    (lista também o que foi coberto)

Entradas, todas por condomínio:
  condominios/<id>/CLAUDE.atual.md          memória de produção copiada do Drive (ignorada pelo Git: tem nomes e ids)
  condominios/<id>/privado.yaml             valores reais (ignorado pelo Git)
  condominios/<id>/fidelidade-excecoes.yaml o que é histórico/obsoleto e por isso NÃO precisa estar no gerado

Como compara: cada regra do atual (marcador "- ", "> ", linha de tabela ou parágrafo) vira um conjunto de
palavras-chave e é procurada na MESMA seção (pelo número) do gerado.
  - tokens críticos (com dígito: datas, valores, ids, códigos; siglas; nomes próprios no meio da frase): todos precisam aparecer;
  - demais palavras (5+ letras): pelo menos 90%.
Falha (código 1) se faltar regra que não esteja numa exceção. Também falha se: a renderização tiver lacuna,
o gerado citar arquivo do repositório (a tarefa na nuvem não tem acesso a ele) ou uma exceção não casar mais
com o atual (exceção velha). Código 2: faltam arquivos de entrada.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ferramentas"))
import aplicar  # noqa: E402

LIMIAR_PALAVRAS = 0.90
REFERENCIAS_AO_REPOSITORIO = re.compile(
    r"\b(core/|condominios/|ferramentas/|scripts/|apply\.md|README\.md|CHANGELOG\.md|privado\.yaml|config\.yaml|regras-locais)")


# --------------------------------------------------------------------------- texto

def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def secoes(texto: str) -> dict[str, list[str]]:
    """{'0': regras do cabeçalho, '1': regras da seção 1, ...}; cada regra é um texto único."""
    saida: dict[str, list[str]] = {"0": []}
    atual = "0"
    for linha in texto.splitlines():
        m = re.match(r"^##\s+(\d+)\.", linha)
        if m:
            atual = m.group(1)
            saida.setdefault(atual, [])
            continue
        if not linha.strip() or linha.startswith("# ") or re.match(r"^\|[\s:|-]+\|$", linha.strip()):
            continue
        if linha[0] in " \t" and saida[atual]:  # continuação da regra anterior
            saida[atual][-1] += " " + linha.strip()
            continue
        if len(linha.split()) <= 3 and not linha.startswith(("-", ">", "|")):  # rótulo ("Estrutura", "Visual")
            continue
        saida[atual].append(re.sub(r"^(- |> )", "", linha.strip()))
    return saida


def criticos(regra: str) -> set[str]:
    """Tokens que não podem faltar: com dígito, siglas e nomes próprios fora do início da frase."""
    toks: set[str] = set()
    for t in re.findall(r"[^\s\"“”()\[\]]*\d[^\s\"“”()\[\]]*", regra):
        t = norm(t).strip(".,;:!?…")
        if t:
            toks.add(t)
    for t in re.findall(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}\b", regra):
        if not re.fullmatch(r"[IVX]+", t):
            toks.add(norm(t))
    for frase in re.split(r"(?<=[.!?:;])\s+|\s[–—]\s|\s/\s", regra):
        palavras = frase.split()
        for p in palavras[1:]:
            limpa = p.strip("\"“”().,;:!?…↗")
            if re.fullmatch(r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]{3,}", limpa):
                toks.add(norm(limpa))
    return toks


def palavras(regra: str, excluir: set[str]) -> set[str]:
    ps = set(re.findall(r"[a-z]{5,}", norm(regra)))
    return {p for p in ps if p not in excluir}


def cobre(regra: str, texto_gerado: str, palavras_geradas: set[str]) -> tuple[bool, list[str]]:
    """Devolve (coberta, o que faltou)."""
    faltam = []
    crit = criticos(regra)
    for t in sorted(crit):
        if t not in texto_gerado:
            faltam.append(t)
    crit_palavras = {p for c in crit for p in re.findall(r"[a-z]{5,}", c)}
    ps = palavras(regra, crit_palavras)
    sem = sorted(p for p in ps if p not in palavras_geradas)
    if ps and (len(ps) - len(sem)) / len(ps) < LIMIAR_PALAVRAS:
        faltam += sem
    return not faltam, faltam


# --------------------------------------------------------------------------- exceções

def carregar_excecoes(caminho: Path) -> dict:
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8")) if caminho.exists() else {}
    dados = dados or {}
    dados.setdefault("regras", [])
    dados.setdefault("trechos", [])
    return dados


def resolver_variaveis(exc: dict, cfg: dict) -> dict:
    """Troca {{privado.*}} e outras variáveis nos textos das exceções (nome de pessoa não fica no arquivo versionado)."""
    def r(t: str) -> str:
        return aplicar.renderizar_texto(t, cfg, [], False) if "{{" in t else t
    return {"regras": [{**e, "inicio": r(e["inicio"])} for e in exc["regras"]],
            "trechos": [{**e, "trecho": r(e["trecho"])} for e in exc["trechos"]]}


def aplicar_excecoes(atual: dict[str, list[str]], exc: dict) -> tuple[dict[str, list[str]], list[str]]:
    """Tira do atual o que está marcado como obsoleto. Devolve (atual filtrado, exceções que não casaram)."""
    sobras: list[str] = []
    filtrado = {k: list(v) for k, v in atual.items()}
    for e in exc["trechos"]:
        sec, trecho = str(e["secao"]), e["trecho"]
        achou = False
        for i, regra in enumerate(filtrado.get(sec, [])):
            if trecho in regra:
                filtrado[sec][i] = regra.replace(trecho, "").strip()
                achou = True
                break
        if not achou:
            sobras.append(f"trecho da seção {sec} não existe mais no atual: {trecho[:70]!r}")
    for e in exc["regras"]:
        sec, ini = str(e["secao"]), norm(e["inicio"])
        casou = [i for i, r in enumerate(filtrado.get(sec, [])) if norm(r).startswith(ini)]
        if not casou:
            sobras.append(f"regra da seção {sec} não existe mais no atual: {e['inicio'][:70]!r}")
        for i in casou:
            filtrado[sec][i] = ""
    return filtrado, sobras


# --------------------------------------------------------------------------- verificação

def verificar(atual_txt: str, gerado_txt: str, exc: dict, verbose: bool = False) -> tuple[list[str], list[str]]:
    """Devolve (problemas, linhas de relatório)."""
    problemas: list[str] = []
    relatorio: list[str] = []
    atual, sobras = aplicar_excecoes(secoes(atual_txt), exc)
    problemas += [f"EXCEÇÃO VELHA: {s}" for s in sobras]
    gerado = secoes(gerado_txt)
    for sec in sorted(atual, key=int):
        regras = [r for r in atual[sec] if r.strip()]
        base = norm(" ".join(gerado.get(sec, [])))
        pal = set(re.findall(r"[a-z]{5,}", base))
        ok = 0
        for r in regras:
            coberta, faltam = cobre(r, base, pal)
            if coberta:
                ok += 1
                if verbose:
                    relatorio.append(f"  ok   [{sec}] {r[:90]}")
            else:
                problemas.append(f"FALTA seção {sec}: \"{r[:110]}{'…' if len(r) > 110 else ''}\" → sem: {', '.join(faltam[:12])}")
        relatorio.append(f"seção {sec:>2}: {ok}/{len(regras)} regras cobertas")
    return problemas, relatorio


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("condominio", nargs="?", default="green-village")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    pasta = aplicar.CONDOMINIOS / a.condominio
    atual_arq, priv_arq = pasta / "CLAUDE.atual.md", pasta / "privado.yaml"
    for arq in (atual_arq, priv_arq):
        if not arq.exists():
            print(f"ERRO falta {arq.relative_to(RAIZ)} (arquivo local, fora do Git); sem ele não há como conferir")
            return 2
    gerado, faltas = aplicar.renderizar_memoria(a.condominio)
    problemas = [f"LACUNA na renderização: {v}" for v in faltas]
    for m in REFERENCIAS_AO_REPOSITORIO.finditer(gerado):
        linha = gerado.count("\n", 0, m.start()) + 1
        problemas.append(f"AUTOSSUFICIÊNCIA linha {linha}: o gerado cita '{m.group(0)}' (a tarefa na nuvem não lê o repositório)")
    if "— (preencher" in gerado or "{{" in gerado:
        problemas.append("o gerado ainda tem marcador de lacuna")
    if not gerado.rstrip().endswith("FIM DO CLAUDE.md"):
        problemas.append("o gerado não termina no marcador de fim")
    exc = resolver_variaveis(carregar_excecoes(pasta / "fidelidade-excecoes.yaml"), aplicar.carregar_condominio(a.condominio))
    probs, rel = verificar(atual_arq.read_text(encoding="utf-8"), gerado, exc, a.verbose)
    problemas += probs
    print(f"atual: {atual_arq.stat().st_size} bytes · gerado: {len(gerado.encode('utf-8'))} bytes · "
          f"exceções: {len(exc['regras'])} regra(s) e {len(exc['trechos'])} trecho(s)")
    print("\n".join(rel))
    for p in problemas:
        print("ERRO", p)
    print("ok: nenhuma regra ativa se perde" if not problemas else f"{len(problemas)} problema(s)")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
