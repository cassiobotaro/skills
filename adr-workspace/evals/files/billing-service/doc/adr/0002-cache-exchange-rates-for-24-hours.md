# 2. Cache exchange rates for 24 hours

Date: 2026-03-03

## Status

Accepted

## Context

Invoices in currencies other than BRL are converted with the rate of the day they are
issued. The rates provider bills per request, and it publishes one reference rate per
currency per day.

## Decision

We will fetch each currency's reference rate once a day and cache it for 24 hours.

## Consequences

The service makes one request per currency per day instead of one per invoice.

An invoice issued before the daily refresh uses the previous day's rate.
