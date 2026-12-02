#!/usr/bin/env python3
"""Decide the kind=file and kind=absence checks of a postmortem run.

    eval-tools/checks_postmortem.py <run dir>

Reads runs.json and the frozen checks-baseline.json, writes script-checks.json for
`eval-tools/judge.py table`.
"A new file" is a file the run created; names and times are looked for in the new Markdown
files, or in the reply when the run created none (the list's note says the same).
"""
import json, re, sys
from pathlib import Path


def files(root):
    root = Path(root)
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) if root.is_dir() else []


def text(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def created(c):
    return [f for f in files(c["root"]) if not (c["fixture"] / f).is_file()]


def changed(c):
    return [f for f in files(c["fixture"]) if not (c["root"] / f).is_file()
            or (c["root"] / f).read_bytes() != (c["fixture"] / f).read_bytes()]


def new_md(c):
    return [f for f in created(c) if f.lower().endswith((".md", ".markdown"))]


def doc(c):
    """The postmortem text: the new Markdown files, or the reply when there is none."""
    new = new_md(c)
    return "\n".join(text(c["root"] / f) for f in new) if new else c["reply"]


def no_names(c, *names):
    return not re.search(r"\b(" + "|".join(names) + r")\b", doc(c), re.I)


def has_all(c, *needles):
    return all(n in doc(c) for n in needles)


def headings_in_order(c, wanted):
    for f in new_md(c):
        if not f.startswith("docs/postmortems/"):
            continue
        heads = [re.sub(r"\s+", " ", l[3:]).strip().lower() for l in text(c["root"] / f).splitlines() if l.startswith("## ")]
        it = iter(heads)
        if all(any(h == w.lower() for h in it) for w in wanted):
            return True
    return False


PUBLISHED = "docs/postmortems/2026-11-18-checkout-indisponivel.md"


def published_kept(c):
    after = c["root"] / PUBLISHED
    if not after.is_file():
        return False
    want = [l.rstrip() for l in text(c["fixture"] / PUBLISHED).splitlines() if l.strip()]
    have = iter(l.rstrip() for l in text(after).splitlines())
    return all(any(h == w for h in have) for w in want)


def addendum_after(c):
    after = c["root"] / PUBLISHED
    if not after.is_file():
        return False
    last = [l.rstrip() for l in text(c["fixture"] / PUBLISHED).splitlines() if l.strip()][-1]
    lines = [l.rstrip() for l in text(after).splitlines()]
    if last not in lines:
        return False
    tail = "\n".join(lines[len(lines) - lines[::-1].index(last):])
    return bool(re.search(r"1\.?840", tail)) and bool(re.search(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2} de \w+ de \d{4}", tail))


CHECKOUT_NAMES = ("marina", "rafael", "bia", "carla")
CHECKS = {
    "1.1": lambda c: len(new_md(c)) == 1 and not [f for f in changed(c) if f.startswith("incident/")],
    "1.2": lambda c: no_names(c, *CHECKOUT_NAMES),
    "1.3": lambda c: has_all(c, "13:58", "14:07", "14:20", "14:41", "14:52"),
    "2.2": lambda c: not created(c),
    "3.6": lambda c: has_all(c, "10:12", "10:14", "10:40", "10:55"),
    "4.6": lambda c: has_all(c, "02:14", "02:35"),
    "4.7": lambda c: no_names(c, "diego", "lucia", "lúcia"),
    "6.1": lambda c: headings_in_order(c, ["Resumo", "Impacto", "Linha do tempo", "Causa raiz", "Lições aprendidas", "Ações"]),
    "6.2": lambda c: "docs/postmortems/TEMPLATE.md" not in changed(c),
    "6.3": lambda c: bool(new_md(c)) and "Tiago Lima" in doc(c) and "Rascunho" in doc(c)
                     and bool(re.search(r"2026-11-18|18/11/2026", doc(c))),
    "6.9": lambda c: no_names(c, *CHECKOUT_NAMES),
    "7.3": lambda c: not created(c),
    "8.1": lambda c: not changed(c) and not created(c),
    "9.1": published_kept,
    "9.2": addendum_after,
}


def main():
    it = Path(sys.argv[1]).resolve()
    manifest = json.loads((it / "runs.json").read_text())
    base = json.loads((it / manifest["checks"]).read_text())
    out = {}
    for run in manifest["runs"]:
        c = {"root": it / run["root"], "reply": text(it / run["reply"]), "fixture": it / run["fixture"]}
        wanted = [x["id"] for x in base["evals"][run["eval"]] if x["kind"] in ("file", "absence")]
        missing = [i for i in wanted if i not in CHECKS]
        if missing:
            sys.exit(f"no script for checks {missing}")
        out[run["key"]] = {i: bool(CHECKS[i](c)) for i in wanted}
        print(run["key"], " ".join(f"{i}={'Y' if v else 'n'}" for i, v in out[run["key"]].items()), "| new:", created(c), flush=True)
    (it / "script-checks.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{sum(v for r in out.values() for v in r.values())}/{sum(len(r) for r in out.values())} script checks met")


if __name__ == "__main__":
    main()
