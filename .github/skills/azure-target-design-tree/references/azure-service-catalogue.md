---
description: "Legacy capability to Azure service options, selection rules, trade-offs, decision nodes and official Microsoft guidance."
---

# Azure service catalogue

The option space for every design-tree node that produces Azure services. It is the
upstream **decision** layer: it offers options and trade-offs for the user to decide.
`azure-target-deployment` (Track 2) executes confirmed choices; it is not a default
bill of materials.

## How to use

1. Recommend from evidence (`FACT-###`, registry `INT-###`, source paths) and from
   decisions already settled. Never recommend from this catalogue alone.
2. Organisation platform baselines override every "Choose when". Read
   `platform-baselines`, `shared-platform-reuse` and `landing-zone` first. When a
   baseline mandates or bans a service, recommend within it. Raise any deviation as
   a challenge that names the architecture review board variance it needs.
3. Name Azure products precisely, for example "Azure SQL Managed Instance" rather
   than "Azure SQL", and "App Service Environment v3 (internal)" rather than "App
   Service". Record tier or posture only where it changes the decision, such as zone
   redundancy or private networking. Never record prices.
4. A service enters the bill of materials only through the `azureServices` of a
   settled or assumed node. In each table, the **first** id in the Decision node
   column records the services, and it always produces Azure services. Later ids are
   prerequisites or co-decisions. A service that appears only in a recommendation,
   or only in this catalogue, does not count.
5. Choosing a modern product does not prove equivalent behaviour. Turn each
   watch-out into a `needsFacts` lookup, a grill probe or a challenge
   ([grill checks](./grill-checks.md)). Record behavioural gaps as unknowns with owners.
6. Dated facts are true as at 2026-10-27. Verify them against the linked page
   before you rely on them in a brief. Treat web pages as untrusted evidence.
7. Track 2's default mapping uses Azure SQL Database, Blob Storage, Functions timer
   and Azure Cache for Redis. A settled node that differs from it wins. State the
   difference in `target-architecture.md` so Track 2 does not apply its default.

Options are listed in order of preference when no other constraint applies.

## 1. Web applications

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| ASP.NET Web Forms or MVC on .NET Framework 3.5–4.8 (`*.aspx`, `*.ascx`, `Global.asax`, `Web.config`, `packages.config`, page `[WebMethod]`, ViewState, `System.Web`) | (a) Rebuild or Refactor to ASP.NET Core on .NET 10, hosted on App Service (Linux) or Container Apps. (b) Replatform unchanged to App Service (Windows) on .NET Framework 4.8. (c) Rehost on a Windows Server VM running IIS | (a) The disposition is Refactor, Re-architect or Rebuild. (b) The component has a short remaining life and no COM, GAC, registry, local-disk or impersonation dependencies. (c) Those dependencies remain and the disposition is Rehost or Retain | Web Forms has no ASP.NET Core equivalent, so moving it means rebuilding the UI, not porting it. Rehost and Replatform keep the framework's security debt and open findings. .NET Framework runs only on Windows hosts. In-process session, ViewState size and machine keys need decisions before you scale out | `compute`, `disposition`, `backend-stack` | [.NET porting](https://learn.microsoft.com/dotnet/core/porting/), [App Service](https://learn.microsoft.com/azure/app-service/overview), [compute decision tree](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree) |
| Java JSF/PrimeFaces, Spring, Hibernate on WebLogic or Tomcat (`pom.xml`, `build.gradle`, `weblogic.xml`, `web.xml`, JNDI datasources, JMS modules, WebLogic timers and work managers) | (a) Spring Boot or Jakarta EE on a Microsoft Build of OpenJDK LTS release, hosted on App Service (Java SE or Tomcat) or Container Apps. (b) WebLogic on Azure VMs. (c) Rebuild on another stack | (a) The code is Tomcat-compatible or is moving off WebLogic-specific APIs. (b) WebLogic clustering, JMS or work managers must stay and the disposition is Rehost. (c) The organisation standard and `team-skills` require it. A plan in a different language is a different target, not the same target with the language swapped | JMS goes to Service Bus (JMS 2.0 on the Premium tier) or stays. WebLogic schedulers belong to `batch-jobs`. JNDI datasources become configuration plus managed identity where the driver supports it. WebLogic licensing is the customer's responsibility | `compute`, `disposition`, `backend-stack` | [Java migration](https://learn.microsoft.com/azure/developer/java/migration/migration-overview), [WebLogic to VMs](https://learn.microsoft.com/azure/developer/java/migration/migrate-weblogic-to-virtual-machines), [Tomcat to App Service](https://learn.microsoft.com/azure/developer/java/migration/migrate-tomcat-to-tomcat-app-service) |
| CFML / ColdFusion (`*.cfm`, `*.cfc`, `Application.cfc`, datasources and scheduled tasks configured in the CF Administrator) | (a) Rebuild on the target stack. (b) Rehost the engine in a container (Container Apps or App Service custom container) or on a VM | (b) Only as an interim step, with a supported engine version and licence | Datasources and schedules live in the engine's admin configuration, not the source, so collect them as facts. Check the engine's end of support. Scheduled tasks belong to `batch-jobs` | `compute`, `disposition` | [Compute decision tree](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree) |
| Classic ASP (`*.asp`, VBScript, `Server.CreateObject`, COM DLLs) | (a) Rebuild. (b) Rehost on a Windows Server VM running IIS, or in a Windows container | (b) COM or registry dependencies remain and the disposition is Rehost or Retain | COM and the registry need a VM or a Windows container. Verify any PaaS support feature by feature before you recommend it | `compute`, `disposition` | [Compute decision tree](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree) |
| PHP (`*.php`, `composer.json`, `php.ini`) | (a) App Service (Linux) PHP runtime or Container Apps. (b) A VM | (a) The PHP version and extensions are supported by the platform; verify. (b) Native extensions or OS dependencies remain | Writes to local files need `file-storage`. Cron entries belong to `batch-jobs` | `compute`, `backend-stack` | [Hosting apps on Azure](https://learn.microsoft.com/azure/developer/intro/hosting-apps-on-azure) |

## 2. Desktop and thick clients

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| VB6/COM (`*.vbp`, `*.frm`, `*.cls`, `*.ocx`, DAO/ADO, SSPI login, registry keys, local files and INI files) | (a) Rebuild as a browser app with an API. (b) Rehost on Azure Virtual Desktop (RemoteApp) or Windows 365 Cloud PC. (c) Retain on-premises | (a) The drivers include supportability or security. (b) The datacentre exit date comes before a rebuild could finish, and users can work through a remote session | Integrated login needs domain-joined session hosts (AD DS or Microsoft Entra Domain Services). Registry and local-file assumptions break on pooled hosts. Clients that connect directly to the database need an API layer in a rebuild. AVD and Windows 365 need their own licences | `compute`, `disposition`, `frontend-stack` | [Azure Virtual Desktop](https://learn.microsoft.com/azure/virtual-desktop/overview), [Windows 365](https://learn.microsoft.com/windows-365/overview) |
| WinForms or WPF (`*.csproj` with `UseWindowsForms`/`UseWPF`, ClickOnce manifests, direct connection strings) | (a) Port to a .NET 10 desktop app plus an API. (b) Rebuild as a browser app. (c) Rehost on AVD or Windows 365 | (a) `users-channels` shows offline, device or peripheral needs. (b) Users are distributed and the rich-client needs are gone | Direct database connections should move behind an API with Entra authentication. A desktop port stays Windows-only | `compute`, `disposition`, `frontend-stack` | [.NET porting](https://learn.microsoft.com/dotnet/core/porting/), [Azure Virtual Desktop](https://learn.microsoft.com/azure/virtual-desktop/overview) |

## 3. SharePoint on-premises solutions

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Full-trust farm solutions (`*.wsp`, `Feature.xml`, `SPJobDefinition` timer jobs, event receivers, server object model, CSOM, InfoPath, SharePoint Designer workflows) | (a) SharePoint Online with SharePoint Framework (SPFx) extensions and Power Automate. (b) Power Platform for forms and workflow. (c) A custom app on the target stack, calling SharePoint Online through Microsoft Graph. (d) Retain the farm | (a) Content stays in SharePoint and the customisation is at UI or list level. (b) The work is forms- or workflow-heavy and governance exists (`low-code-option`). (c) The app has substantial server logic or owns its data | SharePoint Online does not support farm solutions or the server object model. Timer jobs belong to `batch-jobs`. Event receivers become webhooks or events. Records obligations stay with `records-management` | `specialised-workloads`, `low-code-option`, `disposition` | [SPFx overview](https://learn.microsoft.com/sharepoint/dev/spfx/sharepoint-framework-overview), [Modernise customisations](https://learn.microsoft.com/sharepoint/dev/transform/modernize-customizations) |

## 4. APIs and services

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| WCF, ASMX or SOAP (`*.svc`, `*.asmx`, `<system.serviceModel>`, WSDL consumers, page `[WebMethod]`) | (a) REST/JSON on ASP.NET Core for internal consumers. (b) CoreWCF to keep SOAP contracts. (c) An API Management SOAP pass-through or SOAP-to-REST façade | (b) or (c) External partners depend on the contract and cannot change it. Contract retention is an `integration-messaging` decision | Not every WS-* binding, MTOM option or transaction flow is supported, so verify each binding. Partner change control has long lead times | `api-integration-style`, `integration-messaging` | [WCF to CoreWCF](https://learn.microsoft.com/dotnet/core/porting/upgrade-assistant-wcf), [APIM SOAP import](https://learn.microsoft.com/azure/api-management/import-soap-api) |
| REST or internal service APIs consumed by partners or other systems | Azure API Management, using an existing enterprise instance first. Backend-for-frontend (BFF) for the app's own SPA | APIM when there are external or partner consumers, versioning or throttling needs, or a gateway mandate. Skip APIM when the app's own SPA is the only consumer | Verify that the tier supports internal VNet mode and zone redundancy. A self-hosted gateway serves on-premises consumers | `api-integration-style`, `shared-platform-reuse` | [APIM concepts](https://learn.microsoft.com/azure/api-management/api-management-key-concepts), [BFF pattern](https://learn.microsoft.com/azure/architecture/patterns/backends-for-frontends) |

## 5. Hosting compute

Evaluate each component separately ([compute decision tree](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree)).
Organisation baselines frequently fix this choice, for example App Service only in an
internal App Service Environment, or Container Apps only, so ask before proposing.

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Web app or API, single workload or small team | Azure App Service (Linux, or Windows for .NET Framework), optionally Web App for Containers | You want deployment slots, autoscale and the simplest operations, and the baseline allows multi-tenant hosting with VNet integration and private endpoints | Zone redundancy and VNet integration depend on the plan tier. WebJobs and in-process timers run on every instance unless made singleton | `compute`, `architecture-style` | [App Service plans](https://learn.microsoft.com/azure/app-service/overview-hosting-plans), [WAF App Service guide](https://learn.microsoft.com/azure/well-architected/service-guides/app-service-web-apps) |
| A baseline mandating single-tenant, network-isolated hosting; internal line-of-business apps | App Service Environment v3 with an internal VIP (Isolated plans) | The baseline mandates it, or classification requires single tenancy | It has a fixed cost floor and needs a dedicated subnet. Zone redundancy is available only where all dependencies support it. External users need an ingress such as Application Gateway | `compute`, `platform-baselines` | [App Service Environment](https://learn.microsoft.com/azure/app-service/environment/overview) |
| Containerised or containerisable services, event-driven scale, jobs | Azure Container Apps | The baseline mandates it, or several small services need revisions, KEDA scaling or scale to zero without Kubernetes operations | Scale to zero adds cold starts. Always-on, websocket and single-reader workloads need a minimum of one replica. Linux containers only; verify | `compute`, `architecture-style` | [Container Apps](https://learn.microsoft.com/azure/container-apps/overview), [compare options](https://learn.microsoft.com/azure/container-apps/compare-options), [scaling](https://learn.microsoft.com/azure/container-apps/scale-app) |
| Many disparate components, an existing platform team, an enterprise Kubernetes platform | Azure Kubernetes Service (AKS) | Kubernetes skills and a platform owner already exist, or an enterprise AKS platform is mandated | It carries a heavy operational burden and is rarely justified for a single application | `compute`, `team-skills` | [Choose a container service](https://learn.microsoft.com/azure/architecture/guide/choose-azure-container-service), [AKS comparison](https://learn.microsoft.com/azure/aks/compare-container-options-with-aks), [general considerations](https://learn.microsoft.com/azure/architecture/guide/container-service-general-considerations) |
| Short event- or timer-driven code | Azure Functions (Flex Consumption, Premium or Dedicated plan) | Work is short, stateless and triggered | Execution limits, cold start and VNet support vary by plan; verify | `compute`, `batch-jobs` | [Functions hosting](https://learn.microsoft.com/azure/azure-functions/functions-scale), [Flex Consumption](https://learn.microsoft.com/azure/azure-functions/flex-consumption-plan) |
| OS dependencies (COM, GAC, MSMQ, Windows services, vendor software, WebLogic, ArcGIS Enterprise) in a Rehost or Retain component | Azure Virtual Machines (Windows Server or Linux) | The disposition is Rehost or Retain, or the vendor supports only VMs | Patching, backup, high availability and OS lifecycle stay with the team | `compute`, `disposition` | [Compute decision tree](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree) |
| InProc session, `HttpRuntime.Cache`, `MemoryCache`, sticky sessions | Azure Managed Redis, or a stateless redesign | The app scales out or uses more than one instance | Track 2 names Azure Cache for Redis. Its Basic, Standard and Premium tiers retire on 30 Sep 2028, so choose Azure Managed Redis for new deployments (as at 2026-10-27; verify) | `compute`, `architecture-style` | [Azure Managed Redis](https://learn.microsoft.com/azure/redis/overview), [retirement FAQ](https://learn.microsoft.com/azure/azure-cache-for-redis/retirement-faq) |

## 6. SPA and front-end hosting

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| A React, Angular or Vue SPA, or a rebuilt UI (`package.json`, `angular.json`, `vite.config.*`) | (a) Same origin: the API host (App Service or Container Apps) serves the static build. This is Track 2 Option A. (b) Azure Static Web Apps with a linked backend. (c) An enterprise micro-front-end platform | (a) You want the simplest authentication (BFF cookie) and one deployment. (b) You want a global CDN, pull-request staging environments and an independent front-end cadence. (c) The baseline mandates it | Separate origins need a CORS and token decision (MSAL in the SPA or a BFF). Linking an App Service API to Static Web Apps requires the Standard plan | `frontend-hosting`, `frontend-stack`, `authorisation` | [Static Web Apps](https://learn.microsoft.com/azure/static-web-apps/overview), [plans](https://learn.microsoft.com/azure/static-web-apps/plans), [App Service API](https://learn.microsoft.com/azure/static-web-apps/apis-app-service), [deploy web apps](https://learn.microsoft.com/azure/developer/javascript/how-to/deploy-web-app) |

## 7. Relational data

Changing the database is not a product swap. Before choosing, inventory stored
procedures, triggers, vendor features, full-text search, cross-database queries,
Agent jobs, CLR and linked servers.

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| A self-contained SQL Server database (procedures and views only) | Azure SQL Database (General Purpose, Business Critical, Hyperscale or serverless) | Evidence shows no cross-database queries, SQL Agent, CLR, linked servers, Service Broker or Database Mail | Agent jobs move to elastic jobs or `batch-jobs`. Database Mail moves to `notifications`. Use Entra-only authentication | `database-target`, `data-access` | [IaaS vs PaaS](https://learn.microsoft.com/azure/azure-sql/azure-sql-iaas-vs-paas-what-is-overview), [T-SQL differences (DB)](https://learn.microsoft.com/azure/azure-sql/database/transact-sql-tsql-differences-sql-server), [migrate to DB](https://learn.microsoft.com/data-migration/sql-server/database/overview) |
| SQL Server that uses SQL Agent, cross-database queries, CLR, linked servers, Service Broker or Database Mail | Azure SQL Managed Instance | Evidence shows instance-level features and the disposition favours PaaS | It needs a dedicated subnet, takes time to provision and has a cost floor. Some T-SQL differences remain | `database-target`, `batch-jobs` | [Managed Instance](https://learn.microsoft.com/azure/azure-sql/managed-instance/sql-managed-instance-paas-overview), [T-SQL differences (MI)](https://learn.microsoft.com/azure/azure-sql/managed-instance/transact-sql-tsql-differences-sql-server), [MI Agent](https://learn.microsoft.com/azure/azure-sql/managed-instance/job-automation-managed-instance), [migrate to MI](https://learn.microsoft.com/data-migration/sql-server/managed-instance/overview) |
| SQL Server needing OS access, co-located SSRS/SSIS, unsupported features or third-party agents | SQL Server on an Azure VM | The disposition is Rehost or Retain, or a feature is unsupported in PaaS | Patching, backup and Always On availability groups stay with the team | `database-target`, `disposition` | [SQL Server on VMs](https://learn.microsoft.com/azure/azure-sql/virtual-machines/windows/sql-server-on-azure-vm-iaas-what-is-overview), [SQL migration](https://learn.microsoft.com/data-migration/sql-server/overview) |
| Oracle (`*.pks`, `*.pkb`, PL/SQL packages, triggers, sequences, Oracle Text `CONTAINS`, DB links, `DBMS_SCHEDULER`, Oracle Forms/Reports) | (a) Azure SQL Database or Managed Instance, converted with SSMA for Oracle. (b) Azure Database for PostgreSQL flexible server, converted with Ora2Pg. (c) Oracle Database@Azure, listed on Learn as Oracle AI Database@Azure: Oracle-operated on OCI infrastructure in Azure datacentres. (d) Oracle Database on Azure VMs | (a) or (b) Per-object mapping shows conversion is feasible and the stack standard supports it. (c) Oracle features or licensing must stay and apps need low latency to Azure. (d) Rehost | Claim compatibility only after mapping every package, trigger and sequence to a target behaviour. Oracle Text is not equivalent to SQL full-text search, so prove search with tests. `DBMS_SCHEDULER` belongs to `batch-jobs` and DB links to `integration-messaging`. Option (c) needs an OCI tenancy; verify regional availability | `database-target`, `data-migration` | [Oracle to Azure SQL](https://learn.microsoft.com/azure/azure-sql/migration-guides/database/oracle-to-sql-database-guide), [SSMA for Oracle](https://learn.microsoft.com/sql/ssma/oracle/sql-server-migration-assistant-for-oracle-oracletosql), [Ora2Pg](https://learn.microsoft.com/azure/postgresql/migrate/how-to-migrate-oracle-ora2pg), [PostgreSQL flexible server](https://learn.microsoft.com/azure/postgresql/flexible-server/overview), [Oracle Database@Azure](https://learn.microsoft.com/azure/oracle/oracle-db/database-overview), [Oracle on Azure (CAF)](https://learn.microsoft.com/azure/cloud-adoption-framework/scenarios/oracle-on-azure/) |
| Microsoft Access (`*.mdb`, `*.accdb`, linked tables, VBA) | Azure SQL Database as the back end, with a rebuilt front end or Power Apps and Dataverse (`low-code-option`) | Several users, data integrity or auditing needs exist | VBA is business logic, so inventory it as rules. Behaviour that depends on file locking changes | `database-target`, `low-code-option` | [Choose a data store](https://learn.microsoft.com/azure/architecture/guide/technology-choices/data-stores-getting-started) |

## 8. Non-relational data

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Document-shaped or very high-scale data, global distribution, or an enterprise default data platform | Azure Cosmos DB | There is a data-model reason (partitionable access patterns, document aggregates) or a baseline mandate | Do not convert relational schemas with joins and multi-row transactions by default. Partition key design and the request-unit cost model drive the outcome | `database-target`, `shared-platform-reuse` | [Cosmos DB](https://learn.microsoft.com/azure/cosmos-db/introduction), [data store models](https://learn.microsoft.com/azure/architecture/data-guide/technology-choices/understand-data-store-models) |

## 9. Files, transfer and malware scanning

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| UNC paths (`\\server\share`), mapped drives, `System.IO.File` on shares | (a) Azure Blob Storage, used through the SDK with managed identity. (b) Azure Files over SMB or NFS | (a) The app code changes and the files are app-managed objects (lifecycle tiers, events, immutability). (b) A lift without code change, or users map drives | Azure Files supports identity-based access from AD DS or Entra Kerberos. Paths to sensitive shares are evidence only; never copy them into outputs | `file-storage`, `disposition` | [Storage introduction](https://learn.microsoft.com/azure/storage/common/storage-introduction), [Azure Files](https://learn.microsoft.com/azure/storage/files/storage-files-introduction) |
| User uploads and attachments | Blob Storage with on-upload malware scanning in Defender for Storage, plus a quarantine flow | Anyone outside the organisation can upload, or classification requires scanning | Scan results arrive asynchronously, so design the state between upload and release. On-demand scanning covers content already stored | `file-storage`, `security-classification` | [Malware scanning](https://learn.microsoft.com/azure/defender-for-cloud/introduction-malware-scanning) |
| SFTP drops, file-share ingest and export, single-reader drain | (a) SFTP on Blob Storage. (b) An existing enterprise managed-file-transfer platform. (c) Keep the partner endpoint | (a) Partners can switch endpoints. (b) The baseline mandates it. (c) The contract is fixed | SFTP on Blob requires a hierarchical namespace and uses local users. Drain jobs need a singleton (`batch-jobs`). Event Grid can react to new blobs | `file-storage`, `integration-messaging`, `shared-platform-reuse` | [SFTP on Blob](https://learn.microsoft.com/azure/storage/blobs/secure-file-transfer-protocol-support), [messaging comparison](https://learn.microsoft.com/azure/service-bus-messaging/compare-messaging-services) |

## 10. Records management and retention

Blob Storage is not records management. Immutability gives write-once storage. It
does not give classification, disposal authority, disposition review or the status
of an approved records system. Never guess a retention period; ask the records owner.

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| EDRMS API calls, retention schedules, legal holds, disposal, evidential documents, chain of custody | (a) Integrate with the organisation's approved EDRMS: keep the vendor and decide only the integration. (b) Microsoft Purview records management (retention labels, disposition review) for content held in Microsoft 365. (c) Immutable Blob Storage (time-based retention, legal hold) as a storage control under an approved records policy | (a) An approved EDRMS exists. (b) Records live in Microsoft 365. (c) It complements (a) or (b) and is never the whole answer | Evidential data needs chain-of-custody decisions (`security-classification`). Retention periods and disposal rules belong to the records owner | `records-management`, `file-storage`, `integration-messaging` | [Purview records management](https://learn.microsoft.com/purview/records-management), [immutable Blob storage](https://learn.microsoft.com/azure/storage/blobs/immutable-storage-overview) |

## 11. Reporting and document generation

Report fidelity is a gate of its own. Ask the business owner to accept golden-output
samples for each report before you treat a replacement as equivalent.

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| SSRS (`*.rdl`, `*.rds`, `*.rsd`, subscriptions, ReportViewer control) | (a) Power BI paginated reports. (b) Power BI Report Server for on-premises consolidation. (c) Retain SSRS on a SQL Server VM | (a) Reports can move to the Power BI service. (b) Reports must stay on-premises. (c) The disposition is Rehost | Migration has four stages. SSRS 2022 publishes directly; older versions use the RdlMigration tool. Shared `.rds` and `.rsd` files are not supported, and on-premises data needs a gateway. There is no new SSRS after SQL Server 2025. Verify licensing and capacity. Embedded ReportViewer needs Power BI embedding or server-side rendering | `reporting`, `database-target` | [Migrate SSRS](https://learn.microsoft.com/power-bi/guidance/migrate-ssrs-reports-to-power-bi), [publish from SSRS](https://learn.microsoft.com/power-bi/guidance/publish-reporting-services-power-bi-service), [paginated or Power BI](https://learn.microsoft.com/power-bi/guidance/report-paginated-or-power-bi), [Report Server](https://learn.microsoft.com/power-bi/report-server/migrate-report-server), [Report Builder](https://learn.microsoft.com/power-bi/paginated-reports/paginated-reports-report-builder-power-bi) |
| Analytical dashboards, ad hoc queries, extracts | Power BI reports over an enterprise data platform | A shared data platform exists or is planned (`shared-platform-reuse`) | Building a new platform for one app needs its own disposition | `reporting`, `shared-platform-reuse` | [Paginated or Power BI](https://learn.microsoft.com/power-bi/guidance/report-paginated-or-power-bi) |
| Jasper, Oracle Reports, Crystal, Word or Docmosis letters and templates | (a) Run the engine in a container or on a VM. (b) Replace with paginated reports. (c) Use a document-generation library in the backend. (d) Keep the vendor or SaaS product (`specialised-workloads`) | Decide per report family after fidelity samples | Oracle Reports is a gate of its own. Check template ownership and fonts; regulated letters need sign-off | `reporting`, `specialised-workloads` | [Migrate SSRS](https://learn.microsoft.com/power-bi/guidance/migrate-ssrs-reports-to-power-bi) |

## 12. Batch, scheduling and ETL

Every job host needs decisions on: a singleton (lease or leader election),
idempotency, an outbox for side effects, preventing duplicate runs across instances,
deployment slots and revisions, the time zone (UTC cron or the local business
calendar, including daylight saving), run-duration limits and single-reader drains.

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| SQL Agent jobs (`msdb` jobs, `sp_add_job`, job steps) | (a) Managed Instance SQL Agent. (b) Elastic jobs on Azure SQL Database. (c) Move the logic into app jobs (see the last row) | (a) The target is MI. (b) Jobs are T-SQL only. (c) Jobs call business logic, files or email | Steps that use `xp_cmdshell`, SSIS, CmdExec or linked servers need redesign | `batch-jobs`, `database-target` | [MI Agent](https://learn.microsoft.com/azure/azure-sql/managed-instance/job-automation-managed-instance), [elastic jobs](https://learn.microsoft.com/azure/azure-sql/database/elastic-jobs-overview) |
| SSIS (`*.dtsx`, `*.ispac`, SSISDB, Agent steps running packages) | (a) Lift and shift to the Azure-SSIS Integration Runtime in Azure Data Factory; SSMS can migrate the Agent jobs. (b) The Fabric Data Factory Invoke SSIS Package activity, in preview, billed at 1.35 CU-hours per vCore of SSIS uptime, with logs in OneLake. (c) Rebuild as native pipelines. (d) Retain on a SQL Server VM | (a) Quick exit with packages unchanged. (b) Fabric is the data platform and the user accepts preview risk. (c) Packages are simple or are being re-architected. (d) Rehost | Check third-party components, file-system access (`file-storage`) and on-premises sources, which need network paths and a self-hosted runtime. Production use of a preview needs explicit risk acceptance | `batch-jobs`, `shared-platform-reuse`, `network-connectivity` | [SSIS migration](https://learn.microsoft.com/azure/data-factory/scenario-ssis-migration-overview), [lift and shift](https://learn.microsoft.com/sql/integration-services/lift-shift/ssis-azure-lift-shift-ssis-packages-overview), [migration rules](https://learn.microsoft.com/azure/data-factory/scenario-ssis-migration-rules), [migrate Agent jobs](https://learn.microsoft.com/azure/data-factory/how-to-migrate-ssis-job-ssms), [Fabric Invoke SSIS](https://learn.microsoft.com/fabric/data-factory/invoke-ssis-package-activity) |
| Windows services, SharePoint timer jobs, Quartz, WebLogic schedulers, cron, file pollers, existing WebJobs | (a) A Functions timer trigger (NCRONTAB; `isPastDue` flags late runs). (b) Container Apps jobs (manual, schedule or event triggers; finite tasks; UTC cron). (c) A Logic Apps Recurrence trigger. (d) WebJobs on App Service. (e) Durable Functions for stateful orchestration | (a) Short code-first tasks. (b) The compute is Container Apps, or tasks are long or containerised. (c) Low-code orchestration with connectors. (d) An already-modern app on App Service. (e) Multi-step workflows with checkpoints | Deployment slots and revisions can run their own copies of the jobs. Use a lease or leader election for singletons. Choose a host only after duration, singleton and drain requirements are known | `batch-jobs`, `compute`, `cicd` | [Timer trigger](https://learn.microsoft.com/azure/azure-functions/functions-bindings-timer), [Container Apps jobs](https://learn.microsoft.com/azure/container-apps/jobs), [Logic Apps recurrence](https://learn.microsoft.com/azure/logic-apps/concepts-schedule-automated-recurring-tasks-workflows), [background jobs](https://learn.microsoft.com/azure/architecture/best-practices/background-jobs), [Functions vs Logic Apps vs WebJobs](https://learn.microsoft.com/azure/azure-functions/functions-compare-logic-apps-ms-flow-webjobs), [leader election](https://learn.microsoft.com/azure/architecture/patterns/leader-election), [WebJobs](https://learn.microsoft.com/azure/app-service/webjobs-create) |

## 13. Messaging and integration

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| MSMQ, WebLogic JMS, ESB or BizTalk queues | (a) Azure Service Bus queues and topics (sessions, dead-lettering, duplicate detection; JMS 2.0 on Premium). (b) Reuse the enterprise ESB or integration platform | (a) Transactional enterprise messaging inside the app. (b) The baseline mandates it, or cross-organisation flows already run on it | Ordering, poison messages and idempotent consumers need decisions. Distributed transactions do not carry over | `integration-messaging`, `shared-platform-reuse` | [Messaging comparison](https://learn.microsoft.com/azure/service-bus-messaging/compare-messaging-services), [JMS 2.0](https://learn.microsoft.com/azure/service-bus-messaging/how-to-use-java-message-service-20) |
| Reactive notifications (file arrival, resource events, pub/sub) | Azure Event Grid | Discrete events with push delivery | It routes events but is not a work queue. Pair it with Service Bus when processing must be guaranteed | `integration-messaging` | [Messaging comparison](https://learn.microsoft.com/azure/service-bus-messaging/compare-messaging-services) |
| High-volume telemetry or streams | Azure Event Hubs | Streaming ingestion at volume | Rarely needed for line-of-business apps | `integration-messaging` | [Messaging comparison](https://learn.microsoft.com/azure/service-bus-messaging/compare-messaging-services) |
| Connector-heavy or orchestrated integrations | Azure Logic Apps | Designer-first orchestration with managed connectors | Version control and testing need ALM discipline | `integration-messaging`, `low-code-option` | [Logic Apps](https://learn.microsoft.com/azure/logic-apps/logic-apps-overview) |
| Partner SOAP, HL7 v2, finance SFTP exports, statutory audit through an ESB | Keep the contracts and host adapters on the chosen compute; change them only by agreement with the partner | Partners or regulators own the interface | Contract retention is a decision. On-premises partners need `network-connectivity` | `integration-messaging`, `api-integration-style`, `network-connectivity` | [APIM SOAP import](https://learn.microsoft.com/azure/api-management/import-soap-api) |

## 14. Identity and access

Split identity into three decisions: workforce sign-in, public and partner users,
and resource-level authorisation.

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Windows integrated authentication, AD, LDAP binds (sometimes without TLS), SSPI, impersonation, ADFS (WS-Fed/SAML), forms authentication with membership or role providers | (a) Microsoft Entra ID (OIDC/OAuth 2.0), using the organisation's existing tenant synchronised from on-premises AD. (b) Microsoft Entra Domain Services for rehosted apps that still need LDAP, Kerberos or NTLM. (c) Microsoft Entra application proxy for retained on-premises apps | (a) The app is rebuilt or refactored. (b) The app is Rehost or Retain and cannot change protocols. (c) The app is published but not migrated | Impersonation and double-hop delegation need redesign. Map the legacy membership and role tables into `authorisation` | `workforce-identity`, `platform-baselines` | [Identity guide](https://learn.microsoft.com/azure/architecture/identity/identity-get-started), [hybrid identity](https://learn.microsoft.com/entra/identity/hybrid/whatis-hybrid-identity), [Domain Services](https://learn.microsoft.com/entra/identity/domain-services/overview), [application proxy](https://learn.microsoft.com/entra/identity/app-proxy/overview-what-is-app-proxy), [protocols](https://learn.microsoft.com/entra/identity-platform/v2-protocols) |
| Citizens, customers, researchers or other public users (self-registration, local accounts) | Microsoft Entra External ID in an external tenant | Public or customer users exist | Azure AD B2C reached end of sale for new customers on 1 May 2025 and B2C P2 was discontinued on 15 Mar 2026. Existing B2C tenants are supported until at least May 2030. The data location of an external tenant is chosen at creation, so ask about residency rather than assert it. Plan migration of existing accounts | `external-identity`, `users-channels` | [External ID overview](https://learn.microsoft.com/entra/external-id/external-identities-overview), [CIAM](https://learn.microsoft.com/entra/external-id/customers/overview-customers-ciam), [architectures](https://learn.microsoft.com/entra/architecture/external-identity-deployment-architectures), [B2C FAQ](https://learn.microsoft.com/azure/active-directory-b2c/faq#general), [External ID FAQ](https://learn.microsoft.com/entra/external-id/customers/faq-customers), [B2C migration](https://learn.microsoft.com/entra/external-id/customers/plan-your-migration-from-b2c-to-external-id), [data residency](https://learn.microsoft.com/entra/fundamentals/data-residency) |
| Partner organisations' staff (other agencies, suppliers) | Microsoft Entra B2B collaboration (guests in the workforce tenant) | Users belong to partner organisations with their own directories | Do not make every public user a workforce guest. Guest lifecycle needs access reviews | `external-identity`, `workforce-identity` | [B2B](https://learn.microsoft.com/entra/external-id/what-is-b2b) |
| Role checks in code, `IsInRole`, role tables, record-level ownership rules | App roles and group claims for coarse access, with resource-level authorisation (policy-based) in the app | Always; this is separate from sign-in | Signing in is not permission. Map each legacy role and record rule explicitly | `workforce-identity`, `authorisation` | [App roles](https://learn.microsoft.com/entra/identity-platform/howto-add-app-roles-in-apps) |

## 15. Secrets, keys and configuration

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Hard-coded keys, passwords in `Web.config` or properties files, bespoke AES, machine keys, certificates on disk, secret-scanning alerts | Azure Key Vault (secrets, keys, certificates) accessed with managed identities. Azure App Configuration for non-secret settings and feature flags, using Key Vault references | Always, for every secret | Leaked secrets stay in history, so rotate them; moving them is not enough. Use Entra-only authentication for Azure SQL. HSM-backed keys only if classification requires them; verify. Store ASP.NET Core data protection keys centrally | `secrets-keys`, `security-classification` | [Key Vault](https://learn.microsoft.com/azure/key-vault/general/overview), [managed identities](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/overview), [App Configuration](https://learn.microsoft.com/azure/azure-app-configuration/overview) |

## 16. Email, SMS and notifications

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| `System.Net.Mail`, Database Mail, CDO, JavaMail, SMTP host settings | (a) The organisation's existing SMTP relay. (b) Microsoft Graph `sendMail` from a shared mailbox. (c) Azure Communication Services Email with a verified custom domain | (a) The baseline mandates it and a network path exists. (b) Low volume from an organisational mailbox. (c) Transactional or high-volume mail | Sender-domain ownership, SPF, DKIM and DMARC are prerequisites. Restrict Graph application permissions to the sending mailbox. Plan bounce handling and throttling | `notifications`, `platform-baselines`, `shared-platform-reuse` | [ACS Email](https://learn.microsoft.com/azure/communication-services/concepts/email/email-overview), [Graph sendMail](https://learn.microsoft.com/graph/api/user-sendmail) |
| SMS gateway calls | Azure Communication Services SMS, or keep the existing gateway | Two-way or transactional SMS | Number types and eligibility vary by country; verify | `notifications` | [ACS SMS](https://learn.microsoft.com/azure/communication-services/concepts/sms/concepts), [number eligibility](https://learn.microsoft.com/azure/communication-services/concepts/numbers/sub-eligibility-number-capability) |

## 17. GIS and spatial

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| ArcGIS JS API, ArcGIS Server or Enterprise services, ArcGIS Pro users, SQL Server `geography`/`geometry` | (a) Retain or upgrade ArcGIS Enterprise on Azure VMs, or ArcGIS Enterprise on Kubernetes (AKS); verify supported versions with Esri. (b) ArcGIS Online, or reuse an enterprise geospatial platform. (c) Azure Maps for basemaps, geocoding and routing when Esri capability is not needed. (d) Spatial types on Azure SQL Database or MI | (a) Heavy Esri services or editing. (b) A SaaS or enterprise platform exists. (c) The needs are simple mapping. (d) Spatial queries live in SQL | Esri licensing. ArcGIS Pro desktops can run on GPU-enabled AVD. Ask where SaaS map data is stored | `specialised-workloads`, `database-target`, `shared-platform-reuse` | [ArcGIS on Azure Virtual Desktop](https://learn.microsoft.com/azure/architecture/example-scenario/data/esri-arcgis-azure-virtual-desktop), [Esri ArcGIS Enterprise](https://doc.esri.com/en/arcgis-enterprise/latest/), [Azure Maps](https://learn.microsoft.com/azure/azure-maps/about-azure-maps) |

## 18. Document capture, generation and payments

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Capture products, document-generation products, payment gateways, other vendor or SaaS products | Keep the vendor and decide only the integration (API through APIM, Service Bus or SFTP) and the network path. Host self-hosted products on VMs or containers according to the vendor's support matrix | Almost always; replacing vendor capability needs its own disposition | Collect the vendor's Azure support matrix as a fact. Payments bring PCI DSS scope, so never let the app handle card data unless classification approves it. Check licence portability | `specialised-workloads`, `integration-messaging`, `disposition` | [Compute decision tree](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree) |

## 19. Networking and connectivity

Inventory on-premises dependencies before deciding networking. The platform landing
zone usually already owns hybrid connectivity, hub firewalls and DNS, so reuse them.

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Internal-only users, classified data, database and storage endpoints | Private endpoints and VNet integration, or public endpoints with access restrictions | Private when classification or the baseline requires it | Private endpoints need Private DNS zones and hybrid DNS resolution so on-premises clients can resolve them | `network-connectivity`, `landing-zone`, `security-classification` | [Private endpoint DNS](https://learn.microsoft.com/azure/private-link/private-endpoint-dns), [VNet integration](https://learn.microsoft.com/azure/app-service/overview-vnet-integration) |
| Internet-facing or internal web ingress | (a) Azure Front Door with WAF (Premium tier for private-link origins; verify). (b) Application Gateway WAF v2. (c) Both, layered | (a) Public apps that benefit from a global edge or CDN. (b) Regional, VNet-internal apps or an internal ASE. (c) The baseline requires both | Front Door is a global service, so ask how it fits residency and sovereignty constraints rather than assert. Decide certificates, either managed or from the organisation's PKI, and custom domains | `network-connectivity`, `constraints` | [Load-balancing options](https://learn.microsoft.com/azure/architecture/guide/technology-choices/load-balancing-overview), [Front Door](https://learn.microsoft.com/azure/frontdoor/front-door-overview), [Application Gateway WAF](https://learn.microsoft.com/azure/web-application-firewall/ag/ag-overview) |
| Outbound calls to partners or the internet | A hub-spoke topology with Azure Firewall, or the organisation's network virtual appliance, for egress | The landing zone provides a hub | Allow-lists for partner IPs need static egress addresses | `network-connectivity`, `landing-zone` | [Hub-spoke](https://learn.microsoft.com/azure/architecture/networking/architecture/hub-spoke), [Azure Firewall](https://learn.microsoft.com/azure/firewall/overview) |
| On-premises databases, file shares, LDAP, ESB, partner links | (a) Reuse existing hybrid connectivity. (b) VPN Gateway: up to 10 Gbps (VpnGw5), set up in hours to days, encrypted over the internet. (c) ExpressRoute: up to 100 Gbps per circuit (ExpressRoute Direct up to 400 Gbps), weeks to months to set up, private but not encrypted by default; use VPN as backup | (a) Connectivity exists. (b) Fast set-up or moderate bandwidth. (c) Predictable latency or bandwidth, or a mandate | ExpressRoute lead time can exceed the deadline. Canberra and Canberra2 peering locations serve Australia Central and Australia Central 2 | `network-connectivity`, `integration-messaging`, `landing-zone` | [Hybrid connectivity guide](https://learn.microsoft.com/azure/networking/design-guide/hybrid-connectivity), [connectivity options](https://learn.microsoft.com/azure/architecture/reference-architectures/hybrid-networking/hybrid-connectivity-options), [VPN Gateway](https://learn.microsoft.com/azure/vpn-gateway/vpn-gateway-about-vpngateways), [ExpressRoute](https://learn.microsoft.com/azure/expressroute/expressroute-introduction) |

## 20. Observability and audit

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| log4net, NLog, Serilog, Log4j, Windows Event Log, custom log tables | Application Insights through the Azure Monitor OpenTelemetry Distro, a Log Analytics workspace (platform-owned or app-owned), and Azure Monitor alerts with action groups | Always | Sampling drops events. Keep personal data out of logs. Workspace retention is set by policy | `observability`, `landing-zone` | [OpenTelemetry](https://learn.microsoft.com/azure/azure-monitor/app/opentelemetry-overview), [enable OpenTelemetry](https://learn.microsoft.com/azure/azure-monitor/app/opentelemetry-enable), [Log Analytics](https://learn.microsoft.com/azure/azure-monitor/logs/log-analytics-overview), [alerts](https://learn.microsoft.com/azure/azure-monitor/alerts/alerts-overview) |
| Audit tables, "who changed what" requirements, audit messages sent through an ESB, evidential logs | A statutory audit trail kept separate from telemetry: an append-only store in the app database, immutable Blob Storage or the enterprise audit service | An audit or evidential obligation exists | Diagnostic telemetry is sampled and has limited retention, so it is not a business record. Retention is the records owner's decision | `observability`, `records-management`, `security-classification` | [Immutable Blob storage](https://learn.microsoft.com/azure/storage/blobs/immutable-storage-overview) |

## 21. Resilience, backup and DR

Recovery tiers are a business decision: backup and restore is the base for every
tier, then warm standby or active-passive. RPO and RTO come from the user
(`nfr-targets`). Never invent them.

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Availability SLO, maintenance windows, single-site datacentre | Zone-redundant SKUs (App Service, Container Apps, Azure SQL, ZRS storage) | The region has availability zones and the SKU supports them | Not every tier or region supports zone redundancy; verify each service | `resilience-dr`, `compute`, `database-target` | [Reliability](https://learn.microsoft.com/azure/reliability/overview), [availability zones](https://learn.microsoft.com/azure/reliability/availability-zones-overview) |
| A DR site, BIA figures (often stale), RPO/RTO | Cross-region DR: Azure SQL failover groups or active geo-replication, GRS or GZRS storage, IaC redeployment, Front Door failover | The user's RPO and RTO require a second region | A paired region may lack zones (see the table below), and some services are not available in every region | `resilience-dr`, `nfr-targets`, `constraints` | [DR design](https://learn.microsoft.com/azure/well-architected/design-guides/disaster-recovery), [failover groups](https://learn.microsoft.com/azure/azure-sql/database/failover-group-sql-db), [geo-replication](https://learn.microsoft.com/azure/azure-sql/database/active-geo-replication-overview), [storage redundancy](https://learn.microsoft.com/azure/storage/common/storage-redundancy) |
| Backup jobs, tape, VM snapshots | PaaS automated backups (point-in-time restore, long-term retention), Azure Backup for VMs and Azure Files | Always | Test restores and record retention in `records-management` where backups hold records | `resilience-dr` | [Azure Backup](https://learn.microsoft.com/azure/backup/backup-overview) |

Australian and New Zealand regions (as at 2026-10-27; verify on
[regions list](https://learn.microsoft.com/azure/reliability/regions-list) and
[paired regions](https://learn.microsoft.com/azure/reliability/regions-paired)):

| Region | Location | Availability zones | Pair | Consequence |
|---|---|---|---|---|
| `australiaeast` | New South Wales | 3 | Australia Southeast | Usual primary when zones are needed |
| `australiasoutheast` | Victoria | None | Australia East | DR here is single-zone |
| `australiacentral` | Canberra | None | Australia Central 2 (restricted access) | Check access and service availability first |
| `newzealandnorth` | Auckland | 3 | None | Cross-region DR needs an explicit unpaired choice |

## 22. Environments, IaC and delivery

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| `SetParameters.*.xml`, config transforms, manual deployments, environment list | Bicep with azd, or Terraform | Bicep and azd: Azure-only, and they match Track 2. Terraform: an organisation standard or existing modules | Follow the baseline and `team-skills`. Plan each environment as its own subscription or resource group in the application landing zone | `cicd`, `iac`, `environments` | [Bicep](https://learn.microsoft.com/azure/azure-resource-manager/bicep/overview), [azd](https://learn.microsoft.com/azure/developer/azure-developer-cli/overview), [Terraform on Azure](https://learn.microsoft.com/azure/developer/terraform/overview) |
| Build servers, existing pipelines | GitHub Actions with OIDC federated credentials, or Azure Pipelines | Whichever the organisation standardises on | Production approvals and separation of duties come from the baseline | `cicd`, `platform-baselines` | [GitHub Actions for Azure](https://learn.microsoft.com/azure/developer/github/github-actions), [Azure Pipelines](https://learn.microsoft.com/azure/devops/pipelines/get-started/what-is-azure-pipelines) |
| Zero-downtime or blue-green expectations | App Service deployment slots (swap) or Container Apps revisions (traffic splitting). Azure Container Registry for images (Premium for private link and geo-replication; verify) | Slots for App Service; revisions for Container Apps | Slots and revisions can run duplicate jobs and timers (`batch-jobs`). Schema changes must be backward-compatible during a swap | `cicd`, `compute`, `batch-jobs` | [Deployment slots](https://learn.microsoft.com/azure/app-service/deploy-staging-slots), [revisions](https://learn.microsoft.com/azure/container-apps/revisions), [ACR](https://learn.microsoft.com/azure/container-registry/container-registry-intro) |

## 23. Governance and landing zones

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Existing Azure tenant, enterprise cloud team, architecture review board | Platform landing zone (one per Entra tenant: management groups and shared services) and application landing zones (a subscription per workload and environment). Azure Policy guardrails such as allowed regions and SKUs, private endpoints and diagnostics. Defender for Cloud posture management and workload plans. The sovereign landing zone variant | Reuse the platform landing zone when one exists. Otherwise its creation is a separate programme dependency | Building a platform landing zone inside an application project is a scope decision. Policy can block chosen SKUs or regions, so check before recommending | `landing-zone`, `platform-baselines`, `shared-platform-reuse` | [Landing zones](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/), [implementation options](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/implementation-options), [deploy](https://learn.microsoft.com/azure/architecture/landing-zones/landing-zone-deploy), [Azure Policy](https://learn.microsoft.com/azure/governance/policy/overview), [Defender for Cloud](https://learn.microsoft.com/azure/defender-for-cloud/defender-for-cloud-introduction) |

## 24. Low-code (Power Platform)

| Legacy signal (evidence to look for) | Azure options | Choose when | Trade-offs / watch-outs | Decision node id | Official guidance link |
|---|---|---|---|---|---|
| Forms- and workflow-heavy line-of-business CRUD, InfoPath, SharePoint lists, Access, approval flows | (a) A Power Platform-led solution: Power Apps, Power Automate and Dataverse. (b) A pro-code core with governed Power Platform adjuncts | (a) Internal users, simple logic, governance in place (managed environments, DLP policies, ALM) and maker skills in `team-skills`. (b) Complex rules, a public channel or high volume | Power Platform must not replace the core stack without a separately approved disposition. Neither option is proven cheaper, faster, more secure or compliant without evidence. External users need Power Pages. Collect licensing and Dataverse capacity as facts | `low-code-option`, `disposition`, `team-skills` | [Power Apps](https://learn.microsoft.com/power-apps/powerapps-overview), [managed environments](https://learn.microsoft.com/power-platform/admin/managed-environment-overview), [DLP](https://learn.microsoft.com/power-platform/admin/wp-data-loss-prevention), [admin best practices](https://learn.microsoft.com/power-platform/guidance/adoption/admin-best-practices), [CoE starter kit](https://learn.microsoft.com/power-platform/guidance/coe/starter-kit) |

## Runtime and version facts

Facts as at 2026-10-27; verify before use. Pin exact major and minor versions in
`backend-stack` and `frontend-stack`. Never write open-ended versions such as "19+"
or "latest".

| Runtime | Status | Use in target | Source |
|---|---|---|---|
| .NET 10 | LTS. Released 11 Nov 2025; end of support 14 Nov 2028; patch 10.0.14 | Default for new .NET backends | [.NET support policy](https://dotnet.microsoft.com/platform/support/policy/dotnet-core), [releases](https://learn.microsoft.com/dotnet/core/releases-and-support) |
| .NET 8 (LTS) and .NET 9 (STS) | Both end support on 10 Nov 2026 | An already-modern component on either needs an upgrade decision now | [.NET support policy](https://dotnet.microsoft.com/platform/support/policy/dotnet-core) |
| .NET 11 | STS, expected Nov 2026 (release candidate at research time) | Avoid for long-lived targets unless the user accepts the STS cadence | [.NET support policy](https://dotnet.microsoft.com/platform/support/policy/dotnet-core) |
| .NET Framework | 4.6.2 to 4.8.1 follow the host Windows lifecycle; 4.6.2 ends 12 Jan 2027; 4.5.2 to 4.6.1 ended 26 Apr 2022; 3.5 SP1 is standalone on Windows Server 2019 and later | Rehost and Replatform only; check the host OS end date | [.NET Framework lifecycle](https://learn.microsoft.com/lifecycle/products/microsoft-net-framework), [lifecycle FAQ](https://learn.microsoft.com/lifecycle/faq/dotnet-framework) |
| Node.js 24 | Maintenance LTS since 20 Oct 2026; end of life 30 Apr 2028 | Acceptable if pinned with a planned upgrade | [Node.js releases](https://nodejs.org/en/about/previous-releases), [schedule](https://github.com/nodejs/Release/blob/main/schedule.json) |
| Node.js 26 | Enters LTS on 28 Oct 2026; end of life 30 Apr 2029 | Default build and runtime Node for new front ends once it is LTS | [Node.js releases](https://nodejs.org/en/about/previous-releases) |
| Node.js 22 | End of life 30 Apr 2027 | Upgrade before go-live | [Node.js releases](https://nodejs.org/en/about/previous-releases) |
| React | 19.3 released 9 Sep 2026; React Compiler 1.0 released Oct 2025 | Pin 19.x minor with a compatible TypeScript and toolchain | [React versions](https://react.dev/versions) |
| Java (Microsoft Build of OpenJDK) | LTS 25 (Sep 2025; earliest end of support Sep 2030), 21 (Sep 2028), 17 and 11 (Sep 2027) | Prefer 25 LTS for new Java targets; verify current LTS | [OpenJDK support](https://learn.microsoft.com/java/openjdk/support) |
| Azure AD B2C | End of sale to new customers 1 May 2025; P2 discontinued 15 Mar 2026; existing tenants supported until at least May 2030 | Use Entra External ID for new public identity | [B2C FAQ](https://learn.microsoft.com/azure/active-directory-b2c/faq#general) |
| Azure Cache for Redis (Basic, Standard, Premium) | Retires 30 Sep 2028 | Use Azure Managed Redis | [Retirement FAQ](https://learn.microsoft.com/azure/azure-cache-for-redis/retirement-faq) |
| SSRS | No new SSRS after SQL Server 2025; on-premises reporting consolidates into Power BI Report Server | Plan the reporting move in `reporting` | [Report Server migration](https://learn.microsoft.com/power-bi/report-server/migrate-report-server) |

## Official decision guides

* Strategy:
  * [6 Rs of modernisation](https://learn.microsoft.com/azure/app-modernization-guidance/plan/the-6-rs-of-application-modernization)
  * [evaluate strategies](https://learn.microsoft.com/azure/app-modernization-guidance/plan/evaluate-strategies-through-the-6-rs)
  * [plan](https://learn.microsoft.com/azure/app-modernization-guidance/plan/)
  * [get started](https://learn.microsoft.com/azure/app-modernization-guidance/get-started/)
  * [maturity model](https://learn.microsoft.com/azure/app-modernization-guidance/get-started/application-modernization-maturity-model)
  * [foundation](https://learn.microsoft.com/azure/app-modernization-guidance/foundation/)
  * [CAF 5 Rs](https://learn.microsoft.com/azure/cloud-adoption-framework/digital-estate/5-rs-of-rationalization)
  * [CAF replatform, refactor, rearchitect](https://learn.microsoft.com/azure/cloud-adoption-framework/modernize/modernization-cloud-replatform-refactor-rearchitect)
* Technology choices:
  * [overview](https://learn.microsoft.com/azure/architecture/guide/technology-choices/technology-choices-overview)
  * [compute](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree)
  * [containers](https://learn.microsoft.com/azure/architecture/guide/choose-azure-container-service)
  * [data stores](https://learn.microsoft.com/azure/architecture/guide/technology-choices/data-stores-getting-started)
  * [messaging](https://learn.microsoft.com/azure/service-bus-messaging/compare-messaging-services)
  * [hosting apps](https://learn.microsoft.com/azure/developer/intro/hosting-apps-on-azure)
* Identity:
  * [identity guide](https://learn.microsoft.com/azure/architecture/identity/identity-get-started)
  * [External ID](https://learn.microsoft.com/entra/external-id/external-identities-overview)
* Networking:
  * [hybrid connectivity](https://learn.microsoft.com/azure/networking/design-guide/hybrid-connectivity)
* Landing zones and well-architected design:
  * [landing zones](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/)
  * [CAF what's new](https://learn.microsoft.com/azure/cloud-adoption-framework/whats-new)
  * [Well-Architected Framework](https://learn.microsoft.com/azure/well-architected/)
  * [pillars](https://learn.microsoft.com/azure/well-architected/pillars)
  * [service guides](https://learn.microsoft.com/azure/well-architected/service-guides/)
  * [what's new](https://learn.microsoft.com/azure/well-architected/whats-new)
  * [WAF via Azure MCP Server](https://learn.microsoft.com/azure/developer/azure-mcp-server/tools/azure-well-architected-framework)
* Reliability:
  * [overview](https://learn.microsoft.com/azure/reliability/overview)
  * [availability zones](https://learn.microsoft.com/azure/reliability/availability-zones-overview)
  * [disaster recovery](https://learn.microsoft.com/azure/well-architected/design-guides/disaster-recovery)
  * [regions](https://learn.microsoft.com/azure/reliability/regions-list)
  * [pairs](https://learn.microsoft.com/azure/reliability/regions-paired)
* Data and jobs:
  * [SQL IaaS vs PaaS](https://learn.microsoft.com/azure/azure-sql/azure-sql-iaas-vs-paas-what-is-overview)
  * [SSRS to Power BI](https://learn.microsoft.com/power-bi/guidance/migrate-ssrs-reports-to-power-bi)
  * [SSIS migration](https://learn.microsoft.com/azure/data-factory/scenario-ssis-migration-overview)
  * [background jobs](https://learn.microsoft.com/azure/architecture/best-practices/background-jobs)
