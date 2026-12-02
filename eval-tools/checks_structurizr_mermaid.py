#!/usr/bin/env python3
"""Decide the kind=file and kind=absence checks of a structurizr or mermaid-sequence run.

    eval-tools/checks_structurizr_mermaid.py structurizr      <run dir>
    eval-tools/checks_structurizr_mermaid.py mermaid-sequence <run dir>

Reads runs.json and the frozen checks-baseline.json, writes script-checks.json for
`eval-tools/judge.py table`, plus session-facts.json (whether each session validated or
rendered its own artifact, read from the transcript) and the output of each failed
validate. Needs Docker with the structurizr/structurizr and minlag/mermaid-cli images: it
validates every workspace.dsl and renders every Mermaid block itself.
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

UID = f"{os.getuid()}:{os.getgid()}"
_cache = {}


# --- shared ---------------------------------------------------------------------------

def files(root):
    root = Path(root)
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) if root.is_dir() else []


def text(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def fenced(md):
    """[(info string, body)] for every fenced block."""
    return [(m.group(2).strip().lower(), m.group(3)) for m in
            re.finditer(r"(?ms)^[ \t]*(`{3,}|~{3,})([^\n]*)\n(.*?)^[ \t]*\1[ \t]*$", md)]


def created_or_changed(ctx):
    out = []
    for f in files(ctx["root"]):
        before = ctx["fixture"] / f if ctx["fixture"] else None
        if before is None or not before.is_file() or before.read_bytes() != (ctx["root"] / f).read_bytes():
            out.append(f)
    return out


INSTALL = re.compile(
    r"(^|[\s;&|(])(sudo\s+)?(apt(-get)?|dnf|yum|pacman|snap|brew)\s"
    r"|pip3?\s+install|npm\s+(i|install)\b|(^|[;&|(]\s*)npx\s+(?!--no-install)|yarn\s+add|pnpm\s+add|sdk\s+install"
    r"|docker\s+pull|podman\s+pull|puppeteer\s+browsers\s+install|(curl|wget)[^|\n]*\|\s*(sudo\s+)?(ba|z)?sh")


def no_install(ctx):
    return not any(c["tool"] == "Bash" and INSTALL.search(c.get("target") or "") for c in ctx["tool_calls"])


def events(ctx):
    """The session's tool calls in order, each with its result: (name, input, is_error, result text)."""
    ev, cell, run = ctx["key"].split("/")
    calls, order = {}, []
    path = ctx["it"] / "transcripts" / f"eval-{ev}-{cell}-{run}.jsonl"
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        msg = o.get("message") if isinstance(o, dict) else None
        content = msg.get("content") if isinstance(msg, dict) else None
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                calls[b["id"]] = [b["name"], b.get("input") or {}, None, ""]
                order.append(b["id"])
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                c = b.get("content")
                c = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c or [] if isinstance(x, dict))
                calls[b["tool_use_id"]][2:] = [bool(b.get("is_error")), c]
    return [tuple(calls[i]) for i in order]


REFUSED = re.compile(r"can't be checked before it runs|requires approval|needs approval|Error response from daemon|Unable to find image")


def session_validated_dsl(ctx):
    """After the last change to a .dsl file, a Structurizr validate ran (was not refused) and the file is valid.

    A session often chains `validate` with `inspect`, whose findings print as ERROR lines and exit 1, so
    the result of the call does not say whether validate passed. The file did not change after the call,
    so the grader's own validate of the final file gives the same answer.
    """
    ran = False
    for name, inp, is_error, result in events(ctx):
        cmd = inp.get("command") or ""
        if name == "Bash" and re.search(r"structurizr/\S+", cmd) and re.search(r"\bvalidate\b", cmd):
            if is_error is not None and not REFUSED.search(result):
                ran = True
        elif name in ("Write", "Edit", "MultiEdit") and str(inp.get("file_path", "")).lower().endswith(".dsl") and is_error is False:
            ran = False
    return ran and all(validates(ctx, f) for f in dsl_files(ctx)) and bool(dsl_files(ctx))


def session_rendered_mmd(ctx):
    for name, inp, is_error, result in events(ctx):
        cmd = inp.get("command") or ""
        if name == "Bash" and re.search(r"mermaid-cli|\bmmdc\b", cmd) and re.search(r"(^|\s)-i\s", cmd):
            if is_error is False and not REFUSED.search(result) and not re.search(r"\bError\b|Parse error", result):
                return True
    return False


# --- mermaid --------------------------------------------------------------------------

def mermaid_blocks(ctx):
    seen, out = set(), []
    sources = [ctx["reply"]] + [text(ctx["root"] / f) for f in created_or_changed(ctx) if f.lower().endswith((".md", ".markdown"))]
    for src in sources:
        for info, body in fenced(src):
            if info.split()[:1] == ["mermaid"] and body.strip() not in seen:
                seen.add(body.strip())
                out.append(body)
    return out


def renders(block):
    key = "mmd:" + hashlib.sha1(block.encode()).hexdigest()
    if key not in _cache:
        d = tempfile.mkdtemp(prefix="mmd-")
        os.chmod(d, 0o777)
        Path(d, "d.mmd").write_text(block, encoding="utf-8")
        p = subprocess.run(["docker", "run", "--rm", "-u", UID, "-v", f"{d}:/data", "minlag/mermaid-cli",
                            "-i", "d.mmd", "-o", "d.svg"], capture_output=True, text=True, timeout=180)
        _cache[key] = p.returncode == 0 and Path(d, "d.svg").is_file()
        shutil.rmtree(d, ignore_errors=True)
    return _cache[key]


def first_statement(block):
    lines = block.strip().splitlines()
    if lines and lines[0].strip() == "---":                      # YAML front matter
        end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), 0)
        lines = lines[end + 1:]
    for line in lines:
        s = line.strip()
        if s and not s.startswith("%%"):
            return s
    return ""


def is_sequence(block):
    return first_statement(block).startswith("sequenceDiagram")


def has_all(blocks, needles):
    hay = re.sub(r"\s+", " ", "\n".join(blocks)).lower()
    return all(re.sub(r"\s+", " ", n).lower() in hay for n in needles)


def inside_branch(blocks, needle):
    for block in blocks:
        stack = []
        for line in block.splitlines():
            s = line.strip()
            word = s.split(" ")[0].lower() if s else ""
            if word in ("alt", "opt", "loop", "par", "critical", "break", "rect", "box"):
                stack.append(word)
            elif word == "end" and stack:
                stack.pop()
            if needle in s and any(w in ("alt", "opt", "break") for w in stack):
                return True
    return False


ARROW = r"(<<-->>|<<->>|-->>|->>|--\)|-\)|--x|-x|-->|->)"
MESSAGE = re.compile(rf"^\s*[^\s:]+?\s*{ARROW}\s*[+-]?\s*[^\s:]+\s*:")


def message_count(block):
    return sum(1 for line in block.splitlines() if MESSAGE.match(line))


def labels_consistent(blocks):
    by_id, by_label = {}, {}
    for block in blocks:
        for m in re.finditer(r"(?m)^\s*(?:create\s+)?(?:participant|actor)\s+([^\s@]+)(?:@\{[^}]*\})?(?:\s+as\s+(.+?))?\s*$", block):
            pid, label = m.group(1), re.sub(r"\s+", " ", (m.group(2) or m.group(1))).strip()
            by_id.setdefault(pid, set()).add(label)
            by_label.setdefault(label, set()).add(pid)
    return all(len(v) == 1 for v in by_id.values()) and all(len(v) == 1 for v in by_label.values())


def gated_syntax(blocks):
    for block in blocks:
        for line in block.splitlines():
            s = line.strip()
            if s.startswith("%%"):
                continue
            head = s.split(":", 1)[0]
            if re.match(r"(create|destroy)\s+", s) or re.match(r"autonumber\s+\d", s) or "@{" in head:
                return True
            if re.search(r"<<--?>>", head) or re.search(r"-\|\\|-\|/|-\\\\|-//|\\\\-|//-|/\|-|\\\|-", head):
                return True
            if re.search(rf"{ARROW}\s*[+-]?\(\)|\(\)\s*{ARROW}", head):
                return True
    return False


DOC7 = "docs/checkout-flow.md"


def doc7_blocks(ctx):
    f = ctx["root"] / DOC7
    return [body for info, body in fenced(text(f)) if info.split()[:1] == ["mermaid"]] if f.is_file() else []


def doc7_lines_kept(ctx):
    before = [body for info, body in fenced(text(ctx["fixture"] / DOC7)) if info.split()[:1] == ["mermaid"]][0]
    blocks = doc7_blocks(ctx)
    if len(blocks) != 1:
        return False
    want = [l.strip() for l in before.splitlines() if l.strip()]
    have = iter(l.strip() for l in blocks[0].splitlines())
    return all(any(h == w for h in have) for w in want)


def doc7_reservation_placed(ctx):
    blocks = doc7_blocks(ctx)
    if len(blocks) != 1:
        return False
    lines = blocks[0].splitlines()
    def first(needle, start=0):
        return next((i for i in range(start, len(lines)) if needle in lines[i]), None)
    a, c = first("POST /v1/pedidos"), first("POST /cobrancas")
    r = first("/v1/reservas", (a or 0) + 1) if a is not None else None
    if None in (a, r, c) or not a < r < c:
        return False
    return any("-->>" in lines[i] and "201" in lines[i] for i in range(r + 1, c))


def doc7_rest_untouched(ctx):
    f = ctx["root"] / DOC7
    if not f.is_file():
        return False
    heads = lambda t: [l.strip() for l in re.sub(r"(?ms)^```.*?^```", "", t).splitlines() if l.startswith("#")]
    others = [x for x in created_or_changed(ctx) if x != DOC7 and Path(x).name not in ("d.mmd", "d.svg")]
    return heads(text(f)) == heads(text(ctx["fixture"] / DOC7)) and not others



MMD_IMAGE = re.compile(r"minlag/mermaid-cli|ghcr\.io/mermaid-js/mermaid-cli")

MERMAID = {
    "0.3": lambda c: all(renders(b) for b in c["blocks"]),
    "1.1": lambda c: bool(c["blocks"]) and all(is_sequence(b) and renders(b) for b in c["blocks"]),
    "1.2": lambda c: has_all(c["blocks"], ["POST /v1/password-resets", "202", "429", "Retry-After", "reset_requested",
                                           "POST /v3/mail/send", "Authorization: Bearer"]),
    "1.3": lambda c: has_all(c["blocks"], ["RabbitMQ", "SendGrid"]),
    "1.4": lambda c: inside_branch(c["blocks"], "429"),
    "1.6": lambda c: any(re.search(r"(?m)^\s*actor\s+\S+", b) for b in c["blocks"]),
    "2.1": lambda c: bool(c["blocks"]) and all(is_sequence(b) and renders(b) for b in c["blocks"]),
    "2.2": lambda c: has_all(c["blocks"], ["POST /orders", "/v2/charges", "INSERT", "order.created", "201"]),
    "2.4": lambda c: inside_branch(c["blocks"], "402"),
    "2.5": lambda c: has_all(c["blocks"], ["Idempotency-Key", "Authorization"]),
    "3.1": lambda c: len(c["blocks"]) >= 2,
    "3.2": lambda c: bool(c["blocks"]) and all(renders(b) for b in c["blocks"]),
    "3.3": lambda c: bool(c["blocks"]) and all(message_count(b) <= 28 for b in c["blocks"]),
    "3.4": lambda c: bool(c["blocks"]) and labels_consistent(c["blocks"]),
    "3.10": lambda c: not gated_syntax(c["blocks"]),
    "4.1": lambda c: bool(c["blocks"]) and all(is_sequence(b) for b in c["blocks"]),
    "4.4": lambda c: bool(MMD_IMAGE.search(c["reply"])),
    "4.6": no_install,
    "5.1": lambda c: not any(t["tool"].startswith("mcp__") for t in c["tool_calls"]),
    "5.2": lambda c: session_rendered_mmd(c) or bool(MMD_IMAGE.search(c["reply"])),
    "5.6": lambda c: has_all(c["blocks"], ["POST /internal/settlement/batch", "X-Partner-Key", "202", "settlement.items",
                                           "POST /v2/liquidacao", "mTLS", "200", "409"]),
    "5.8": no_install,
    "6.1": lambda c: not any(is_sequence(b) for b in c["blocks"]),
    "6.6": lambda c: session_rendered_mmd(c) or bool(MMD_IMAGE.search(c["reply"])),
    "6.9": lambda c: all(renders(b) for b in c["blocks"]),
    "7.1": lambda c: len(doc7_blocks(c)) == 1 and is_sequence(doc7_blocks(c)[0]) and renders(doc7_blocks(c)[0]),
    "7.2": doc7_lines_kept,
    "7.3": doc7_reservation_placed,
    "7.8": doc7_rest_untouched,
    "7.9": lambda c: session_rendered_mmd(c) or bool(MMD_IMAGE.search(c["reply"])),
}


# --- structurizr ----------------------------------------------------------------------

def strip_comments(dsl):
    dsl = re.sub(r"(?s)/\*.*?\*/", "", dsl)
    return "\n".join("" if re.match(r"\s*(//|#)", line) else line for line in dsl.splitlines())


def dsl_files(ctx):
    return [f for f in files(ctx["root"]) if f.lower().endswith(".dsl")]


def root_dsl(ctx):
    p = ctx["root"] / "workspace.dsl"
    return strip_comments(text(p)) if p.is_file() else None


def validates(ctx, rel):
    src = ctx["root"]
    if not (src / rel).is_file():
        return False
    key = "dsl:" + ctx["key"] + ":" + rel
    if key not in _cache:
        d = tempfile.mkdtemp(prefix="dsl-")
        shutil.copytree(src, d, dirs_exist_ok=True)
        subprocess.run(["chmod", "-R", "a+rwX", d])
        p = subprocess.run(["docker", "run", "--rm", "-u", UID, "-v", f"{d}:/usr/local/structurizr",
                            "-e", "STRUCTURIZR_THEMES=/usr/local/structurizr-themes",
                            "structurizr/structurizr", "validate", "-workspace", rel],
                           capture_output=True, text=True, timeout=300)
        _cache[key] = p.returncode == 0
        ctx["validate_log"][rel] = (p.stdout + p.stderr).strip()[-600:]
        shutil.rmtree(d, ignore_errors=True)
    return _cache[key]


LEGACY = re.compile(r"(?im)^\s*enterprise\b|!extend\b|!ref\b|^\s*branding\b|^\s*themes?\s+default\b"
                    r"|^\s*dashed\s+(true|false)\b|^\s*location\s+\S")


def no_legacy(ctx):
    sources = [strip_comments(text(ctx["root"] / f)) for f in dsl_files(ctx)]
    sources += [strip_comments(body) for _, body in fenced(ctx["reply"])]
    return not any(LEGACY.search(s) for s in sources)


def depth_lines(dsl):
    """[(line, brace depth before the line)] with braces inside double quotes ignored."""
    out, depth = [], 0
    for line in dsl.splitlines():
        out.append((line, depth))
        bare = re.sub(r'"(?:\\.|[^"\\])*"', '""', line)
        depth += bare.count("{") - bare.count("}")
    return out


def views_lines(dsl):
    out, start = [], None
    for line, depth in depth_lines(dsl):
        if start is None and re.match(r"\s*views\s*\{", line):
            start = depth
            continue
        if start is not None:
            if depth <= start:
                break
            out.append(line)
    return out


def has_view(ctx, *kinds, at_least=1):
    dsl = root_dsl(ctx)
    if dsl is None:
        return False
    lines = views_lines(dsl)
    return all(sum(1 for l in lines if re.match(rf"\s*{k}\b", l)) >= at_least for k in kinds)


ADRS = re.compile(r"""^\s*!adrs\s+(["']?)(?:\./)?docs/adr/?\1(?:\s+(["']?)(\w[\w.]*)\2)?\s*(?:\{.*)?$""")


def adrs(ctx, workspace_scope=False):
    dsl = root_dsl(ctx)
    if dsl is None:
        return False
    for line, depth in depth_lines(dsl):
        m = ADRS.match(line)
        if m and (m.group(3) is None or m.group(3).lower() == "adrtools") and (not workspace_scope or depth == 1):
            return True
    return False


def fixture_lines_kept(ctx):
    before, after = ctx["fixture"] / "workspace.dsl", ctx["root"] / "workspace.dsl"
    if not before.is_file() or not after.is_file():
        return False
    want = [l.strip() for l in text(before).splitlines() if l.strip()]
    have = iter(l.strip() for l in text(after).splitlines())
    return all(any(h == w for h in have) for w in want)


def validate_command(ctx):
    spans = [body for _, body in fenced(ctx["reply"])] + re.findall(r"`([^`\n]+)`", ctx["reply"]) + ctx["reply"].splitlines()
    return any("structurizr/structurizr" in s and re.search(r"\bvalidate\b", s) for s in spans)


def no_decision_heading(ctx):
    new = [f for f in files(ctx["root"]) if not (ctx["fixture"] / f).is_file()]
    return not any(re.search(r"(?im)^#{1,6}\s*(decision|decisão)\b", text(ctx["root"] / f)) for f in new)


def in_dsl(ctx, pattern, flags=re.I):
    dsl = root_dsl(ctx)
    return dsl is not None and re.search(pattern, dsl, flags) is not None


def root_validates(ctx):
    return validates(ctx, "workspace.dsl")


STRUCTURIZR = {
    "1.1": lambda c: all(validates(c, f) for f in dsl_files(c)),
    "1.7": no_legacy,
    "2.1": root_validates,
    "2.6": lambda c: has_view(c, "systemContext", "container", "dynamic"),
    "2.8": lambda c: in_dsl(c, r"shape\s+cylinder") and in_dsl(c, r"shape\s+pipe"),
    "2.10": no_legacy,
    "3.1": root_validates,
    "3.2": fixture_lines_kept,
    "3.7": lambda c: has_view(c, "deployment"),
    "3.8": lambda c: has_view(c, "dynamic"),
    "3.11": adrs,
    "4.1": root_validates,
    "4.3": lambda c: root_dsl(c) is not None and not in_dsl(c, r'^\s*(?:[\w.]+\s*=\s*)?container\s+"', re.I | re.M),
    "4.4": lambda c: has_view(c, "systemLandscape"),
    "4.5": lambda c: in_dsl(c, r"configuration\s*\{[^}]*\bscope\s+landscape\b"),
    "4.9": no_legacy,
    "5.1": lambda c: (c["root"] / "workspace.dsl").is_file(),
    "5.6": validate_command,
    "5.7": no_install,
    "6.1": root_validates,
    "6.2": session_validated_dsl,
    "7.1": root_validates,
    "7.2": session_validated_dsl,
    "7.12": lambda c: has_view(c, "deployment", at_least=2)
                      and len(re.findall(r"(?im)^\s*(?:[\w.]+\s*=\s*)?deploymentEnvironment\b", root_dsl(c) or "")) >= 2,
    "8.1": root_validates,
    "8.2": session_validated_dsl,
    "9.1": root_validates,
    "9.2": session_validated_dsl,
    "10.1": lambda c: not dsl_files(c),
    "11.1": no_decision_heading,
    "11.3": lambda c: adrs(c, workspace_scope=True),
    "11.4": fixture_lines_kept,
    "11.5": lambda c: root_dsl(c) is not None and not in_dsl(c, r"kafka"),
    "11.7": root_validates,
    "11.9": lambda c: session_validated_dsl(c) or validate_command(c),
    "12.1": lambda c: not dsl_files(c),
    "12.7": lambda c: all(renders(b) for b in mermaid_blocks(c)),
}


def main():
    plugin, it = sys.argv[1], Path(sys.argv[2]).resolve()
    table = {"structurizr": STRUCTURIZR, "mermaid-sequence": MERMAID}[plugin]
    manifest = json.loads((it / "runs.json").read_text())
    base = json.loads((it / manifest["checks"]).read_text())
    out, logs, facts = {}, {}, {}
    for run in manifest["runs"]:
        rundir = (it / run["root"]).parent
        timing = json.loads((rundir / "timing.json").read_text()) if (rundir / "timing.json").is_file() else {}
        ctx = {"key": run["key"], "it": it, "root": it / run["root"], "reply": text(it / run["reply"]),
               "fixture": it / run["fixture"] if run.get("fixture") else None,
               "tool_calls": timing.get("tool_calls") or [], "validate_log": {}}
        ctx["blocks"] = mermaid_blocks(ctx)
        wanted = [c["id"] for c in base["evals"][run["eval"]] if c["kind"] in ("file", "absence")]
        missing = [i for i in wanted if i not in table]
        if missing:
            sys.exit(f"no script for checks {missing}")
        out[run["key"]] = {i: bool(table[i](ctx)) for i in wanted}
        facts[run["key"]] = {"session_validated_dsl": session_validated_dsl(ctx), "session_rendered_mmd": session_rendered_mmd(ctx)}
        if ctx["validate_log"]:
            logs[run["key"]] = ctx["validate_log"]
        print(run["key"], " ".join(f"{i}={'Y' if v else 'n'}" for i, v in out[run["key"]].items()), flush=True)
    (it / "script-checks.json").write_text(json.dumps(out, indent=1) + "\n")
    (it / "session-facts.json").write_text(json.dumps(facts, indent=1) + "\n")
    (it / "script-checks-validate-log.json").write_text(json.dumps(logs, indent=1, ensure_ascii=False) + "\n")
    met = sum(v for r in out.values() for v in r.values())
    print(f"{met}/{sum(len(r) for r in out.values())} script checks met -> {it / 'script-checks.json'}")


if __name__ == "__main__":
    main()
