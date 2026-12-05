"""Probe PR 824 approval weaknesses on a scratch project (no repo writes)."""
import sys, tempfile
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, sys.argv[1])  # worktree root, passed as argument
from lib.checkpoint import init_project, write_checkpoint, read_checkpoint, CheckpointValidationError
from tests.contracts.test_phase0_contracts import sample_artifact

PIPE = "framework-smoke"

def run(label, **kw):
    d = Path(tempfile.mkdtemp(prefix="probe-", dir=sys.argv[2]))
    init_project("p", title="P", pipeline_type=PIPE, pipeline_dir=d)
    try:
        write_checkpoint(d, "p", "research", "completed",
                         {"research_brief": sample_artifact("research_brief")},
                         pipeline_type=PIPE, **kw)
        cp = read_checkpoint(d, "p", "research")
        print(f"{label}: ACCEPTED status={cp['status']} human_approved={cp['human_approved']} "
              f"policy={cp.get('checkpoint_policy')} automated={cp.get('automated_approval')}")
    except CheckpointValidationError as e:
        print(f"{label}: REFUSED {str(e)[:110]}")

now = datetime.now(timezone.utc).isoformat()
# A1: the caller itself chooses the policy; no human-signed config is involved
run("A1 caller picks autonomous, no record", checkpoint_policy="autonomous")
run("A2 caller picks autonomous + record, reviewer any string",
    checkpoint_policy="autonomous",
    automated_approval={"reviewer": "anyone", "timestamp": now, "verdict": "pass", "evidence_paths": ["x"]})
# A3: timestamp not checked
run("A3 empty timestamp", checkpoint_policy="autonomous",
    automated_approval={"reviewer": "r", "timestamp": "", "verdict": "pass", "evidence_paths": ["x"]})
# A4: evidence path need not exist or be a hash
run("A4 evidence path does not exist, no sha256", checkpoint_policy="autonomous",
    automated_approval={"reviewer": "r", "timestamp": now, "verdict": "pass",
                        "evidence_paths": ["/nonexistent/file.json"]})
# A5: flag set by the caller, not verified against the artifact content
run("A5 record for a different artifact content accepted", checkpoint_policy="autonomous",
    automated_approval={"reviewer": "r", "timestamp": now, "verdict": "pass", "evidence_paths": ["other.json"]})
# B: the human flag still accepted with no identity
run("B  human_approved=True, no identity", human_approved=True)
