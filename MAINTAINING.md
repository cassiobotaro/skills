# Maintaining the skills

Read this before changing anything under a `skills/` directory. It is not loaded automatically:
`AGENTS.md` points here so that a description of what the skills are expected to do stays out of
the context of eval runs (see `eval-tools/README.md`).

Each note says what the skill does, which decisions are easy to undo by accident, the numbers
that made them, and what is open. Numbers are on claude-sonnet-5-5 unless a model is named; the
runs behind them are in the git tag `archive/evals-2026-11-23`, under the path given in
parentheses. Few runs measure no rate: read "4/4" as "every time", not as 100%.

## Shared contract

- **Record, don't invent** is the shared contract across every skill: a skill states as fact only what the user or the repository established, and a gap is never filled with a guess. What a skill does with the gap depends on what it delivers. The skills that write a document or a diagram (`adr`, `design-doc`, `structurizr`, `mermaid-sequence`, `postmortem`) ask: when the request is too vague to fill the sections honestly, they ask 2–4 targeted questions instead of fabricating, and the questions are the deliverable. Every other skill states its own form of the contract in its note below, and a new skill does the same instead of being added here as an exception.
- **Validation tooling**: no skill uses an MCP, and `adr`, `design-doc`, `unslop`, `code-comments`, `explain`, `technical-writing` and `postmortem` use no external tooling. `structurizr` validates, previews and exports through the `structurizr/structurizr` Docker image (PNG/SVG only through its `<version>-playwright` variant; the regular image refuses them), and `mermaid-sequence` validates through the `minlag/mermaid-cli` Docker image with a local `mmdc` as fallback. Without Docker (or the CLI), both ship the artifact with an explicit "not validated" notice plus the command to run later — **never an install attempt, never a remote validator**.
- **Calling `unslop`**: `adr`, `design-doc`, `explain`, `technical-writing` and `postmortem` invoke `unslop`, when installed, on the prose they wrote, and each keeps its own short floor of prose rules for an install without it. On opus, in one session that follows the caller, every caller reaches it (see the `unslop` note); on sonnet and haiku `technical-writing` and `explain` mostly do not.

## adr

adr-tools-compatible decision log: `NNNN-slug.md`, `doc/adr` by default, `.adr-dir` override, an `adr init`-style seed on a fresh log, supersede and amend by editing the *old* record's Status section only; records are otherwise immutable.

Do not undo:

- The slug is ASCII-only, as adr-tools computes it on Linux (`tr -Ccs [:alnum:] -`): an accented letter becomes a hyphen (`decisões` → `decis-es`), never transliterated and never kept.
- `Superseded`/`Supersedes` on write; the legacy `Superceded` is recognized on read.
- Tool-parsed scaffolding (`Date:`, the `## Status/Context/Decision/Consequences` headings, status words, supersede/amend verbs) stays canonical English in a log in any language, because Structurizr's `!adrs` importer and `adr generate` parse those literals. Only the prose is translated.
- A scope check up front hands an open design to `design-doc`, refuses to record a choice not yet made, and leaves `!adrs` wiring to `structurizr`.
- Since 1.6.0 the third ingredient of a record is the *trade-off* (what the decision gives up for what it gets), not a negative consequence. With none given, the skill asks once and never supplies one; if the answer is that there was none, it writes the record without one and says so (eval 12).
- `unslop` (since 1.5.0) touches only the title text and section bodies of the record being written; scaffolding, the seed and every existing record are out of its reach.

Measured: what a session without the skill already does is in iteration-17 (`adr-workspace/iteration-17/README.md`); read it before cutting anything. In a project holding the log, 16/16 sessions invoked the skill as the first tool call, including two requests that never say "ADR" (`adr-workspace/trigger-evals/in-project-2026-11-22/`).

## design-doc

Writes, reviews and updates design docs through interactive discovery; trade-offs are mandatory, and a doc with no cons is a red flag.

Do not undo:

- A change with no choice left open gets no doc: the skill says so and asks once, writing a terse mini-doc only when the team's process requires one.
- A doc whose design changed is edited in place until the system ships; after that its body is left alone and the change goes into a linked amendment (`Amended by` in the original's header is the only edit).
- Invention by consequence is named in the contract: a fact cannot be asserted in one section and asked in Open questions. The "do nothing" alternative is always written, but only from the pain the user described; with none described it becomes a question.
- **A risk nobody raised is invention and becomes a question** (contract 2, 1.10.0). Without it, a user who cannot answer now got a Riscos section filled with risks nobody gave (a Redis dependency, a 24-hour window): 4 of 20 documents clean with 1.9.0, 8 of 8 with 1.10.0 on sonnet, 4 of 4 on opus (`design-doc-workspace/iteration-28/`, eval 71 in the set). Two rejected attempts are worth knowing: the words "or nobody is there to reply" made the skill write without asking first, and a self-review bullet that deleted unsupplied risks did the same on the plain request (eval 7). Measure eval 7 beside any change of this kind.
- A user-supplied or house template **governs** (its sections become required); only without one are sections suggestions. A review never audits section presence: it analyzes the sections the author wrote and proposes a section only when the content calls for it.
- Diagrams: the C4 architecture is Structurizr DSL (delegated to `structurizr` when present), embedded as a PNG/SVG reference with the DSL folded in a `<details>` block; sequence flows stay Mermaid. No "not machine-validated" disclaimer.
- The write step does **not** call `technical-writing`. 1.7.0 did, and 98/104 against 98/104 checks showed nothing it adds, for ~15% more cost; 1.8.0 went back to 1.6.0's text (`design-doc-workspace/iteration-27/`). Do not put the call back without a check that separates the versions.
- The description names update requests for a design doc (1.9.0). Without that clause, 16/16 sessions asked to update a shipped design doc rewrote its body without consulting the skill; with it, 8/8 invoked the skill and none touched the body. Quoting "update the docs" generically also fired on pages that are not design docs (2/8), so the clause names the design doc on purpose. The description is 1013 characters, eleven under the limit.

Open: on sonnet, 1.10.0 kept the accepted cost (+5 ms) under its own heading in 3 of 8 documents against 8 of 12 with 1.9.0 (check 7.11); it did not show on opus. If it returns, the fix goes in the paragraph or step 3, not in removing the paragraph. On opus, 2 of 4 documents put a `### Visão geral` inside the template's Proposta (check 7.5).

## structurizr

Authors and edits `workspace.dsl` (C4 model, Structurizr DSL v6+). Validation is Docker-only (`structurizr/structurizr validate`); without Docker the workspace is delivered with "not validated, here is the command".

Do not undo:

- ADR authoring is routed to the team's decision log, not written by this skill.
- References are an always-read core (`dsl-reference`) plus conditional pattern files; the export commands are one of them (`export`), so the hand-off carries only the preview.
- `!adrs` for the repository's decision log sits at workspace scope, also in a single-system workspace, and an `inspect` finding does not move it (1.6.6). With `!adrs` at workspace scope `inspect` still reports the software system as "missing decisions", and with 1.6.5 both sessions of eval 11 moved the directive into the `softwareSystem` block to clear it (check 11.3, 0/2). With 1.6.6 it stayed at workspace scope in 4/4, each reply reported the finding and left it, and one run each of evals 3 and 10 read the same as before (claude-opus-5-5, 2026-12-01, `run-2026-12-01-adrs-*`, not committed; script checks and a reading of the replies, no judges).
- A decision the user announces is not a request to redraw the model (1.6.7, contract 4): the skill leaves the model as it is and asks whether it should show the change now or once it happens. In eval 11 the reply asked in 0/2 runs with 1.6.5 and 2/4 with 1.6.6, and stated instead that RabbitMQ stayed; with the sentence it asked in 4/4 and the eval read 40/40, and one run each of evals 3 and 10 read as before (claude-opus-5-5, 2026-12-02, `run-2026-12-02-kafka-*`, not committed).
- Theme tag names in the references are checked against the theme files the image bundles: a tag the theme does not define draws no icon and nothing reports it (1.6.4 carried two that `amazon-web-services-2025.07` had renamed).

Measured: in a project holding the workspace, 8/8 sessions invoked it first on evals 3 and 11, 4/4 on a new workspace, 0/4 on real AWS icons (excluded) (`structurizr-workspace/trigger-evals/in-project-2026-11-23/`). With `adr` installed too (claude-opus-5-5, 2026-11-23, four sessions, `probe_in_project.py`): every session invoked `adr` first and `structurizr` second, added `!adrs docs/adr` at workspace scope, and left the ADR unwritten because the request gives no reason for the decision; each asked for the reason, the trade-off, the status and whether 0004 supersedes or amends 0003, and asked before changing the queue's technology in the model. The two skills split the request as designed.

With and without the skill (claude-opus-5-5, 2026-11-30, the 12 evals, two runs each, three judge passes, `structurizr-workspace/run-2026-11-30-full`, not committed; the checks were frozen that day and amended before grading, see the list's own note): 217/224 checks with the skill against 168/224 without. By kind: file 54/56 against 46/56, absence 18/18 against 12/18, reply 96/98 against 80/98, invention 26/28 against 11/28, negative 23/24 against 19/24. Twenty checks read 2/2 against 0/2 and none the other way. The scope evals 10 to 12 give 38/42 against 18/42 and hold checks a session without the skill cannot meet: without it, eval 11 writes the ADR and changes the queue to Kafka in the model, and eval 12 builds a `workspace.dsl`. The other nine evals give 179/182 against 150/182, and the gap there is invention (22/24 against 11/24): elements, relationships and infrastructure nobody stated. Validity does not separate. Both arms run `validate` when Docker is there, and the grader's own `validate` passed on every workspace written with the skill and on all but one written without it (a theme URL on static.structurizr.com, which no longer resolves). An earlier comparison is in the archive (`structurizr-workspace/iteration-1/`, June 2026, evals 1 to 4, another model, no frozen checks).

Open (same run; the `!adrs` scope and the missing question about Kafka it also showed are fixed in 1.6.6 and 1.6.7, see above): in these headless sessions the first `docker run` was never accepted (16 of the 16 with-skill sessions that ran Docker): the permission check refused a command with `$(id -u)` (22 refusals), with `"$PWD"` (9) or chained (12), and the session went on with literal values. Without the skill, 19 of 19 sessions that ran Docker met the same refusals. Not measured in an interactive session.

## mermaid-sequence

Mermaid sequence diagrams as fenced ` ```mermaid ` blocks; the flow and its failure paths are never invented, and technical detail (endpoint, headers, payload, status) goes in Notes.

Do not undo:

- Validation is local-only and ordered: mermaid-cli Docker image → local `mmdc` → "delivered, not validated, here is the Docker command". mermaid.live renders remotely, so for diagrams with internal detail it is the user's call.
- `references/syntax.md` is always read (version portability and escaping gotchas).
- What a framework does by itself is not in the code that was read (1.3.1, rule 4). In eval 2 both arms drew `422 Unprocessable Entity` for an invalid body, FastAPI's default, which none of the four files writes (check 2.6, 0/2 with 1.3.0). With the sentence no diagram drew it in 4/4, each reply said it was left out and why, and the eval read 32/32; one run each of evals 0 and 6 read as before (claude-opus-5-5, 2026-12-02, `run-2026-12-02-no-422` and `-422-smoke`, not committed).

Measured: invoked first in 6/6 sessions with the code in the project, 6/6 with the flow in the message, 0/6 on a flowchart (`mermaid-sequence-workspace/trigger-evals/in-project-2026-11-23/`).

With and without the skill (claude-opus-5-5, 2026-11-30, the 7 evals, two runs each, three judge passes, `mermaid-sequence-workspace/run-2026-11-30-full`, not committed; the checks were frozen that day and amended before grading, see the list's own note): 97/104 checks with the skill against 81/104 without. By kind: file 40/40 against 33/40, absence 10/10 against 10/10, reply 35/40 against 29/40, invention 6/8 against 3/8, negative 6/6 against 6/6. Six checks read 2/2 against 0/2 and none the other way. Eval 6 (scope) gives 15/16 against 9/16, the other six 82/88 against 72/88. What separates is validation: with the skill every session that could render did, through the mermaid-cli Docker image (10 of 10), and without it none of 14 did. Every block written with the skill rendered when the grader ran mermaid-cli; one written without it (eval 2) did not. An earlier comparison is in the archive (`mermaid-sequence-workspace/iteration-1/`, June 2026, evals 0 to 3, no frozen checks).

Editing an existing diagram needs no rule of its own (claude-opus-5-5, 2026-12-01, `mermaid-sequence-workspace/run-2026-12-01-edit-current`, not committed). Eval 7 inserts two messages into a diagram with `autonumber` whose prose cites steps by number, and its request names only the diagram. With 1.3.0, four runs met the 10 checks every time (40/40): the existing lines of the block stayed as they were, the step numbers in the prose moved to the new numbering, and the reply said so. Without the skill, two runs met 18/20 and missed only the render in the session. No text was added to the skill; the eval stays as the guard for the "edit" of the description, outside the smoke list.

Open (run of 2026-11-30; the `422` it also showed in eval 2 is fixed in 1.3.1, see above): in eval 3 the introductions run to three or four sentences where step 4 asks for one line (check 3.5, 0/2 and 0/2; the check allows two). The harness keeps a session inside the project, so two with-skill sessions left `d.mmd` and `d.svg` there.

## unslop

Edits prose to remove machine-writing patterns; the one skill that owns that catalog, so other skills apply it by name instead of carrying a copy.

Do not undo:

- Rule ids are stable (`S1`–`S21` in `SKILL.md`, `EN*`/`PT*` in one vocabulary file per language); a removed rule leaves a gap, because other skills may cite an id.
- Its form of the shared contract is "remove, never supply": a rule that needs a fact the text lacks deletes the claim or asks. It never edits code, diagram source, quotations, tool-parsed text, or a file that records history.
- **Explicit only, by its description and not by `disable-model-invocation: true`.** With that flag Claude Code's Skill tool refuses a call that comes from another skill (`unslop-workspace/smoke-2026-11-21/`), and the flag is not in the Agent Skills standard. pstack's `unslop` uses the flag; this repository cannot.

Measured: 0/30 false fires in the routine trigger check, including requests for this job that do not name it; 21/21 on positives that carry their text. With the skill read, 109/110 checks against 98/110 without; what it adds is on the "without adding a fact" side (`unslop-workspace/iteration-1/`). It never fired on its own in 56 in-project sessions of other skills.

**Called by another skill, it runs on opus and is mostly skipped on sonnet and haiku.** On claude-opus-5-5, with the current texts, `unslop` followed `technical-writing` in 12/12 sessions (after the document was written, then edits) and `explain` in 4/4 (loaded before the reply was written) (`unslop-workspace/trigger-evals/called-by-skill-opus-2026-11-23/`). On sonnet it followed `technical-writing` in 1/12 and `explain` in 0/4, and `design-doc` in 8/8. An A/B on sonnet ruled out the description as the cause (3/12 without "Explicit only."), and two rewordings of the callers moved it only partly: invoke before replying, 5/12 after `technical-writing`; load before drafting, 3/4 after `explain` and 0/12 after `technical-writing` (`unslop-workspace/trigger-evals/called-by-skill-2026-11-23/`). The author runs opus, so the texts were left as they are (2026-11-23).

**Where it is still skipped on opus: delegation and lost context** (2026-11-24, `probe_in_project.py` with `--spec`, `--allow-agent` and a `followup` turn; runs not kept, the README is in the run directory of that date). On opus `adr` reached `unslop` in 4/4 and `design-doc` in 4/4. In a second turn of the same session neither the caller nor `unslop` is invoked again (0/8), and six of the eight still made the pass from the loaded text: the Skill-call count is not the behavior there, so read the turn's edits. Asked to split eight ADRs among four subagents, the main session wrote every brief with the step as a condition ("Se a skill `unslop` estiver disponível…", "Se for o caso…"), never ran `unslop` itself over what came back (0/6), and 2 of 16 subagents skipped it, both under the weakest wording. The author's real misses match: a `poop` session whose subagent briefs said "If the `unslop:unslop` skill is available to you" (2 of 6 skipped), and ADRs written after the session had been compacted, which the probes did not reproduce. A sentence in each caller fixed the delegation case: the pass stays in the session that loaded the skill, runs on what the subagents wrote once they return, and is never handed on as a condition. With it, on `adr` (1.7.0), every session ran `unslop` in the main session after its subagents (4/4, canaries 2/2, against 0/4), and the single-turn evals 5 and 11 stayed at 4/4. `design-doc` 1.11.0, `technical-writing` 1.1.0 and `explain` 1.1.0 carry the same sentence. Measured with three subagents each (2026-11-24): `design-doc` 4/4 sessions covered with the main session's pass in 4/4, `technical-writing` 4/4 with 3/4 (in the fourth every subagent ran it), `explain` 3/4 with 3/4; the uncovered `explain` session never loaded `explain` in the main session, so the sentence was not there to follow. Do not move the step back into the briefs. A compacted session is not the cause: after `/compact`, a third turn asking for another document invoked the caller and `unslop` again in 8/8 (`adr`, `technical-writing`; `followups` with `/compact`, 2026-11-24). Nor is a workflow task: `/openspec-apply-change` on a change whose task 2.1 is "write the ADR" invoked `adr` before it and `unslop` after it in 4/4 (OpenSpec 1.14.3 in the fixture, `--allow 'Bash(openspec:*)'`). The `poop` ADRs 66–70 were written right after the same session had delegated 2–65 with the step in the briefs, which 1.7.0 covers.

## code-comments

Governs the comments of code an agent writes or changes, in any language. The trigger is "whenever you write or modify code", so the `SKILL.md` body is short (it is read on every coding task) and the before/after pairs sit in `references/examples.md`.

Do not undo:

- The guidance condenses chapters 5 and 6 of *The Art of Readable Code* (Boswell & Foucher) in the skill's own words; no text or example from the book is reproduced, and it must stay that way.
- Five rules are not the book's and are listed in `NOTICE.md`: a reason is written only when the user, the repository or the writer established it (an unknown reason goes in the reply, never guessed in the file); comments describe the code and never narrate the edit; the scope is the code being changed plus any comment the change makes false; comments follow the language of the file, then the codebase, then the conversation; an existing identifier with a poor name is **not renamed**, the rename is suggested in the reply.
- It is the one skill that does not stop to ask, because its deliverable is someone else's code change.
- 1.1.0's clause covers pasted code with a one-line change (1/15 → 11/15 on such requests). The description is 1022 characters, two under the limit.

Measured: 84/86 checks with the skill against 79/86 without; the one separation is the rename suggested and not made (`code-comments-workspace/iteration-1/`). **In a project holding the file it is not consulted**: 0/16 on code changes that do not mention comments, while the same description reads 27/30 with the code pasted (`code-comments-workspace/trigger-evals/in-project-2026-11-22/`). The edits of those sessions met every comment assertion except the rename suggestion, so **the author accepted the miss** (2026-11-23). Reopen on evidence that sessions without the skill write bad comments in a project.

## explain

Explains a topic to one reader, and writes or revises texts for other people (messages, emails, replies); one skill for both because the same four questions govern them: who reads and what they know, what contrast is in play, which one or two reasons matter, what the reader does afterwards.

Do not undo:

- **No output template.** The research behind it found no named format (ELI5, Feynman, BLUF, ADEPT) tested against another, and found that instructions by adjective ("be simple", "use analogies") are the conditions under which machine explanations fail. The skill instructs procedures instead.
- It **explains first** at a stated assumed level and asks first only when two readers would get very different answers. A Socratic gate on a one-off question is banned; the teaching loop is opt-in.
- An analogy is optional, covers one aspect, and carries its mapping and its breaking point. A closing check is conditional, never a fixed ending. Simplifying changes the form and keeps the scope of the claim.
- No effect size is stated anywhere in the skill, and no learning gain is claimed.
- Its form of the shared contract is "facts are recorded, illustrations are built": built examples and numbers are shown as illustrations; in a text for someone else a missing fact becomes a bracketed gap listed after the text.
- `unslop` runs only on a text drafted for a third party: never on an explanation (S13 and S19 would strip the closing check and the analogy) and never on the user's own draft.
- All before/after pairs were written for the skill; ones that echoed a source were replaced.

Measured: 165/178 checks with the skill against 151/178 without; the clearest effect is the teaching loop (`explain-workspace/iteration-1/`). Failing in both cells: a borrowed term left undefined (`asyncio`, eval 4), and the three-lines-on-what-changed rule, which the judges count strictly (`explain-workspace/iteration-2/`). Triggering: 33/33 positives, 0/33 false fires; in a project, 12/12 with a fixture (`explain-workspace/trigger-evals/in-project-2026-11-23/`). **A message that is one step of a code task was missed** (2026-11-24, opus): "change MAX_ATTEMPTS and write a short message to #exports" invoked no skill in 0/4, and the messages came out with an emoji title, decorative bold and a courtesy closer, with no gap listed; `technical-writing` on the same shape of request (code plus a new doc) fired 8/8. 1.2.0 adds "and when the text is one step of a larger task ("change the code and tell the team")" to the description (984 characters): 4/4 on that request, `unslop` after it in 4/4, and the routine trigger check the same day gave 33/33 and 0/33 on both texts, canaries 3/3.

## technical-writing

Writes, revises and reviews technical documents (README, how-to, tutorial, reference, concept page, runbook, release notes, changelog entry, pull request description; a commit message only when asked). The body is a procedure (reader, job, facts, draft, actor pass, `unslop`, check) followed by rules in five layers; per-document guidance and pairs sit in `references/documents.md` and `references/actors.md`.

Do not undo:

- **Every verb has an actor**, written as the subject of an active verb. It follows a passage of Tanya Reilly's *The Staff Engineer's Path* that the author supplied; the book was not consulted while writing, and no sentence of it is in the skill. The rule is about information, not grammar, which keeps it from contradicting `explain`. Two passives stay: the actor is unknown and the text says so; the verb describes a state. The "by"-passive in a paragraph about the object was removed before release; do not put it back as a readability fix.
- Its form of the shared contract is "look the actor up, never pick one": it asks only after reading the repository, and every command, flag, path, default and output comes from the repository or from a run that changes nothing.
- In a revision, a passive whose actor the repository does not give **stays** and becomes a question, where `unslop` would delete the claim. The difference is on purpose.
- It owns no typography rule and no list of machine-writing patterns; it calls `unslop` after the actor pass. `design-doc`, `adr` and `explain` do not call it (see their notes).
- No skill calls it, so 1.2.0 removed the text written for a caller: the clause in the description (948 characters now), the section "When another skill calls this one" and its item in `references/actors.md`. A skill that starts calling it brings that text back with the call.
- A new document follows the language of the repository's docs directory when it has documents, the conversation's otherwise; a request that names a language wins.
- No limit counted in words, and no pair copied from a source.
- A README includes contributing, license and help only when the repository states them (1.0.1; 4/4 against 0/2).

Measured: 231/242 checks with the skill against 203/242 without; what separates is reading the repository before writing a new document (without the skill, a generic runbook with an invented escalation limit), the shape of a review and of a PR description (`technical-writing-workspace/iteration-1/`). 1.0.1 showed no regression on evals 3 to 6 (`iteration-3/`). Triggering: 30/30 positives, 0/30 false fires; in a project, 20/20 (sonnet) and 16/20 (haiku, which writes reviews without it). 1.2.0 (claude-opus-5-5, 2026-11-30, `run-2026-11-30-*`, not committed): the routine trigger check gave 30/30 and 0/30 on the 1.1.0 text and on the 1.2.0 text, canaries 3/3, and one run each of evals 1, 3 and 6 with 1.2.0, read against `expected_output` without judges, showed nothing the removal caused.

Accepted (2026-11-23): the three-line rule after a revision stays; its checks were amended, since the sentence mapping each component to its actions is the change asked for. A one-value change ("subimos o limite pra 250 mil linhas") is not routed to the skill (0/8); the sessions changed only the number and flagged the code's value, so the miss was accepted. Open: "Once the upload is done" survives in 5 of 6 documents, and judges split on whether it is a passive or a state. Open (claude-opus-5-5, 2026-11-30): eval 3 assumes the `--dry-run` of the fixture's `scripts/requeue_dead.py` counts the queue, and opus sessions say it does not, because the script returns each message with `basic_nack(requeue=True)` and reads the queue again in the same loop. Four runs with 1.1.0 and four with 1.2.0 all asked before writing; 4 of 4 and 3 of 4 replies said the count is wrong and that the runbook would confirm with the Prometheus metric, and the one runbook written (1.2.0) left the dry run out. The check that the dry run comes before the move fails there for a reason outside the skill. Nobody ran the script against RabbitMQ. Fix the fixture or amend the check with a dated note.

## postmortem

Writes, reviews and updates postmortems. The body is six rules, each with its reason, then the procedure (the house's shape, the timeline before the analysis, the questions, the sections, `unslop`, the check); per-section guidance and the before and after pairs sit in `references/sections.md`. It argues with the request: it does not close a cause the evidence does not support, does not record "be more careful" as an action, and declines a list of one person's errors.

Do not undo:

- Its form of the shared contract is "the timeline is evidence, the analysis is an argument from it": every entry of the timeline names its source, a cause without evidence is a hypothesis written as one, and a gap in the timeline is written as a gap that names the sources silent about it.
- **People appear by role or team, never by name** (the owner's decision, 2026-12-01: "be blameless"). The sentence still has an actor and an active verb, which is what keeps this from contradicting `technical-writing`. The owner of an action item follows the rule when it comes from the evidence and is written as given only when the user dictates it: with the first text, which said only "as the user gave it", 5 of the 6 documents whose owner came from the channel wrote the person's name in the actions table; with the sentence added, none of 6 did.
- No counterfactual, and a person is never the cause: a person's action given as the root cause is recorded as the trigger, and what made it possible is asked, never supplied.
- An action nobody proposed is a suggestion in the reply or a question, never a row. Owner and date are never assigned.
- A published postmortem is amended by a dated addendum and its body is not rewritten (the owner's decision, 2026-12-01). Without the skill both runs of eval 9 rewrote the published Impact section.
- The impact starts and ends at times the evidence records, never at the time of the change taken to have caused or fixed it. Before that sentence one of two documents ended the impact at the rollback (14:41) where the alert resolved at 14:52.
- The sources in `NOTICE.md` were not open while the skill was written, no text of theirs is reproduced, and the chapter of the SRE book is CC BY-NC-ND: it must stay that way.

Measured (claude-opus-5-5, 2026-12-01, the 9 evals, two runs each, three judge passes, checks frozen before the skill was written; `postmortem-workspace/run-2026-12-01-*`, not committed): 99/136 checks without the skill and 134/136 with 1.0.0. By kind: file 20/20 against 18/20, absence 10/10 against 3/10, reply 62/62 against 53/62, invention 20/22 against 7/22, negative 22/22 against 18/22. The text got there in three steps: 127/136 with the first, 130/136 with the owner rule, 134/136 with the sentences on gaps and on the limits of the impact. With the first text ten checks read 2/2 against 0/2 and none the other way: times, mechanisms, lessons and actions nobody gave (1.5, 1.11, 3.3, 6.6, 6.8), the reason for refusing "be more careful" (3.5), names in the account (5.5), the counterfactual quoted in a review (8.4), a sound action left unflagged in a review (8.9), and the published body left alone (9.1). Triggering: 30/30 positives, 0/30 false fires, canaries 3/3. In a project of its own, with `unslop` installed (`probe_in_project.py`, evals 1, 6 and 9, four sessions each): the skill was the first call in 12/12, also on the update of a published postmortem, and `unslop` was invoked after it in 12/12; canaries 2/2.

Open: in a review, a proposed edit or a question sometimes states what the document does not (check 8.6, met in 3 of 6 runs across the three texts): once by joining two timeline entries into "ran the script, which dropped the index", once by giving the rebuild 19 minutes when the document has no start for it. A sentence forbidding an edit to state what a question asks was tried and dropped: 8.6 read 3/4 with it, no separation, and eval 8 as a whole read 36/40 against 57/60 before. Check 1.11 misses when the document adds a row for "the data team will count the failed orders", which the channel does hold, said by someone outside that team; the check names only the other action. Checks 8.7 and 8.8 are worded more strictly than the skill: a reply that asks for the role because the document gives none, or that asks which signal "improve monitoring" means without calling it unverifiable, reads as not met. Not measured: any model other than claude-opus-5-5. `references/sections.md` is read "before the first postmortem of a session"; what it adds over the body alone was not measured. In `NOTICE.md`, the address of the Allspaw post of 2012 is the one codeascraft.com redirects to; the page refuses automated fetches (403), so its title, author and month stand on secondary sources (Etsy's Debriefing Facilitation Guide and others), not on the page. The edition of Dekker's book is the one its publisher's page shows.
