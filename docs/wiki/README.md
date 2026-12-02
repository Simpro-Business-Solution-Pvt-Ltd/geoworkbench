# GeoWorkbench Wiki

This wiki is the long-form documentation home for the GeoWorkbench coal borehole correction system.

For UAT and stakeholder walkthroughs, start with **Reliance UAT Story And Demo Script**. It is the current canonical narrative for what to show, what to test, what value to discuss, and which future use cases are planned.

## Sections

- `user-manual/` - field user and central geologist workflows.
- `admin-manual/` - project setup, user roles, dictionaries, layouts, and templates.
- `architecture/` - system architecture, module boundaries, data flow, and deployment architecture.
- `data-model/` - canonical schemas, versioning, audit, display settings, and import/export mappings.
- `api/` - API reference, generated OpenAPI notes, webhooks, and integration contracts.
- `deployment/` - local, on-prem, cloud, backup, monitoring, and troubleshooting guides.

## Documentation Principle

Every milestone should update this wiki as part of delivery. The system should be explainable to geologists, administrators, IT teams, and future developers without relying on verbal handover.

## User Manuals

- [Stakeholder Empathy Maps And Acceptance Journeys](user-manual/stakeholder-acceptance-guide.md)
- [Parallel Developer Test Pack](user-manual/parallel-developer-test-pack.md)
- [Reliance UAT Story And Demo Script](user-manual/reliance-uat-story-and-demo-script.md)
- [Field PWA](user-manual/field-pwa.md)
- [Reliance UAT Test Cases](user-manual/uat-test-cases.md)
- [Workbench User Manual](user-manual/borehole-workbench.md)
- [User Manual (illustrated)](user-manual/illustrated-user-manual.md): full web and Field PWA manual with screenshots; PDF at `frontend/public/wiki/user-manual/GeoWorkbench-User-Manual.pdf`
- [Import, Merge, And Export Templates](../import-export-template-user-manual.md)
- [UAT Demo Readiness](uat-demo-readiness.md)

## Documentation Status

The repository also contains earlier planning documents under `docs/`. Treat those as background material unless they are linked from this wiki. The current UAT-facing docs are:

- `docs/wiki/user-manual/reliance-uat-story-and-demo-script.md`
- `docs/wiki/user-manual/field-pwa.md`
- `docs/wiki/user-manual/uat-test-cases.md`
- `docs/wiki/user-manual/borehole-workbench.md`
- `docs/import-export-template-user-manual.md`
- `docs/wiki/uat-demo-readiness.md`

Developer and deployment documents remain under `docs/wiki/architecture/` and `docs/wiki/deployment/`.

## Current Architecture Guides

- [UAT Demo Readiness](uat-demo-readiness.md)
- [Development Architecture](architecture/development-architecture.md)
- [Backend Architecture](architecture/backend-architecture.md)
- [Frontend Architecture](architecture/frontend-architecture.md)
- [Access Control](architecture/access-control.md): sign-in on every route, Access Matrix permissions and how to protect a new route
- [PoC Hardening Changes (December 2026)](architecture/poc-hardening-2026-12.md): performance, units, approval, access control and PWA retry changes, then upload checks, field photos as coreboxes, faster LAS merge/export, LAS header, SPR mapping and PWA form fixes, with file pointers. Ends with the retest results, the known open issues and notes for developers
- [Workbench UI Management Architecture](architecture/workbench-ui-management.md)
- [LogWidget Architecture](architecture/log-widget.md)
- [Formula Curves Proposal](architecture/formula-curves-proposal.md)
- [Workbench Interaction Architecture](architecture/workbench-interaction-architecture.md)
- [System Workflows](architecture/system-workflows.md)
- [Refinement Guide](architecture/refinement-guide.md)
- [Reliance UAT Server Package](deployment/uat-server-package.md)
