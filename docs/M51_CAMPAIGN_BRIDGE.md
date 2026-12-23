# M51 six-campaign bridge
The bridge schedules the six existing M50 finite probes through the M51 queue. It preserves observations, their digest, and explicit non-proof status. It does not generate hypotheses, execute full research campaigns, or independently verify evidence.

From the repository root, with the project installed or src on PYTHONPATH:
```python
from m51_campaign_bridge import new_state, evaluate
from m51_governed_research import Budget, ResearchState
state = new_state()
state.session(Budget(2, 2), evaluate)
checkpoint = state.checkpoint()  # caller must store durably
state = ResearchState.restore(checkpoint)
state.session(Budget(10, 10), evaluate)
```
Run python -m unittest discover -s tests -p 'test_m51_campaign_bridge.py'.
A supported status means only the finite probe's check passed. The digest identifies the observation, not an independently verified proof. The controller's estimated units do not enforce runtime or memory limits. M50 remains the base; no solution claim is made.
