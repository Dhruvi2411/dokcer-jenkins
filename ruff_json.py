import subprocess
import json
import sys
from datetime import datetime


def run_ruff(path="."):
    try:
        result = subprocess.run(
            ["ruff", "check", path, "--output-format", "json"],
            capture_output=True,
            text=True,
            check=False
        )

        output = result.stdout.strip()

        if not output:
            print("No ruff issues found.")
            return []

        try:
            data = json.loads(output)
        except json.JSONDecodeError:
            print("Failed to parse ruff JSON output")
            print(output)
            return []

        return data

    except FileNotFoundError:
        print("Ruff is not installed or not in PATH")
        sys.exit(1)


def save_report(data, filename="ruff_report.json"):
    report = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "tool": "ruff",
        "issues": data
    }

    with open(filename, "w") as f:
        json.dump(report, f, indent=2)

    print(f"Report saved to {filename}")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "."
    ruff_data = run_ruff(path)

    save_report(ruff_data)

    total_issues = len(ruff_data)

    if total_issues > 0:
        print(f"Found {total_issues} issues. Failing pipeline...")
        sys.exit(1)
    else:
        print("No issues found. Passing pipeline...")
        sys.exit(0)