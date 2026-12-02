---
status: superseded by ADR-0004
date: 2026-06-22
decision-makers: Priya Nair, Tomás Ribeiro
---

# Send transactional email through SendGrid

## Context and Problem Statement

The catalog service emails merchants when a product import finishes or fails. Which provider sends these emails?

## Considered Options

* SendGrid
* Our own SMTP relay

## Decision Outcome

Chosen option: "SendGrid", because the marketing team already has a SendGrid account with a verified sending domain.

### Consequences

* Good, because no new account or domain verification is needed.
* Bad, because transactional and marketing email share one sender reputation.
