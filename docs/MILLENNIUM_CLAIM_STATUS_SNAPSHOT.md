# Clay Millennium Problem Status Snapshot

**Snapshot date:** 2026-12-21  
**Authority:** Clay Mathematics Institute (CMI)

This status snapshot separates CMI's page labels from public announcements concerning claimed resolutions. It is a dated research-routing record, not an independent assessment of any proof.

## Important developments

- **Riemann Hypothesis:** CMI's 4 December 2026 update reports an announcement on 20 November 2026 that a proof had been found and formally verified. CMI says it will monitor the journey toward rigorous human understanding. The CMI problem page is labeled Active. IMIA records this as an announcement under CMI monitoring, not an accepted solution.
  - CMI update: https://www.claymath.org/news/millennium-prize-problems-update/
  - Problem page: https://www.claymath.org/millennium/riemann-hypothesis/

- **Navier–Stokes:** CMI's 11 September 2026 statement says the problem has apparently been settled and calls for the work to be analysed and interrogated. IMIA records this as an announcement under CMI monitoring, not an accepted solution.
  - CMI statement: https://www.claymath.org/year_type/2026/
  - Problem page: https://www.claymath.org/millennium/Navier-Stokes-Equation/

The other four problem pages reviewed for this snapshot are labeled Unsolved by CMI: Yang-Mills and the Mass Gap, Hodge, Birch and Swinnerton-Dyer, and P vs NP.

## Engineering policy

1. Never treat an announcement, abstract, preprint, or automated formal-check badge as CMI prize acceptance.
2. Preserve the original Clay problem statement and the exact scope of any claimed resolution.
3. For announced proofs, add separate claim records with authorship, versioned source artifacts, dependency maps, independent reviews, and reproduction results.
4. Keep solution_claim false until a separately governed review process authorizes a change.
5. Recheck CMI before each research campaign; this snapshot is not live status.

Programmatic API:

```python
from imia.millennium_claim_status import status_snapshot

snapshot = status_snapshot()
```
