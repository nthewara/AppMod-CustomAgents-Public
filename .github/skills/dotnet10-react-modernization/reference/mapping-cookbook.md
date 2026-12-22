# Mapping cookbook — before / after

Worked snippets for the most common legacy→modern transforms. Use as patterns,
not literal copy: always preserve the behavior documented in the relevant
`BR-###` / `ENT-###` / `DO-###` records.

## LINQ-to-SQL entity → EF Core entity + config

Before (LINQ-to-SQL designer):
```csharp
[Table(Name="dbo.Record")]
public partial class Record {
    [Column(IsPrimaryKey=true, Storage="_RecordID")] public Guid RecordID {get;set;}
    [Column(Storage="_ReferenceNo")] public int ReferenceNo {get;set;}
}
```

After (.NET 10 EF Core):
```csharp
public class Record {
    public Guid RecordId { get; set; }
    public int ReferenceNo { get; set; }
    public ICollection<RecordLine> Lines { get; set; } = [];
}

public class RecordConfig : IEntityTypeConfiguration<Record> {
    public void Configure(EntityTypeBuilder<Record> b) {
        b.ToTable("Record");                 // preserve table name
        b.HasKey(x => x.RecordId);
        b.Property(x => x.RecordId).HasColumnName("RecordID");
        b.HasMany(x => x.Lines).WithOne().HasForeignKey("RecordID");
    }
}
```

## BLL manager method → use-case handler

Before:
```csharp
public class RecordManager : BaseManager {
    public Guid SubmitRecord(Guid id) { /* validate, set status, email */ }
}
```

After:
```csharp
public record SubmitRecord(Guid Id);

public class SubmitRecordHandler(
    AppDbContext db, IValidator<SubmitRecord> validator,
    IEmailSender email, TimeProvider clock) {
    public async Task<Result> Handle(SubmitRecord cmd, CancellationToken ct) {
        await validator.ValidateAndThrowAsync(cmd, ct);
        var record = await db.Records.FindAsync([cmd.Id], ct)
                  ?? throw new NotFoundException(cmd.Id);
        record.Transition(RecordStatus.Submitted, clock);   // BR state machine
        await db.SaveChangesAsync(ct);
        await email.SendAsync(EmailTemplates.Submitted(record), ct);
        return Result.Ok();
    }
}
```

## Status enum + transitions (workflow BR)

```csharp
public enum RecordStatus { Created, Submitted, InReview,
    Rejected, Approved, Withdrawn }

static readonly Dictionary<RecordStatus, RecordStatus[]> Legal = new() {
    [RecordStatus.Created]   = [RecordStatus.Submitted, RecordStatus.Withdrawn],
    [RecordStatus.Submitted] = [RecordStatus.InReview, RecordStatus.Withdrawn],
    // ... enumerate exactly what the legacy state machine allows (one BR per edge)
};
public void Transition(RecordStatus to, TimeProvider clock) {
    if (!Legal[Status].Contains(to)) throw new InvalidTransition(Status, to);
    Status = to;
}
```

## MVC controller action → minimal API endpoint

Before: `public ActionResult Submit(Guid id) { ... }`

After:
```csharp
app.MapPost("/api/records/{id:guid}/submit",
    async (Guid id, SubmitRecordHandler h, CancellationToken ct) =>
        (await h.Handle(new SubmitRecord(id), ct)).ToHttpResult())
   .RequireAuthorization("CanSubmitRecord")
   .WithName("SubmitRecord");
```

## ValidationManager → FluentValidation

```csharp
public class CreateRecordValidator : AbstractValidator<CreateRecord> {
    public CreateRecordValidator() {
        RuleFor(x => x.OwnerId).NotEmpty();
        RuleFor(x => x.StartDateTime).LessThan(x => x.EndDateTime);
        // mirror every legacy rule from the relevant BR records
    }
}
```

## ExtJS grid → shadcn DataTable

Before: `new Ext.grid.GridPanel({ store, columns, ... })`

After (React):
```tsx
const { data } = useRecords();          // react-query
return <DataTable columns={columns} data={data ?? []} />; // TanStack + shadcn
```

## ExtJS wizard form → react-hook-form stepper

```tsx
const form = useForm<RecordForm>({ resolver: zodResolver(recordSchema) });
const steps = ['Details','Documents','Review','Submitted'];
// render <Tabs> with one sub-form per step; gate Next on per-step validation,
// matching the legacy step-indexed card validation (BR records).
```

## Microsoft AJAX call → typed fetch + react-query

```ts
export function useSubmitRecord() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.post(`/api/records/${id}/submit`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['records'] }),
  });
}
```

## Zod schema mirrors server validation

```ts
export const recordSchema = z.object({
  ownerId: z.string().min(1),
  startDate: z.coerce.date(),
  endDate: z.coerce.date(),
}).refine(v => v.startDate < v.endDate, { path: ['endDate'] });
```

## Soft-delete predicate → EF Core 10 named query filter

Before (predicate repeated in every query / BLL method):
```csharp
var records = db.Records.Where(a => !a.IsDeleted).ToList();
```

After (.NET 10 — one named global filter, opt out where needed):
```csharp
b.HasQueryFilter("SoftDelete", a => !a.IsDeleted);   // in IEntityTypeConfiguration

// normal reads are filtered automatically:
var records = await db.Records.ToListAsync(ct);

// admin/audit views opt out by name (EF Core 10 supports multiple named filters):
var all = await db.Records
    .IgnoreQueryFilters(["SoftDelete"])
    .ToListAsync(ct);
```

## Manual backing field → C# 14 field-backed property

Before (manual backing field for normalization in a ported `BR`):
```csharp
private string _referenceNo;
public string ReferenceNo {
    get => _referenceNo;
    set => _referenceNo = value?.Trim().ToUpperInvariant();
}
```

After (C# 14 `field` keyword):
```csharp
public string ReferenceNo {
    get => field;
    set => field = value?.Trim().ToUpperInvariant();
}
```

## Built-in OpenAPI + hardened JSON (Program.cs)

```csharp
var builder = WebApplication.CreateBuilder(args);

builder.Services.AddOpenApi();                       // Microsoft.AspNetCore.OpenApi
builder.Services.ConfigureHttpJsonOptions(o =>
    o.SerializerOptions.AllowDuplicateProperties = false);   // reject duplicate props at the boundary

var app = builder.Build();
app.MapOpenApi();                                    // serves /openapi/v1.json for client generation
```
