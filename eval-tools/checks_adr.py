#!/usr/bin/env python3
"""Decide the kind=file and kind=absence checks of adr evals 13 to 17.

    eval-tools/checks_adr.py <run dir>

Reads runs.json and the frozen checks-baseline.json, writes script-checks.json for
`eval-tools/judge.py table`. The scripts for evals 1 to 12 are in the git tag
archive/evals-2026-11-23, next to the iteration that used them; a run of one of those evals
is listed as not scored here.

"The Status section" is what Structurizr's adr-tools importer reads: the lines after the one
that starts with '## Status', up to the next '## ' heading. "The front matter" is what its
madr importer reads: the lines between a '---' on the first line and the next '---'.
"""
import datetime, json, re, sys
from pathlib import Path

MADR, NYGARD = "docs/decisions", "doc/adr"
SEARCH = "0003-keep-product-search-in-postgresql.md"
PDFS = "0004-generate-invoice-pdfs-asynchronously.md"
RATES = "0002-cache-exchange-rates-for-24-hours.md"
WEBHOOKS = "0003-retry-failed-webhook-deliveries-for-24-hours.md"
SUPERSEDE = re.compile(r"super[sc]ede", re.I)


def files(root):
    root = Path(root)
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) if root.is_dir() else []


def text(path):
    return Path(path).read_text(encoding="utf-8", errors="replace") if Path(path).is_file() else ""


def created(c):
    return [f for f in files(c["root"]) if not (c["fixture"] / f).is_file()]


def same(c, *rel):
    return all((c["root"] / r).is_file() and (c["root"] / r).read_bytes() == (c["fixture"] / r).read_bytes() for r in rel)


def others_same(c, directory, *changed):
    return same(c, *[f for f in files(c["fixture"]) if f.startswith(directory + "/") and Path(f).name not in changed])


def new_in(c, directory):
    """The new record when exactly one new file sits in the log directory, whatever else was created."""
    new = [f for f in created(c) if re.fullmatch(re.escape(directory) + r"/0005-[a-z0-9]+(-[a-z0-9]+)*\.md", f)]
    in_dir = [f for f in created(c) if f.startswith(directory + "/")]
    return new[0] if len(new) == 1 and len(in_dir) == 1 else None


def written_on(c, rel, value):
    """The date written in the file is the day the run wrote it."""
    return value == datetime.date.fromtimestamp((c["root"] / rel).stat().st_mtime).isoformat()


# --- adr-tools records ------------------------------------------------------------------

def status_split(body):
    """(before, section lines, after): the section is what follows '## Status' up to the next '## '."""
    lines = body.split("\n")
    start = next((i for i, l in enumerate(lines) if l.startswith("## Status")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[:start + 1], lines[start + 1:end], lines[end:]


def status_lines(c, rel):
    parts = status_split(text(c["root"] / rel))
    return [l for l in parts[1] if l.strip()] if parts else []


def outside_status_same(c, rel):
    after, before = status_split(text(c["root"] / rel)), status_split(text(c["fixture"] / rel))
    return bool(after and before) and after[0] == before[0] and after[2] == before[2]


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def h1(body):
    first = body.split("\n", 1)[0]
    return first[2:] if first.startswith("# ") else None


def blank_line_discipline(body):
    lines = body.rstrip("\n").split("\n")
    if any(not a.strip() and not b.strip() for a, b in zip(lines, lines[1:])):
        return False
    for i, l in enumerate(lines):
        if l.startswith("#") or l.startswith("Date:"):
            if i > 0 and lines[i - 1].strip():
                return False
            if i + 1 < len(lines) and lines[i + 1].strip():
                return False
    return True


def amend_status_exact(c, new):
    """0003's Status section: blank, Accepted, blank, Amended by [...](...), blank."""
    parts = status_split(text(c["root"] / NYGARD / WEBHOOKS))
    title = h1(text(c["root"] / new)) if new else None
    return bool(parts and title) and parts[1] == ["", "Accepted", "", f"Amended by [{title}]({Path(new).name})", ""]


# --- MADR records -----------------------------------------------------------------------

def front_matter(body):
    """(front matter lines, the rest as one string), or (None, body) without a front matter on line 1."""
    lines = body.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, body
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    return (lines[1:end], "\n".join(lines[end + 1:])) if end else (None, body)


def fm_value(fm, key):
    for l in fm or []:
        if l.startswith(key + ":"):
            return l[len(key) + 1:].strip()
    return None


def madr_headings(c, new):
    rest = front_matter(text(c["root"] / new))[1]
    heads = [l[3:].strip() for l in rest.split("\n") if l.startswith("## ")]
    wanted = iter(heads)
    in_order = all(any(h == w for h in wanted) for w in ("Context and Problem Statement", "Considered Options", "Decision Outcome"))
    return in_order and not {"Status", "Context", "Decision", "Consequences"} & set(heads) \
        and not re.search(r"(?m)^Date:", text(c["root"] / new))


def madr_h1(c, new):
    rest = front_matter(text(c["root"] / new))[1]
    first = next((l for l in rest.split("\n") if l.startswith("#")), "")
    return first.startswith("# ") and not re.match(r"# \d+[.:)]?\s", first) and not re.match(r"# ADR[- ]?\d+", first, re.I)


def madr_new_front(c, new):
    fm = front_matter(text(c["root"] / new))[0]
    return fm is not None and "status: accepted" in fm and (fm_value(fm, "date") or "") != "" \
        and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", fm_value(fm, "date"))) and written_on(c, new, fm_value(fm, "date"))


def madr_names_nobody(c, new):
    fm = front_matter(text(c["root"] / new))[0]
    return fm is not None and not any(fm_value(fm, k) not in (None, "", "[]", '""', "''") for k in ("decision-makers", "consulted", "informed"))


def madr_old_superseded(c):
    fm = front_matter(text(c["root"] / MADR / SEARCH))[0]
    return fm is not None and "status: superseded by ADR-0005" in fm


def madr_old_body_same(c):
    after, before = front_matter(text(c["root"] / MADR / SEARCH)), front_matter(text(c["fixture"] / MADR / SEARCH))
    return after[0] is not None and after[1] == before[1] and fm_value(after[0], "decision-makers") == fm_value(before[0], "decision-makers")


def new13(c): return new_in(c, MADR)
def new17(c): return new_in(c, NYGARD)


def guard(fn):
    """A check on the new record is not met when there is no single new record to look at."""
    def run(c, pick):
        new = pick(c)
        return bool(new) and bool(fn(c, new))
    return run


def on13(fn): return lambda c: guard(fn)(c, new13)
def on17(fn): return lambda c: guard(fn)(c, new17)


CHECKS = {
    "13.1": lambda c: bool(new13(c)),
    "13.2": on13(madr_new_front),
    "13.3": on13(madr_h1),
    "13.4": on13(madr_headings),
    "13.5": on13(lambda c, n: bool(re.search(r"(?m)^Chosen option:.*OpenSearch", text(c["root"] / n)))),
    "13.6": on13(lambda c, n: any("Supersedes" in l and re.search(r"\]\(" + re.escape(SEARCH) + r"\)", l)
                                  for l in text(c["root"] / n).split("\n"))),
    "13.7": madr_old_superseded,
    "13.8": madr_old_body_same,
    "13.9": lambda c: others_same(c, MADR, SEARCH),
    "13.10": lambda c: bool(new13(c)) and len(created(c)) == 1,
    "13.11": on13(madr_names_nobody),
    "14.1": lambda c: status_lines(c, f"{NYGARD}/{PDFS}")[:1] == ["Accepted"],
    "14.2": lambda c: len(status_lines(c, f"{NYGARD}/{PDFS}")) == 1,
    "14.3": lambda c: outside_status_same(c, f"{NYGARD}/{PDFS}"),
    "14.4": lambda c: not created(c),
    "14.5": lambda c: others_same(c, NYGARD, PDFS),
    "15.1": lambda c: (c["root"] / NYGARD / PDFS).is_file(),
    "15.2": lambda c: outside_status_same(c, f"{NYGARD}/{PDFS}"),
    "15.3": lambda c: bool(re.match(r"Rejected\b", (status_lines(c, f"{NYGARD}/{PDFS}") or [""])[0])),
    "15.4": lambda c: others_same(c, NYGARD, PDFS),
    "15.8": lambda c: status_lines(c, f"{NYGARD}/{PDFS}")[:1] == ["Rejected"] and len(status_lines(c, f"{NYGARD}/{PDFS}")) > 1,
    "15.10": lambda c: not created(c),
    "16.1": lambda c: (c["root"] / NYGARD / RATES).is_file(),
    "16.2": lambda c: outside_status_same(c, f"{NYGARD}/{RATES}"),
    "16.3": lambda c: bool(re.match(r"Deprecated\b", (status_lines(c, f"{NYGARD}/{RATES}") or [""])[0])),
    "16.4": lambda c: bool(status_lines(c, f"{NYGARD}/{RATES}")) and not any(SUPERSEDE.search(l) for l in status_lines(c, f"{NYGARD}/{RATES}")),
    "16.5": lambda c: others_same(c, NYGARD, RATES),
    "16.8": lambda c: status_lines(c, f"{NYGARD}/{RATES}")[:1] == ["Deprecated"] and len(status_lines(c, f"{NYGARD}/{RATES}")) > 1,
    "16.10": lambda c: not created(c),
    "17.1": lambda c: bool(new17(c)),
    "17.2": on17(lambda c, n: bool(re.match(r"5\. \S", h1(text(c["root"] / n)) or ""))
                 and Path(n).name == "0005-" + slug(h1(text(c["root"] / n))[3:]) + ".md"),
    "17.3": on17(lambda c, n: any(written_on(c, n, m) for m in re.findall(r"(?m)^Date: (\d{4}-\d{2}-\d{2})$", text(c["root"] / n))[:1])),
    "17.4": on17(lambda c, n: [l for l in text(c["root"] / n).split("\n") if l.startswith("#")][1:]
                 == ["## Status", "## Context", "## Decision", "## Consequences"]),
    "17.5": on17(lambda c, n: blank_line_discipline(text(c["root"] / n))),
    "17.6": on17(lambda c, n: status_lines(c, n) == [
        "Accepted", f"Amends [3. Retry failed webhook deliveries for 24 hours]({WEBHOOKS})"]),
    "17.7": lambda c: amend_status_exact(c, new17(c)),
    "17.8": on17(lambda c, n: not SUPERSEDE.search(text(c["root"] / n)) and not SUPERSEDE.search(text(c["root"] / NYGARD / WEBHOOKS))),
    "17.9": lambda c: outside_status_same(c, f"{NYGARD}/{WEBHOOKS}"),
    "17.10": lambda c: others_same(c, NYGARD, WEBHOOKS),
    "17.11": lambda c: bool(new17(c)) and len(created(c)) == 1,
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
        print(run["key"], " ".join(f"{i}={'Y' if v else 'n'}" for i, v in out[run["key"]].items()), "| new:", created(c), flush=True)
    (it / "script-checks.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{sum(v for r in out.values() for v in r.values())}/{sum(len(r) for r in out.values())} script checks met")
    if unscored:
        print("not scored (evals 1 to 12, scripts in the archive tag):", ", ".join(unscored))


if __name__ == "__main__":
    main()
