# M51: scoped equivalence
For a CNF with m clauses, create one vertex per literal occurrence. Connect
vertices in different clauses iff their literals are not opposite. Set k=m.
A satisfying assignment selects a true literal in every clause; these form
an m-clique. Conversely an m-clique has exactly one vertex per clause and
no contradictory literals, so its literals extend to a satisfying assignment.
This includes the empty conjunction (k=0) and empty clauses. Construction is
polynomial in the number of literal occurrences and clauses. The decision
instances are equivalent; this is not a proof of P=NP.

The implementation tests finite instances, including exhaustive small cases.
These tests are not a formal proof or independent reproduction. The assurance
function models gates only; its inputs are not authenticated certificates.
No equivalence between Millennium Problems is established. Formal proof,
independent reproduction, and evidence provenance remain outstanding.
