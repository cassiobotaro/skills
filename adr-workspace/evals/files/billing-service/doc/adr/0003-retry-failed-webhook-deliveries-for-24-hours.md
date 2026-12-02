# 3. Retry failed webhook deliveries for 24 hours

Date: 2026-04-14

## Status

Accepted

## Context

Partners receive invoice events through webhooks. Their endpoints are sometimes
unavailable for minutes or hours, and a dropped event leaves the partner's records out of
date until someone notices.

## Decision

We will retry a failed webhook delivery with exponential backoff for 24 hours. A delivery
that still fails at the end of that window goes to a dead-letter queue.

## Consequences

A partner outage shorter than 24 hours needs no manual action.

The retry queue holds each undelivered event for up to 24 hours.

Someone has to look at the dead-letter queue and decide what to do with what lands there.
