# Persistence and concurrency

## Applies when

Select this pattern when behavior stores state, queries records, enforces
constraints, uses transactions, handles competing updates or converts data.
Use the actual source and accepted target stores; do not assume a relational
database or require identical physical schemas.

## Discover

- Trace reads, writes, generated keys, relationships, defaults, constraints,
  procedures/triggers and retained history where present. Link affected entity,
  data-object and business-rule records.
- Identify query semantics, including filtering, ordering, pagination, null/empty
  values, collation and consistency where these affect observable outcomes.
- Trace transaction/commit boundaries and what remains after a partial failure.
  Identify rollback, retry, cancellation and repeated-request behavior.
- Identify conflicting updates, version checks, locks or other coordination,
  then record their observable outcomes. Do not assume lost updates are prevented
  unless source evidence or an approved requirement establishes that expectation.
- Record accepted conversion mappings, representative data, retention and
  reconciliation criteria. Distinguish schema compatibility from migration,
  recovery and managed-service acceptance.

## Verify

- Assert actual saved/read-back values, keys, relationships and constraints,
  not only model metadata. Exercise the relevant query and consistency behavior
  in a representative target-store environment.
- Assert data/contract transformations against approved mappings, including
  nullability, precision and date/time behavior where applicable. Do not derive
  expected mappings from the modern model.
- Verify the evidenced commit/rollback boundary under partial failure and
  retry, including records or external effects that may already have completed.
- Exercise competing updates and assert the evidenced or approved conflict
  result and final state. Verify the outcome rather than reproducing a private
  locking implementation.
- Run authorized conversion/reconciliation and recovery checks where required.
  Record environment, data fixture, schema revision and tested code revision.
  Do not execute a production cutover as part of parity verification.

## Evidence limits

Substitute stores do not prove provider-specific behavior. EF in-memory tests
cannot establish relational parity; SQLite substitutes do not prove SQL Server
semantics. Local SQL Server does not prove SQL MI networking, identity or
managed-service behavior. Record which claims the environment supports and keep
the remainder unverified. A model test is not a migration rehearsal or recovery test.

## Examples

For an accepted Oracle-to-SQL MI conversion, relevant cases may include empty
string versus null, precision, timestamps, composite keys, sequences, procedures,
triggers and history. Select them from the actual entity and linked rules, not
the provider names alone. Assert approved transformations rather than identical
Oracle and SQL Server type names.

For a non-relational target, derive equivalent checks from its evidenced
consistency, conditional-write, query and recovery contracts. Neither example
selects a data store or authorizes a changed concurrency guarantee.
