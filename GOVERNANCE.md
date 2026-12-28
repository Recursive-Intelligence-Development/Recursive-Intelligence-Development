# Project governance

## Project scope

RID is a research and engineering programme. RID Architecture describes the research identity and concepts; RIDPy is the Python implementation. Changes should preserve that distinction and document which layer they affect.

## Current governance

The repository is currently maintainer-led. The repository maintainer is responsible for:

- maintaining project direction and release scope;
- reviewing and integrating contributions;
- coordinating security and conduct reports;
- maintaining release and compatibility policies;
- documenting decisions that materially affect public APIs, packaging, or research claims.

The project does not currently claim a formal steering committee, elected roles, or a multi-maintainer approval process. Governance may evolve as the contributor community grows.

## Decision-making

Technical proposals should state the problem, alternatives, trade-offs, compatibility impact, and supporting evidence. Decisions should be made in the open where practical, with private handling reserved for security reports and sensitive conduct matters.

The maintainer may accept, request changes to, defer, or decline contributions based on project scope, technical quality, maintainability, safety, and available capacity. Opening an issue or pull request does not guarantee acceptance.

## Releases

Release versions, compatibility guarantees, qualification requirements, and publication status are defined by the package metadata and release documentation. A passing CI run alone does not constitute a release. Stable releases require the repository's documented release qualification and protected publication process.

## Community standards

All contributors are expected to follow the [Code of Conduct](CODE_OF_CONDUCT.md) and [Contributing Guidelines](CONTRIBUTING.md). Security disclosures must follow [SECURITY.md](SECURITY.md).
