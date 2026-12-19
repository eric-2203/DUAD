from pathlib import Path
import subprocess
import sys


project_root = Path(__file__).resolve().parent
report_dir = project_root / "test-results"
report_dir.mkdir(exist_ok=True)

command = [
    sys.executable,
    "-m",
    "pytest",
    "-q",
    "tests",
    f"--junitxml={report_dir / 'junit.xml'}",
]

result = subprocess.run(command, cwd=project_root)
raise SystemExit(result.returncode)