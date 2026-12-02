---
status: accepted
date: 2026-03-17
decision-makers: Priya Nair, Tomás Ribeiro, Ana Kowalski
---

# Keep product search in PostgreSQL

## Context and Problem Statement

Merchants search their products by name and SKU in the admin panel. The catalog has about 400 thousand products and already lives in PostgreSQL. Where does search run?

## Considered Options

* PostgreSQL full-text search
* A dedicated search engine

## Decision Outcome

Chosen option: "PostgreSQL full-text search", because the catalog fits in one database and a `tsvector` column with a GIN index answers name and SKU queries without another system to run.

### Consequences

* Good, because search results are always consistent with the catalog: there is no index to keep in sync.
* Bad, because search queries run on the same database as the rest of the service.
