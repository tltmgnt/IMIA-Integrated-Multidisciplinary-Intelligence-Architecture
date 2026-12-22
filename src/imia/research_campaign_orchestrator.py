"""Governed research campaign orchestration.

Creates campaign plans from an approved portfolio recommendation, requires a
separate governance receipt before execution, and delegates execution to the
existing ReproductionEngine. This module does not run untrusted code itself.
"""
import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone

from .reproduction_engine import ReproductionEngine


class CampaignError(ValueError):
    """Invalid campaign plan, approval, or execution request."""


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        raise CampaignError("campaign data must be finite JSON-compatible values")


class ResearchCampaignOrchestrator:
    GENESIS = "0" * 64

    def __init__(self, reproduction_engine, path=":memory:"):
        if not isinstance(reproduction_engine, ReproductionEngine):
            raise CampaignError("a ReproductionEngine instance is required")
        self.reproduction = reproduction_engine
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS campaign_events(
            seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT UNIQUE NOT NULL,
            campaign_id TEXT NOT NULL, event_type TEXT NOT NULL,
            payload_json TEXT NOT NULL, previous_hash TEXT NOT NULL,
            record_hash TEXT NOT NULL, created_at TEXT NOT NULL)""")
        self.db.executescript("""
        CREATE TRIGGER IF NOT EXISTS campaign_events_no_update
        BEFORE UPDATE ON campaign_events BEGIN SELECT RAISE(ABORT,'append-only campaign event ledger'); END;
        CREATE TRIGGER IF NOT EXISTS campaign_events_no_delete
        BEFORE DELETE ON campaign_events BEGIN SELECT RAISE(ABORT,'append-only campaign event ledger'); END;
        """)
        self.db.commit()

    @staticmethod
    def _text(value, field):
        if not isinstance(value, str) or not value.strip():
            raise CampaignError(field + " must be non-empty text")
        return value.strip()

    def _append(self, campaign_id, event_type, payload, now=None):
        timestamp = now or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise CampaignError("event timestamp must be timezone-aware")
        created = timestamp.astimezone(timezone.utc).isoformat()
        previous_row = self.db.execute(
            "SELECT record_hash FROM campaign_events ORDER BY seq DESC LIMIT 1").fetchone()
        previous = previous_row[0] if previous_row else self.GENESIS
        event = {"event_id":str(uuid.uuid4()),"campaign_id":campaign_id,
                 "event_type":event_type,"payload":payload,
                 "previous_hash":previous,"created_at":created}
        record_hash = hashlib.sha256(_canonical(event).encode()).hexdigest()
        with self.db:
            self.db.execute("""INSERT INTO campaign_events
                (event_id,campaign_id,event_type,payload_json,previous_hash,record_hash,created_at)
                VALUES(?,?,?,?,?,?,?)""",
                (event["event_id"],campaign_id,event_type,_canonical(payload),
                 previous,record_hash,created))
        return {**event,"record_hash":record_hash}

    @staticmethod
    def _validate_portfolio(report):
        if not isinstance(report,dict) or report.get("schema") != "imia.research-portfolio-optimization/1.0":
            raise CampaignError("valid IMIA research portfolio report required")
        if report.get("decision") != "HUMAN_REVIEW_AND_RESOURCE_AUTHORIZATION_REQUIRED":
            raise CampaignError("portfolio decision state is not recognized")
        selected = report.get("selected_project_ids")
        if not isinstance(selected,list) or not selected or len(selected)!=len(set(selected)):
            raise CampaignError("portfolio must contain unique selected project IDs")
        return set(selected)

    def create_campaigns(self, *, portfolio_report, campaign_plans, now=None):
        selected = self._validate_portfolio(portfolio_report)
        if not isinstance(campaign_plans,dict) or set(campaign_plans)!=selected:
            raise CampaignError("campaign plans must cover selected portfolio projects exactly")
        created = []
        for project_id in sorted(selected):
            plan = campaign_plans[project_id]
            if not isinstance(plan,dict):
                raise CampaignError("each campaign plan must be an object")
            campaign_id = self._text(plan.get("campaign_id"),"campaign_id")
            experiments = plan.get("experiments")
            if not isinstance(experiments,list) or not experiments:
                raise CampaignError("each campaign requires at least one experiment")
            normalized, ids = [], set()
            for item in experiments:
                if not isinstance(item,dict):
                    raise CampaignError("experiment plan must be an object")
                experiment_id = self._text(item.get("experiment_id"),"experiment_id")
                if experiment_id in ids:
                    raise CampaignError("experiment IDs must be unique within a campaign")
                ids.add(experiment_id)
                manifest = item.get("manifest")
                if not isinstance(manifest,dict):
                    raise CampaignError("each experiment requires a reproduction manifest")
                if manifest.get("experiment_id") != experiment_id:
                    raise CampaignError("manifest experiment_id must match plan")
                ReproductionEngine.validate_manifest(manifest)
                normalized.append({"experiment_id":experiment_id,"manifest":manifest,
                    "description":item.get("description","")})
            payload = {"project_id":project_id,"portfolio_report_id":portfolio_report.get("report_id"),
                "experiments":normalized,"approval":None,"executions":[]}
            if self.state(campaign_id) is not None:
                raise CampaignError("campaign_id already exists")
            created.append(self._append(campaign_id,"CAMPAIGN_PROPOSED",payload,now))
        return {"campaign_count":len(created),"campaigns":[
            {"campaign_id":e["campaign_id"],"project_id":e["payload"]["project_id"],
             "experiment_count":len(e["payload"]["experiments"]),"state":"PROPOSED"}
            for e in created],"execution_started":False,
            "portfolio_resources_committed":False,"claim_state_changed":False}

    def state(self, campaign_id):
        campaign_id = self._text(campaign_id,"campaign_id")
        rows = self.db.execute("""SELECT event_type,payload_json,created_at,record_hash
            FROM campaign_events WHERE campaign_id=? ORDER BY seq""",(campaign_id,)).fetchall()
        if not rows:
            return None
        initial = json.loads(rows[0][1])
        approval, executions = None, []
        for event_type, raw, created, record_hash in rows[1:]:
            payload=json.loads(raw)
            if event_type=="CAMPAIGN_APPROVED":
                approval=payload
            elif event_type=="EXPERIMENT_EXECUTED":
                executions.append(payload)
        if approval is None:
            status="PROPOSED"
        elif len(executions)==0:
            status="APPROVED"
        elif len(executions)<len(initial["experiments"]):
            status="PARTIALLY_EXECUTED"
        else:
            status="EXECUTION_RECORDED"
        return {"campaign_id":campaign_id,"project_id":initial["project_id"],
            "portfolio_report_id":initial["portfolio_report_id"],
            "experiments":initial["experiments"],"approval":approval,
            "executions":executions,"state":status}

    def approve_campaign(self, campaign_id, approval, governance_adapter):
        campaign_id=self._text(campaign_id,"campaign_id")
        current=self.state(campaign_id)
        if current is None:
            raise CampaignError("unknown campaign")
        if current["state"]!="PROPOSED":
            raise CampaignError("only proposed campaigns can be approved")
        if not callable(governance_adapter):
            raise CampaignError("governance approval adapter required")
        response=governance_adapter({"campaign_id":campaign_id,"approval_request":approval})
        if not isinstance(response,dict) or response.get("status")!="ACCEPTED":
            raise CampaignError("governance adapter did not accept campaign")
        if response.get("campaign_id")!=campaign_id:
            raise CampaignError("governance receipt campaign_id mismatch")
        receipt=response.get("receipt")
        if not isinstance(receipt,dict) or not receipt.get("reviewer") or not receipt.get("receipt_id"):
            raise CampaignError("approval receipt must identify reviewer and receipt_id")
        if response.get("decision")!="APPROVE_EXECUTION":
            raise CampaignError("governance receipt must explicitly approve execution")
        payload={"reviewer":receipt["reviewer"],"receipt_id":receipt["receipt_id"],
                 "decision":response["decision"],"receipt":receipt}
        self._append(campaign_id,"CAMPAIGN_APPROVED",payload)
        return {"campaign_id":campaign_id,"state":"APPROVED",
                "approval_receipt_id":receipt["receipt_id"]}

    def execute_experiment(self, campaign_id, experiment_id, runner, *, executor_id):
        campaign_id=self._text(campaign_id,"campaign_id")
        experiment_id=self._text(experiment_id,"experiment_id")
        current=self.state(campaign_id)
        if current is None:
            raise CampaignError("unknown campaign")
        if current["approval"] is None:
            raise CampaignError("campaign execution requires a recorded governance approval")
        if any(x["experiment_id"]==experiment_id for x in current["executions"]):
            raise CampaignError("experiment already has a recorded execution in this campaign")
        experiment=next((x for x in current["experiments"] if x["experiment_id"]==experiment_id),None)
        if experiment is None:
            raise CampaignError("experiment is not part of this campaign")
        run=self.reproduction.execute(experiment["manifest"],runner,executor_id=executor_id)
        payload={"experiment_id":experiment_id,"reproduction_run_id":run["run_id"],
                 "reproduction_status":run["status"],"output_digest":run["output_digest"],
                 "record_hash":run["record_hash"],"executor_id":executor_id}
        event=self._append(campaign_id,"EXPERIMENT_EXECUTED",payload)
        return {"campaign_id":campaign_id,"experiment_id":experiment_id,
            "reproduction_run_id":run["run_id"],"reproduction_status":run["status"],
            "campaign_event_hash":event["record_hash"],
            "claim_state_changed":False,"scientific_resolution_established":False}

    def verify_ledger(self):
        previous=self.GENESIS
        checked=0
        rows=self.db.execute("""SELECT event_id,campaign_id,event_type,payload_json,
            previous_hash,record_hash,created_at FROM campaign_events ORDER BY seq""")
        for row in rows:
            event={"event_id":row[0],"campaign_id":row[1],"event_type":row[2],
                "payload":json.loads(row[3]),"previous_hash":row[4],"created_at":row[6]}
            actual=hashlib.sha256(_canonical(event).encode()).hexdigest()
            if row[4]!=previous or actual!=row[5]:
                return {"valid":False,"records_checked":checked,"failed_event_id":row[0]}
            previous=row[5]
            checked+=1
        return {"valid":True,"records_checked":checked,"head_hash":previous}

    def close(self):
        self.db.close()
