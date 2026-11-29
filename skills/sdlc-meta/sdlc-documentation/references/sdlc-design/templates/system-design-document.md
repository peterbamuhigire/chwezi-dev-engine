# System Design Document

Use this template for a system or major change with architecture decisions to make. Give reviewers the detail they need to challenge the decision. Omit inapplicable concerns with a reason. The inventory example at the end illustrates one project's module contract.

## 1. Decision and requirements

Identify the revision, design owner, decision needed and status. Cite the approved requirements and constraints, actors, priority, exclusions and existing controls. For each quality requirement name the stimulus, operating conditions, observable response, measure, owner and source. List unresolved targets beside the decisions they affect.

## 2. Context and critical path

Draw the boundary around the system and label each external actor and data exchange. Follow one request, write or background job from entry through acknowledgement, durable state and subsequent read. Mark sync calls, asynchronous work, trust boundaries and authoritative versus derived data. Show what the caller sees on a retry after losing the response.

## 3. Demand and limits

| Operation and busy interval | Input, units, evidence or assumption | Calculation and result | First limiting resource | Change that would reverse the choice |
|---|---|---|---|---|
| [Critical flow] | [Rate, size, duration or skew from the brief] | [Show the arithmetic] | [Constraint with supporting evidence] | [Break-even or measurement] |

Use quantities that can affect this design. Check bursts and hot keys as relevant. Size durable bytes over the retention window including copies and indexes when material. For queues, compare arrival and completion rates during a burst and during recovery. If capacity is unknown, specify the experiment and expected result that would settle it.

## 4. Components, contracts and data

For each responsibility identify the owning module, data and keys, interface, callers, dependency direction, and where it runs. Describe validation, identity and permissions at the boundary, consistency promised to readers, concurrency and duplicate handling. Document tenancy where applicable and show how an unauthorised caller is denied. Give copies a freshness bound, deletion path and rebuild owner. Include deployment and component views with labels that agree with the flow.

## 5. Failure, operation and change

| Failure or change | Observable user effect and invariant | Signal, population and window | Bounded recovery and accountable role | Verification case |
|---|---|---|---|---|
| [Highest-consequence fault] | [Allowed degraded result and forbidden outcome] | [What operators can see] | [Action, limit and reconciliation] | [Trigger, expected state and evidence] |

Name shared failure domains, access and revocation boundaries, audit purpose, permitted fields and retention authority. Include accepted writes during migration, the rollback boundary and post-recovery validation. Specify release, monitoring and restore rehearsals that the proposed design depends on.

## 6. Decisions and delivery

Compare viable alternatives with the same demand, service quality and operating horizon. Account for integration, on-call burden, migration and exit. Record the chosen option, strongest counterargument, consequences, decision owner, status and revisit trigger in the ADR. Link each material requirement to the component or interface, implementation slice, normal and failure tests, evidence and outstanding action. Distinguish calculations and unrun tests from measurements and completed rehearsals.

## Reviewing the document

Have a second reader reproduce the decisive estimate, then change the busiest interval or remove a dependency. Trace the response against the original requirement. For systems with search or ranking, compare a baseline on representative queries and trace stale or revoked content through the serving path. Return disagreements about intent or acceptable risk to the owner.

## Example of a module contract in a franchise ERP

```markdown
### Module: Inventory Management

| Attribute | Value |
|-----------|-------|
| Responsibility | Track stock levels, movements, valuations across locations |
| Owner | Backend Team |
| Dependencies | Products module, Locations module, Auth module |
| Data Owned | stock_movements, stock_levels, warehouses, stock_adjustments |
| API Endpoints | /api/inventory/* |
| Panels | /public/ (franchise admin), /adminpanel/ (reports only) |

**Interfaces Provided:**
- GET /api/inventory/stock-levels.php?product_id=X
- POST /api/inventory/stock-adjustment.php
- Triggers: stock level update on invoice creation

**Interfaces Consumed:**
- Products API: product details and pricing
- Auth middleware: franchise_id extraction, permission checks
```

**Back to:** [SDLC Design Skill](../../sdlc-design.md) | **Related:** [Technical Specification](technical-specification.md) | [Database Design](database-design-document.md)
