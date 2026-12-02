---
status: accepted
date: 2026-02-10
decision-makers: Priya Nair, Tomás Ribeiro
---

# Use Markdown Architectural Decision Records

## Context and Problem Statement

We want to record the architectural decisions made in the catalog service, so that people who join later can see why it is built the way it is. Which format do we use for these records?

## Considered Options

* MADR 4.0.0
* Michael Nygard's template
* No written record

## Decision Outcome

Chosen option: "MADR 4.0.0", because it keeps the options we looked at next to the one we chose, and the front matter gives every record a status and a date in the same place.

### Consequences

* Good, because every record lists the options that were on the table.
* Bad, because the template has more sections than Nygard's, and a short decision leaves some of them unused.
