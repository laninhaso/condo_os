#!/usr/bin/env python3
"""Valida os cards do plano (docs/plano/F*.md), preenche "Desbloqueia" e gera o índice.

Uso:
  python3 ferramentas/cards.py              # só valida (sai 1 se houver erro)
  python3 ferramentas/cards.py --escrever   # valida, reescreve as linhas "Desbloqueia" e gera docs/plano/INDICE.md
  python3 ferramentas/cards.py --pronto ID  # lista as dependências de ID e se já estão concluídas (arquivo docs/plano/concluidos.txt)

Regras validadas: ids únicos; campos obrigatórios; dependência existe (ou é ticket CO-xxx do plano.md);
sem ciclo; dependência nunca numa fase posterior; cards que não são decisões (DEC-) têm ao menos 3 critérios de aceite.
Sem dependências além da biblioteca padrão.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / "docs" / "plano"
CAMPOS = ("Fase", "Resumo", "Entregáveis", "Aceite", "Depende de", "Desbloqueia", "Esforço", "Agente-pronto", "Risco")
RE_CARD = re.compile(r"^### ([A-Z]{3}-\d{2}) — (.+)$")
RE_CAMPO = re.compile(r"^- \*\*([^:*]+):\*\*\s*(.*)$")
RE_ID = re.compile(r"\b(?:DEC|HAR|ARQ|QSE|PRD)-\d{2}\b")
RE_CO = re.compile(r"\bCO-\d{3}\b")


def ler_cards(pasta: Path = PASTA) -> dict[str, dict]:
    cards: dict[str, dict] = {}
    erros: list[str] = []
    for arq in sorted(pasta.glob("F[0-9]-*.md")):
        atual = None
        campo = None
        for n, linha in enumerate(arq.read_text(encoding="utf-8").splitlines(), 1):
            m = RE_CARD.match(linha)
            if m:
                cid = m.group(1)
                if cid in cards:
                    erros.append(f"{arq.name}:{n}: id duplicado {cid}")
                atual = {"id": cid, "titulo": m.group(2), "arquivo": arq.name, "linha": n, "campos": {}, "aceite": []}
                cards[cid] = atual
                campo = None
                continue
            if atual is None:
                continue
            m = RE_CAMPO.match(linha)
            if m:
                campo = m.group(1).strip()
                atual["campos"][campo] = m.group(2).strip()
                continue
            m = re.match(r"^\s+\d+\.\s+(.*)$", linha)
            if m and campo == "Aceite":
                atual["aceite"].append(m.group(1).strip())
    if erros:
        raise SystemExit("\n".join(erros))
    return cards


def validar(cards: dict[str, dict]) -> list[str]:
    erros: list[str] = []
    for cid, c in cards.items():
        faltam = [f for f in CAMPOS if f not in c["campos"]]
        if faltam:
            erros.append(f"{cid}: faltam campos {faltam}")
        fase = c["campos"].get("Fase", "")
        if not re.fullmatch(r"F[0-5]", fase):
            erros.append(f"{cid}: fase inválida '{fase}'")
        elif not c["arquivo"].startswith(fase + "-"):
            erros.append(f"{cid}: fase {fase} no arquivo {c['arquivo']}")
        minimo = 1 if cid.startswith("DEC-") else 3
        if len(c["aceite"]) < minimo:
            erros.append(f"{cid}: {len(c['aceite'])} critérios de aceite (mínimo {minimo})")
        for dep in deps(c):
            if dep not in cards:
                erros.append(f"{cid}: depende de {dep}, que não existe")
            elif fase_num(cards[dep]) > fase_num(c):
                erros.append(f"{cid}: depende de {dep}, de fase posterior")
        if c["campos"].get("Agente-pronto", "").split(" ")[0] not in ("sim", "parcial", "não"):
            erros.append(f"{cid}: Agente-pronto precisa começar com sim, parcial ou não")
        if c["campos"].get("Esforço", "") not in ("P", "M", "G"):
            erros.append(f"{cid}: Esforço precisa ser P, M ou G")
    erros += ciclos(cards)
    return erros


def fase_num(c: dict) -> int:
    return int(c["campos"].get("Fase", "F9")[1:] or 9)


def deps(c: dict) -> list[str]:
    return RE_ID.findall(c["campos"].get("Depende de", ""))


def tickets_co(c: dict) -> list[str]:
    return RE_CO.findall(c["campos"].get("Depende de", "") + " " + c.get("campos", {}).get("Origem", ""))


def ciclos(cards: dict[str, dict]) -> list[str]:
    estado: dict[str, int] = {}
    erros: list[str] = []

    def visita(cid: str, trilha: list[str]) -> None:
        if estado.get(cid) == 2:
            return
        if estado.get(cid) == 1:
            erros.append("ciclo: " + " → ".join(trilha[trilha.index(cid):] + [cid]))
            return
        estado[cid] = 1
        for d in deps(cards[cid]):
            if d in cards:
                visita(d, trilha + [cid])
        estado[cid] = 2

    for cid in cards:
        visita(cid, [])
    return erros


def desbloqueia(cards: dict[str, dict]) -> dict[str, list[str]]:
    r: dict[str, list[str]] = defaultdict(list)
    for cid, c in cards.items():
        for d in deps(c):
            r[d].append(cid)
    return {k: sorted(v) for k, v in r.items()}


def ondas(cards: dict[str, dict]) -> list[list[str]]:
    """Níveis de paralelismo: cada onda só depende de ondas anteriores."""
    nivel: dict[str, int] = {}

    def n(cid: str) -> int:
        if cid not in nivel:
            nivel[cid] = 1 + max([n(d) for d in deps(cards[cid]) if d in cards] or [-1])
        return nivel[cid]

    for cid in cards:
        n(cid)
    r: list[list[str]] = [[] for _ in range(max(nivel.values()) + 1)]
    for cid, i in nivel.items():
        r[i].append(cid)
    return [sorted(x) for x in r]


def caminho_critico(cards: dict[str, dict]) -> list[str]:
    peso = {"P": 1, "M": 2, "G": 4}
    melhor: dict[str, tuple[int, list[str]]] = {}

    def f(cid: str) -> tuple[int, list[str]]:
        if cid in melhor:
            return melhor[cid]
        base = peso.get(cards[cid]["campos"].get("Esforço", "M"), 2)
        ant = [f(d) for d in deps(cards[cid]) if d in cards]
        top = max(ant, key=lambda x: x[0], default=(0, []))
        melhor[cid] = (top[0] + base, top[1] + [cid])
        return melhor[cid]

    return max((f(c) for c in cards), key=lambda x: x[0])[1]


def escrever_desbloqueia(cards: dict[str, dict]) -> None:
    desb = desbloqueia(cards)
    for arq in sorted(PASTA.glob("F[0-9]-*.md")):
        saida, atual = [], None
        for linha in arq.read_text(encoding="utf-8").splitlines():
            m = RE_CARD.match(linha)
            if m:
                atual = m.group(1)
            if atual and linha.startswith("- **Desbloqueia:**"):
                linha = "- **Desbloqueia:** " + (", ".join(desb.get(atual, [])) or "—")
            saida.append(linha)
        arq.write_text("\n".join(saida) + "\n", encoding="utf-8")


def indice(cards: dict[str, dict]) -> str:
    desb = desbloqueia(cards)
    L = ["# Índice dos cards (gerado por `python3 ferramentas/cards.py --escrever`; não edite)", ""]
    L.append(f"{len(cards)} cards. Esforço: P ≈ 1 dia de agente, M ≈ 2–3, G ≈ 1 semana ou mais (referência de ordenação, não prazo).")
    L += ["", "## Por fase", "", "| Fase | ID | Título | Esforço | Agente-pronto | Depende de | Desbloqueia |", "|---|---|---|---|---|---|---|"]
    for cid, c in sorted(cards.items(), key=lambda kv: (fase_num(kv[1]), kv[1]["linha"], kv[0])):
        cp = c["campos"]
        L.append(f"| {cp.get('Fase')} | {cid} | {c['titulo']} | {cp.get('Esforço')} | {cp.get('Agente-pronto', '').split(' ')[0]} | "
                 f"{', '.join(deps(c)) or '—'} | {', '.join(desb.get(cid, [])) or '—'} |")
    L += ["", "## Ondas de paralelismo", "",
          "Cada onda só depende das anteriores; os cards de uma mesma onda podem ir a agentes em paralelo (respeitando o limite de 3 e o conflito de arquivos, HAR-10).", ""]
    for i, o in enumerate(ondas(cards), 1):
        L.append(f"{i}. {', '.join(o)}")
    L += ["", "## Caminho crítico (por esforço)", "", " → ".join(caminho_critico(cards)), ""]
    humanos = [cid for cid, c in cards.items() if c["campos"].get("Agente-pronto", "").startswith("não")]
    L += ["## Cards que só uma pessoa pode fechar", "", ", ".join(sorted(humanos)), ""]
    co = sorted({t for c in cards.values() for t in tickets_co(c)})
    L += ["## Tickets CO-xxx do `plano.md` referenciados", "", ", ".join(co), ""]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--escrever", action="store_true")
    ap.add_argument("--pronto", metavar="ID")
    a = ap.parse_args(argv)
    cards = ler_cards()
    erros = validar(cards)
    if erros:
        print("\n".join(erros), file=sys.stderr)
        return 1
    if a.pronto:
        if a.pronto not in cards:
            print(f"card {a.pronto} não existe", file=sys.stderr)
            return 1
        feitos = set()
        arq = PASTA / "concluidos.txt"
        if arq.exists():
            feitos = {x.strip() for x in arq.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")}
        faltam = [d for d in deps(cards[a.pronto]) if d not in feitos]
        for d in deps(cards[a.pronto]):
            print(("ok     " if d in feitos else "FALTA  ") + d + " — " + cards[d]["titulo"])
        return 1 if faltam else 0
    if a.escrever:
        escrever_desbloqueia(cards)
        (PASTA / "INDICE.md").write_text(indice(ler_cards()), encoding="utf-8")
    print(f"ok: {len(cards)} cards válidos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
