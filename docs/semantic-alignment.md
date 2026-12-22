# Semantic alignment registry

Alignment records bind an obligation and candidate to their exact statements and the obligation source digest. They record assumptions, scope, justification, reviewer and review status.

The assess function validates bindings, rejects stale or duplicate records, and returns deterministic review rows. An accepted alignment is a recorded assertion, not a verified proof. Reviewer identity is supplied by the caller and is not authenticated. Independent review must be established outside this module. No candidate or obligation state is changed.

The registry does not establish logical implication, verify assumptions, or discharge proof obligations. Review the actual argument and its scope before relying on it.
