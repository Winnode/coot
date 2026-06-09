# COOT — Canton Validator Operations & Observability Toolkit

Open-source (Apache-2.0), vendor-neutral operations stack for Canton validator /
participant / super-validator (SV) nodes.

This repository is the working prototype referenced by the Canton Development Fund
proposal *"Canton Validator Operations & Observability Toolkit"*. It demonstrates
the Milestone 1 surface (observability pack) as runnable code so reviewers can see
technical capability, not just a description.

## What's here today (prototype)

```
coot/
├── docker-compose.yml          # one-command observability stack
├── exporter/                   # derived-metrics exporter for Canton nodes
│   ├── canton_exporter.py
│   ├── requirements.txt
│   └── Dockerfile
├── prometheus/
│   ├── prometheus.yml          # scrape config (node metrics + exporter)
│   └── rules/canton-alerts.yml # alerting rule library w/ rationale
├── alertmanager/
│   └── alertmanager.yml
├── grafana/
│   └── provisioning/           # dashboards + datasource as code
│       ├── datasources/datasource.yml
│       └── dashboards/
│           ├── dashboards.yml
│           └── canton-node-health.json
├── scripts/
│   ├── backup.sh               # consistent participant DB backup (M2 preview)
│   ├── restore.sh              # verified restore (M2 preview)
│   └── healthcheck.py          # operational readiness report (pass/fail)
└── helm/                       # K8s packaging (M3 preview, skeleton)
    └── coot/
        ├── Chart.yaml
        └── values.yaml
```

## Quick start

Requirements: Docker + Docker Compose.

```bash
cd coot
# point the exporter at your Canton node's admin/metrics endpoints in .env
cp .env.example .env
docker compose up -d
```

Then open:

- Grafana: http://localhost:3000  (admin / admin on first run)
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093

The bundled "Canton Node Health" dashboard populates as soon as the exporter can
reach a node. With no node reachable, panels show "No data" — the stack still
comes up so you can validate wiring.

## How it maps to the proposal milestones

| Proposal milestone | Status in this prototype |
|---|---|
| M1 — Observability pack (metrics, dashboards, alerts, compose) | Implemented here |
| M2 — Ops automation & DR (backup/restore, pruning, healthcheck) | Preview scripts in `scripts/` |
| M3 — K8s packaging, SV/multi-sync, hardening | Helm skeleton in `helm/` |

## Design principles

- **Read-only / additive.** COOT only *reads* the metrics, health endpoints, and
  admin APIs a Canton node already exposes. It never modifies node binaries, the
  protocol, ledger semantics, reward logic, or traffic accounting.
- **Standard tooling.** Prometheus + Grafana + Alertmanager + Helm, so it composes
  with operators' existing stacks instead of replacing them.
- **Provisioned as code.** Dashboards, datasources, and alert rules are version-
  controlled files, not click-built artifacts.

## License

Apache-2.0.
