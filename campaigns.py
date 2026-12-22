"""Six-slot dossier adapter. Imports externally produced artifacts; does not run experiments."""
import hashlib
import json
from pathlib import Path
from controller import Controller

SLOTS = tuple(f'campaign-{i}' for i in range(1, 7))


def artifact(path):
    p = Path(path)
    data = p.read_bytes()
    if not data:
        raise ValueError('empty artifact')
    return {'path': str(p), 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}


def dossier(controller, campaign, claim, version, output):
    if campaign not in SLOTS:
        raise ValueError('unknown campaign slot')
    # Evaluate and log policy decision using the persistent controller.
    a = artifact(output)
    decision = controller.accept(claim, version)
    return {'campaign': campaign, 'claim': claim, 'version': version,
            'artifact': a, 'accepted': decision.accepted,
            'reasons': list(decision.reasons),
            'execution_status': 'not_verified_by_adapter'}


def summarize(dossiers):
    by_slot = {}
    for d in dossiers:
        slot = d['campaign']
        if slot not in SLOTS or slot in by_slot:
            raise ValueError('unknown or duplicate campaign')
        by_slot[slot] = d
    return {'campaigns': [by_slot[s] for s in SLOTS if s in by_slot],
            'missing': [s for s in SLOTS if s not in by_slot],
            'accepted_count': sum(bool(d['accepted']) for d in by_slot.values()),
            'note': 'Acceptance is a policy decision; execution and artifact content are not verified.'}


def write_report(path, dossiers):
    Path(path).write_text(json.dumps(summarize(dossiers), indent=2) + '\n', encoding='utf-8')
