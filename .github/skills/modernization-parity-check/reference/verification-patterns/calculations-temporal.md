# Calculations and temporal rules

## Applies when

Select this pattern when behavior derives numeric results, selects reference
data, uses effective dates, expires state or schedules work. Temporal rules
may apply without a calculation. Use the general business-rule pattern for
associated eligibility, validation and transition decisions.

## Discover

- Before editing, record a source-backed table of inputs, selected rules,
  material intermediate business results and expected outputs.
- Trace each caller and workflow stage, including previews, commits, resumed
  work and scheduled execution where present. Identify which inputs affect
  each result and when stored values are retained, cleared or reset.
- Keep eligibility, rule selection, reference-data lookup and calculation
  distinct. For each stage, identify the source of each date/reference value,
  separately for eligibility and rate or rule selection.
- Record lookup keys, effective ranges, boundary inclusivity, units, precision,
  rounding, time zones and recalculation where relevant. Identify expiry,
  daylight-saving and missed/duplicate schedule behavior when the source exhibits it.
- Distinguish historical fixtures from current authoritative reference data.
  Record the data revision and unresolved inputs as blocks rather than guessing.

## Verify

- Assert selected rules, material intermediate business results and final
  outputs at each relevant stage, including displayed, persisted and transmitted
  results. Do not require identical private calculation mechanisms.
- Test before, on and after relevant boundaries, including time zone or
  effective-period changes. Same-day and happy-path tests are insufficient
  when stages can resolve different inputs or cross a boundary.
- Test resumed workflows where stored and current inputs differ. Verify when
  values are retained, reset or recalculated, and how stale results are handled.
- Assert evidenced precision, rounding and units at the boundaries where results
  are used. Include distinct rule-selection and lookup failure outcomes.
- For expiry or scheduling, assert the relevant execution time, repetition,
  missed-run and recovery outcomes without inventing a stronger guarantee.
- Where authorized, use read-only checks against current authoritative reference
  data. Test approved rule/data mappings using independently established expectations.

## Evidence limits

A frozen clock or reference-data fixture proves behavior only for its recorded
inputs and revision, not current production data or actual scheduler configuration.
A correct final number can conceal incorrect rule selection. Internal call-count
assertions do not establish business equivalence. Keep unexercised stages,
unavailable reference data and runtime scheduling claims explicit.

## Examples

Instantiate cases like these only where source evidence makes them relevant:

| Case | Expectation to establish from source |
| --- | --- |
| Input before, on and after an effective boundary | Selected rule and result, including boundary inclusivity |
| Preview and commit resolve different reference dates | Stage-specific selection and displayed/persisted outcomes |
| Resume retains an older input | Whether retention, reset or recalculation is required |
| Reference lookup fails or returns no applicable record | Failure/default behavior and resulting state |
| Expiry or schedule crosses a time change | Evidenced execution and repetition behavior |

These are case shapes, not assumed rules or expected numeric values.
