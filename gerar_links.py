#!/usr/bin/env python3
"""
Gera links diretos (GitHub raw e jsDelivr) para imagens e GIFs de uma pasta.

Uso básico (um conjunto de arquivos com tudo):
    python3 gerar_links.py PASTA --usuario USUARIO --repo REPO [--branch main]

Um conjunto de arquivos para CADA pasta:
    python3 gerar_links.py . --usuario USUARIO --repo REPO --por-pasta

Saídas:
    modo normal : links.md, links.json, links.csv, links.txt (só raw)
    --por-pasta : links_por_pasta/NOME_DA_PASTA.md/.json/.csv/.txt
"""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

EXTENSOES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif"}
IGNORAR = {".git", "node_modules", "__pycache__"}


def encontrar_imagens(raiz: Path):
    for caminho in sorted(raiz.rglob("*")):
        if any(parte in IGNORAR for parte in caminho.parts):
            continue
        if caminho.is_file() and caminho.suffix.lower() in EXTENSOES:
            yield caminho


def achar_raiz_repo(pasta: Path) -> Path:
    """Sobe até achar a pasta com .git. Se não achar, usa a própria pasta."""
    for candidata in [pasta, *pasta.parents]:
        if (candidata / ".git").exists():
            return candidata
    return pasta


def escrever(itens, destino: Path, nome: str, titulo: str):
    """Escreve nome.json, nome.csv, nome.md e nome.txt (só links raw) em destino."""
    destino.mkdir(parents=True, exist_ok=True)

    (destino / f"{nome}.json").write_text(
        json.dumps(itens, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    with open(destino / f"{nome}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["arquivo", "tamanho_kb", "raw", "jsdelivr"])
        w.writeheader()
        w.writerows(itens)

    (destino / f"{nome}.txt").write_text(
        "\n".join(i["raw"] for i in itens) + "\n", encoding="utf-8"
    )

    linhas = [f"# {titulo}\n"]
    for i in itens:
        linhas.append(f"## {i['arquivo']} ({i['tamanho_kb']} KB)\n")
        linhas.append(f"![{Path(i['arquivo']).stem}]({i['jsdelivr']})\n")
        linhas.append(f"- raw: {i['raw']}")
        linhas.append(f"- jsDelivr: {i['jsdelivr']}\n")
    (destino / f"{nome}.md").write_text("\n".join(linhas), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description="Gera links diretos para imagens e GIFs.")
    p.add_argument("pasta", help="pasta a varrer (o repositório inteiro ou uma subpasta)")
    p.add_argument("--usuario", required=True, help="dono do repositório no GitHub")
    p.add_argument("--repo", required=True, help="nome do repositório")
    p.add_argument("--branch", default="main", help="branch (padrão: main)")
    p.add_argument("--saida", default=".", help="pasta onde salvar os arquivos gerados")
    p.add_argument(
        "--por-pasta",
        action="store_true",
        help="gera um conjunto de arquivos para cada pasta de primeiro nível",
    )
    args = p.parse_args()

    raiz = Path(args.pasta).resolve()
    if not raiz.is_dir():
        raise SystemExit(f"Pasta não encontrada: {raiz}")

    raiz_repo = achar_raiz_repo(raiz)
    if not (raiz_repo / ".git").exists():
        print("Aviso: não achei uma pasta .git acima; usando a pasta informada como raiz.")
    else:
        print(f"Raiz do repositório: {raiz_repo}")

    grupos = defaultdict(list)  # nome do grupo -> itens
    todos = []
    for arq in encontrar_imagens(raiz):
        rel_repo = arq.relative_to(raiz_repo).as_posix()
        rel_url = quote(rel_repo)
        item = {
            "arquivo": rel_repo,
            "tamanho_kb": round(arq.stat().st_size / 1024, 1),
            "raw": f"https://raw.githubusercontent.com/{args.usuario}/{args.repo}/{args.branch}/{rel_url}",
            "jsdelivr": f"https://cdn.jsdelivr.net/gh/{args.usuario}/{args.repo}@{args.branch}/{rel_url}",
        }
        todos.append(item)

        # grupo = primeira subpasta dentro da pasta varrida; arquivos soltos vão em "_raiz"
        partes = arq.relative_to(raiz).parts
        grupos[partes[0] if len(partes) > 1 else "_raiz"].append(item)

    if not todos:
        raise SystemExit("Nenhuma imagem encontrada.")

    saida = Path(args.saida)

    if args.por_pasta:
        destino = saida / "links_por_pasta"
        for nome, itens in sorted(grupos.items()):
            escrever(itens, destino, nome, f"Links - {nome}")
            print(f"  {nome}: {len(itens)} imagem(ns)")
        print(f"\n{len(todos)} imagem(ns) em {len(grupos)} pasta(s). Arquivos em: {destino.resolve()}")
    else:
        escrever(todos, saida, "links", "Links das imagens")
        print(f"{len(todos)} imagem(ns) encontrada(s). Arquivos gerados em: {saida.resolve()}")

    grandes = [i for i in todos if i["tamanho_kb"] > 10 * 1024]
    if grandes:
        print("\nAtenção: estes arquivos passam de 10 MB e podem ser pesados para carregar:")
        for g in grandes:
            print(f"  - {g['arquivo']} ({g['tamanho_kb'] / 1024:.1f} MB)")


if __name__ == "__main__":
    main()