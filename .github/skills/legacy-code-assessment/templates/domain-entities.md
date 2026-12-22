# Domain entities — {{APP_NAME}}

> Persisted business objects. One row per `ENT-###`. Source of truth is
> `assessment/registry/domain-entities.yaml`; regenerate this file from it.

## Summary

| ID | Entity | Purpose | Table | Source |
|---|---|---|---|---|
| ENT-001 | _Name_ | _What it represents_ | _table_ | _path_ |

## Detail

### ENT-001 — _Name_

- **Purpose:** _…_
- **Primary key:** _…_
- **Table / persistence:** _…_
- **Source:** `path/to/Entity.cs`
- **Fields:**

  | Field | Type | Meaning | Enum | Nullable |
  |---|---|---|---|---|
  | _Id_ | _Guid_ | _…_ | — | no |

- **Relationships:**
  - one-to-many → `ENT-00X` (via _FK field_)
- **Open questions:** _none_

<!-- repeat per entity -->
