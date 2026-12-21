"""Bounded extension modules for IMIA Ω."""
from .models import Claim, ClaimState, RunRecord, SystemGraph
from .causal import validate_dag, ancestors, descendants
from .orchestration import AgentSpec, Task, Orchestrator
from .experiments import Factor, generate_design
from .hypotheses import Hypothesis, HypothesisRegistry
from .optimization import IntegerProblem, solve_exhaustive

__all__ = ["Claim", "ClaimState", "RunRecord", "SystemGraph", "validate_dag",
           "ancestors", "descendants", "AgentSpec", "Task", "Orchestrator",
           "Factor", "generate_design", "Hypothesis", "HypothesisRegistry",
           "IntegerProblem", "solve_exhaustive"]
