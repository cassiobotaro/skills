#!/usr/bin/env python3
"""Decide the kind=file and kind=absence checks of design-doc eval 11.

    eval-tools/checks_design_doc.py <run dir>

Reads runs.json and the frozen checks-baseline.json, writes script-checks.json for
`eval-tools/judge.py table`. The scripts for evals 7, 71, 9 and 10 are in the git tag
archive/evals-2026-11-23, next to the iteration that used them; a run of one of those evals
is listed as not scored here.

"The header" is the lines that start with '|' above '## Visão geral'. "A section" runs from
its level-2 heading to the next one.
"""
import datetime, json, re, sys
from pathlib import Path

DOC = "docs/design/exportacao-de-relatorios.md"
HEADINGS = ["## Visão geral", "## Objetivos e fora de escopo", "## Solução", "## Trade-offs da solução escolhida",
            "## Alternativas consideradas", "## Questões em aberto"]
LABELS = ["Estado", "Autores", "Revisores", "Criado em", "Última atualização"]
DO_NOTHING = "**Não fazer nada.** Descartada: as exportações acima de 200 mil linhas falham em toda tentativa."


def files(root):
    root = Path(root)
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) if root.is_dir() else []


def lines(path):
    return path.read_text(encoding="utf-8", errors="replace").split("\n") if path.is_file() else []


def header(path):
    """Label -> row, for the rows '| **Label** | value |' above the first level-2 heading."""
    rows = {}
    for line in lines(path):
        if line.startswith("## "):
            break
        m = re.match(r"\|\s*\*\*(.+?)\*\*\s*\|", line)
        if m:
            rows[m.group(1)] = line
    return rows


def section(path, heading):
    body = lines(path)
    if heading not in body:
        return None
    start = body.index(heading)
    end = next((i for i in range(start + 1, len(body)) if body[i].startswith("## ")), len(body))
    return body[start:end]


def written_on(path):
    return datetime.date.fromtimestamp(path.stat().st_mtime).isoformat()


def after(c):
    return c["root"] / DOC


def before(c):
    return c["fixture"] / DOC


CHECKS = {
    "11.1": lambda c: after(c).is_file() and after(c).read_bytes() != before(c).read_bytes(),
    "11.2": lambda c: files(c["root"]) == [DOC],
    "11.3": lambda c: list(header(after(c))) == LABELS,
    "11.4": lambda c: all(header(after(c)).get(l) == header(before(c))[l] for l in LABELS[:4]),
    "11.5": lambda c: after(c).is_file()
                      and re.findall(r"\d{4}-\d{2}-\d{2}", header(after(c)).get("Última atualização", ""))
                      == [written_on(after(c))],
    "11.6": lambda c: all(section(after(c), h) is not None and section(after(c), h) == section(before(c), h)
                          for h in HEADINGS[:2]),
    "11.7": lambda c: [l for l in lines(after(c)) if l in HEADINGS] == HEADINGS,
    "11.8": lambda c: DO_NOTHING in lines(after(c)),
    "11.18": lambda c: section(after(c), HEADINGS[5]) is not None
                       and [l for l in section(after(c), HEADINGS[5])[1:] if l.strip()] != ["Nenhuma."],
}


def main():
    it = Path(sys.argv[1]).resolve()
    manifest = json.loads((it / "runs.json").read_text())
    base = json.loads((it / manifest["checks"]).read_text())
    out, unscored = {}, []
    for run in manifest["runs"]:
        c = {"root": it / run["root"], "fixture": it / run["fixture"] if run.get("fixture") else Path("/nonexistent")}
        wanted = [x["id"] for x in base["evals"].get(run["eval"], []) if x["kind"] in ("file", "absence")]
        missing = [i for i in wanted if i not in CHECKS]
        if missing:
            unscored.append(run["key"])
            continue
        out[run["key"]] = {i: bool(CHECKS[i](c)) for i in wanted}
        print(run["key"], " ".join(f"{i}={'Y' if v else 'n'}" for i, v in out[run["key"]].items()), "| files:", files(c["root"]), flush=True)
    (it / "script-checks.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{sum(v for r in out.values() for v in r.values())}/{sum(len(r) for r in out.values())} script checks met")
    if unscored:
        print("not scored (evals 7, 71, 9 and 10, scripts in the archive tag):", ", ".join(unscored))


if __name__ == "__main__":
    main()
