# 4. Generate invoice PDFs asynchronously

Date: 2026-11-20

## Status

Proposed

## Context

The invoice PDF is rendered inside the request that issues the invoice. Rendering takes
two to three seconds, and the request holds a database connection for that time.

## Decision

We will publish an event when an invoice is issued and render its PDF in a worker that
consumes a new queue.

## Consequences

The request that issues an invoice returns before the PDF exists, so the client has to
poll for it or wait for a webhook.

The platform team operates one more queue.
