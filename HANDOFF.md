# Current implementation handoff — 2026-12-09

PRs #1–#6 merged; main at 9be8c6ebaf19be4fc836360e7e47ef8771f5a8f0 at this increment. The 16 original Git blobs have been preserved byte-for-byte. All frozen parity CI passed after portable CPU profile. 32 unit tests before dashboard, snapshot test and both 360/1440 browser tests passed. Data branch has one audited distinct source qualification cycle, no live forecasts.

**Do not certify GO.** First Pages build succeeded; deploy API returned 404 (run 48261737171), requires owner Settings > Pages > GitHub Actions. ERA5 target diagnostic branch implementation/era5-target-parity-v1 commit 287df4d3e30119859de0e6fc3b119bf3e9d40815 got HTTP 401 because CDS_API_KEY not configured (run 48261668237). Owner should accept free CDS dataset terms, add repo Actions secret named CDS_API_KEY, rerun diagnostic. Do not expose key or attempt paid access; exact target equivalence against 4,197 A sums required, not historical A as prospective.

Operational increment implements explicit deployment after immutable data commits, daily descriptive evaluation, pinned data commit and ancestor-only rollback. Continue genuine work on label writer, source qualification (4 cycles), capture admission, quality and security, schema generation and public E2E. Keep capture disabled until G2 accepted. Natural 72h outcome + label latency required; no backdating, no synthetic live rows, no scientific GO, no paid resources.

State: evidence/gates/estado.json. Preserve originals and data, use normal PR, no force push. No duplicate jobs.