from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
WORKSPACE_DIR = DATA_DIR / "workspaces"
ARTIFACT_DIR = DATA_DIR / "artifacts"
DB_PATH = DATA_DIR / "shipit.sqlite"
PROVIDER_PATH = DATA_DIR / "provider.json"

MAX_AGENT_ITERATIONS = 12
MAX_REPAIR_ATTEMPTS = 2
COMMAND_TIMEOUT_SECONDS = 40
PREVIEW_HOST = "127.0.0.1"
