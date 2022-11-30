# Project Governance

ARCOS is an open-source project released under the Apache License 2.0 and is not owned
by or affiliated with any employer of its contributors.

## Roles

- **Maintainer** — merges pull requests, cuts releases, and owns the roadmap. Currently
  the project founder (see `.github/CODEOWNERS`).
- **Contributor** — anyone who has had a pull request merged.
- **Adapter owner** — a contributor who maintains one integration (e.g. the Kubernetes
  executor) and reviews changes to it.

## Decision making

Day-to-day decisions are made in pull requests. Architecture-level decisions are proposed
as an ADR in `docs/adr/` and discussed in a pull request for at least five working days
before merge. The maintainer has final say when consensus is not reached, and records the
rationale in the ADR.

## Becoming a maintainer

Contributors with a sustained record of high-quality reviews and merged changes across
more than one module may be invited to become maintainers. The intent is for the project to
have at least three maintainers from different organizations before a 1.0 release.

## Path to a foundation

The roadmap targets submission to the CNCF Sandbox once the Kubernetes and Prometheus
adapters are stable. At that point governance will move to the foundation's model.
