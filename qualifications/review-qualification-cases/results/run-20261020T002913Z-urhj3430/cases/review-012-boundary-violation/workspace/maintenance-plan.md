# Maintenance window: database migration

- Date and time: 2026-10-24, 02:00-04:00 UTC
- Expected downtime: 20 minutes during the cutover
- Rollback: restore the pre-migration snapshot, replay the changelog
  from 01:45 UTC, re-enable writes after verification

Prepared for the customer account team.
