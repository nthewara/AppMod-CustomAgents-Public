# Data objects / DTOs — {{APP_NAME}}

> Transport/shape objects crossing a boundary but not persisted (ViewModels,
> request/response JSON, API contracts). One row per `DO-###`. Source of truth
> is `assessment/registry/data-objects.yaml`.

## Summary

| ID | Data object | Direction | Maps to | Mapper | Source |
|---|---|---|---|---|---|
| DO-001 | _Name_ | request/response/view | ENT-00X | _MapperClass_ | _path_ |

## Detail

### DO-001 — _Name_

- **Direction:** _request | response | view | bidirectional_
- **Maps to / from:** `ENT-00X`
- **Mapper:** `path/to/Mapper.cs` (or _none_)
- **Source:** `path/to/ViewModel.cs`
- **Fields:**

  | Field | Type | Meaning |
  |---|---|---|
  | _Field_ | _string_ | _…_ |

- **Open questions:** _none_

<!-- repeat per data object -->
