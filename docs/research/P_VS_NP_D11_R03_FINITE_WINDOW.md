# D11-R03 finite-window semantics

## Added

`formal/lean/IMIA/PvsNP/SingleTapeFiniteWindow.lean` defines a finite tape
window indexed by `Fin width`, with a designated blank cell supplied for
missing exterior neighbors. It defines a synchronous transition layer by
applying the existing `localStepCell` rule at every position.

Proved:
- the update is exactly the boundary-aware local rule;
- interior positions use their actual left, center, and right cells;
- the left and right boundary accessors return the designated blank when
  the corresponding neighbor index is outside the window.

## Important boundary limitation

Blank padding is a definition of the finite-window model, not proof that it
faithfully simulates the infinite tape for T steps. A head that moves outward
from a boundary can be lost from the represented window. The next proof
obligation must establish a no-head-escape condition (or use a sufficiently
wide guarded window) and relate the finite-window layers to the infinite-tape
`stepConfig` layers.

This increment is semantic finite-window infrastructure. It does not yet
instantiate the Boolean circuit layer, prove T-step circuit/configuration
correspondence, construct an acceptance output, or prove uniform generation
and polynomial size.

No P vs NP conclusion is claimed.
