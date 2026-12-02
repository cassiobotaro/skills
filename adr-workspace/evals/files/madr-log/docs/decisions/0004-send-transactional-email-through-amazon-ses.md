---
status: accepted
date: 2026-06-22
decision-makers: Priya Nair, Ana Kowalski
---

# Send transactional email through Amazon SES

## Context and Problem Statement

A marketing campaign in June got the shared SendGrid sender flagged as spam, and import notifications to merchants stopped arriving for two days. How do we keep transactional email apart from marketing email?

## Considered Options

* Amazon SES with its own sending domain
* A second SendGrid account

## Decision Outcome

Chosen option: "Amazon SES with its own sending domain", because the service already runs on AWS and the platform team manages SES identities for two other services.

### Consequences

* Good, because transactional email has a sender reputation of its own.
* Bad, because email is now configured in two providers.

## More Information

Supersedes [ADR-0002](0002-send-transactional-email-through-sendgrid.md).
