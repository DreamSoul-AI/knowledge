"""Legacy import/CLI entry. Keep the caller's exact --store and original schema."""
from pathlib import Path
import runpy

root = Path(__file__).resolve().parents[2]
if root.name == "coordination" and root.parent.name == "agent":
    root = root.parents[1] / "conversation"
script = root / "conversation-management/scripts/agent_dispatch_state.py"
if not script.is_file():
    raise ImportError("Missing matching conversation-management/scripts/agent_dispatch_state.py")
if __name__ == "__main__":
    runpy.run_path(str(script), run_name="__main__")
else:
    _journal = runpy.run_path(str(script))
    JournalError = _journal["JournalError"]
    initialize = _journal["initialize"]
    claim, finish, reconcile = (_journal[name] for name in ("claim", "finish", "reconcile"))
