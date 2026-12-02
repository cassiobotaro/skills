# The sections, and the sentences that resist

What each section of a postmortem holds, and before and after pairs for the four places
where a draft goes wrong. A house template overrides the list of sections and their
order (rule 6 of `SKILL.md`). Every pair was written for this skill.

## Contents

- The sections
- The role in place of the name
- The counterfactual
- The cause
- The action item
- The addendum

## The sections

**Header.** Title with the date of the incident, status (draft, in review, published),
and the author when the user named one. A preliminary document says so here.

**Summary.** Three or four sentences that a reader can stop after: what failed, when and
for how long, for whom, what set it off, how it ended. End with the status of the cause:
established, or still open.

**Impact.** What users or other teams could not do, with the figures the evidence gives
and where each one comes from ("112 support tickets, from the support lead in the incident
channel"). A figure that matters and that nobody has is written down as missing: "The
number of failed orders is not known yet. The data team is counting them."

**Timeline.** One line per entry: time, actor and action, source in parentheses. One time
zone for the whole list. No entry is built from what probably happened.

```
- 13:58 The pipeline deploys payments-api v412 to production (deploys.log).
- 14:02 The checkout error rate goes above 5% (alerts.log).
- 14:07 The alert CheckoutErrorRateHigh fires and pages the SRE on call (alerts.log).
```

**What happened.** The trigger first, with the reason its author gave for it. Then the
conditions that let it through. Then the response, decision by decision. This section is
prose, because it carries reasoning, and reasoning needs its connectives.

**Detection and response.** What detected the incident, and how long each stretch took:
from the first sign to the detection, from the detection to the first action, from the
first action to the mitigation. Compute the intervals from the timeline and say between
which entries.

**Actions.** One line or one table row per action: what will be true when it is done, the
owner, the date. A cell nobody filled stays empty or says "not set", and the reply asks.
An owner taken from the evidence is a role or a team: when a developer says in the channel
that they will open the ticket, the owner is "the payments team", with the channel as the
source. An owner the user dictates is written as the user gave it.

**Open questions.** What the evidence left unanswered: the unknown figure, the
unconfirmed hypothesis, the actor nobody named, the action without an owner.

**What went well.** Only what someone said, in their terms: "the rollback took three
minutes because the previous image was still in the registry". "Great teamwork" could be
pasted into any postmortem, so it tells this reader nothing.

## The role in place of the name

The role is chosen for what it explains about the action: being on call, being the author
of the change, being the first to hear from customers.

| Before | After |
|---|---|
| Marina restarted the pods. | The SRE on call restarted the pods. |
| Rafael's PR reduced the pool. | A pull request from the payments team reduced the pool. |
| Bia reported 37 tickets. | The support lead reported 37 tickets. |

When two people share a role, tell them apart by what they did, not by a name: "the
engineer who was paged" and "the engineer who joined at 14:31". When the evidence gives a
name and no role, ask for the role.

## The counterfactual

A counterfactual is found by its verb: "should have", "failed to", "did not notice",
"could have", "neglected", "if only", and in Portuguese "deveria ter", "falhou em", "não
percebeu", "bastava". Replace it with what the person saw and did. When the evidence does
not say what they saw, the replacement is a question.

| Before | After |
|---|---|
| The engineer should have checked which cluster the terminal was connected to. | The engineer ran the script in a terminal connected to production. What the terminal showed about the cluster is not recorded: ask. |
| The on-call failed to roll back for 34 minutes. | The on-call engineer first suspected the database, then a stuck connection, and restarted the pods at 14:20. A developer from the payments team connected the errors to the 13:58 deploy at 14:33, and the rollback started at 14:38. |
| The alert was not noticed. | The alert fired at 09:05. Who or what received it is not recorded: ask. |

The second pair is longer on purpose. The 34 minutes are explained by what each person
could see, and that is the part another team can learn from.

## The cause

Write the trigger and the conditions as separate sentences, each with its evidence.

Before: "Root cause: a developer set the connection pool too low."

After: "Trigger: payments-api v412 reduced the database connection pool from 50 to 10
(deploys.log, PR #2291). The pull request reduced the pool because the database had come
close to its connection limit the week before. Condition: the load test ran in staging,
which receives a tenth of production traffic, and passed (PR #2291, incident channel)."

When the user states the cause as a person's action and gives nothing else, the document
records the action as the trigger and the rest as open:

"Trigger: a platform engineer ran the migration script against production at 10:12. Open:
how the script chooses its target, and what the engineer's terminal showed. Nobody has
said."

When the evidence holds hypotheses and no confirmation, the section says so in its first
sentence and lists each hypothesis with what supports it and what would settle it:

"The cause is not established. Two hypotheses were raised. The nightly backup: it ended at
02:31, about 20 minutes later than usual. The backup logs would confirm or rule it out,
and the DBA will read them on Monday. A neighbour on the shared storage: ..."

## The action item

The test is whether someone who was not in the room can tell, in three months, that the
action was done.

| Before | After |
|---|---|
| Be more careful with production scripts. | Not recorded. Asked: what will stop the script from running against production by accident, and who owns it? |
| Improve monitoring. | Not recorded as given. Asked: which signal was missing, and what alert or dashboard will show it? |
| Add an alert for the connection pool above 80% (Rafael, by 05/12). | Kept as given. |

Offering a concrete version of a vague action is fine in the reply, marked as a
suggestion: "If the team means an alert on pool usage, the action could read ...". It
becomes a row only when the user says so.

## The addendum

```
## Addenda

### 2026-12-01

The data team counted 1,840 failed orders in the incident (source: data team). The
Impact section above was written before this figure existed.
```

The heading follows the language of the document ("Adendos"). The body above it is left
as published, the outdated sentence included: the addendum is what tells the reader it is
outdated.
