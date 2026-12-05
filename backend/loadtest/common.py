import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

DEPARTMENTS = ["hr", "finance", "logistics", "sales", "it"]
USERS = [f"load_user_{i}" for i in range(50)]
PASSWORD = "loadtest-password"
