import json
import subprocess
from collections import Counter

print("Running Ruff (analysis mode)...")

# STEP 1: Run Ruff (NO FIX)
result = subprocess.run(
    ["python3", "-m", "ruff", "check", ".", "--output-format", "json"],
    capture_output=True,
    text=True,
)

if result.returncode not in (0, 1):
    print("Ruff execution failed:")
    print(result.stderr)
    exit(1)

# STEP 2: Parse output
output = result.stdout.strip()

if not output:
    print("No issues found.")
    data = []
else:
    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        print("Failed to parse Ruff JSON")
        exit(1)


# STEP 3: Severity mapping
def get_severity(code):
    if code.startswith("E"):
        return "Error"
    elif code.startswith("F"):
        return "Failure"
    elif code.startswith("B"):
        return "BugRisk"
    else:
        return "Info"


# STEP 4: Count issues
total_issues = len(data)
severity_counts = Counter(get_severity(item["code"]) for item in data)

error_count = severity_counts.get("Error", 0)
failure_count = severity_counts.get("Failure", 0)
bug_count = severity_counts.get("BugRisk", 0)


# STEP 5: Generate table rows
rows = ""

for item in data:
    severity = get_severity(item["code"])
    filename = item["filename"]

    rows += f"""
    <tr>
        <td class="file">{filename}</td>
        <td>{item["location"]["row"]}</td>
        <td class="rule">{item["code"]}</td>
        <td><span class="badge {severity}">{severity}</span></td>
        <td>{item.get("message", "")}</td>
    </tr>
    """

# STEP 6: HTML Template
html = f"""
<!DOCTYPE html>
<html>
<head>
<title>Ruff Report</title>

<style>
body {{
    font-family: Arial;
    background: #f4f6f8;
}}

.header {{
    background: #2c3e50;
    color: white;
    padding: 15px;
    text-align: center;
}}

.container {{
    padding: 20px;
}}

.cards {{
    display: flex;
    gap: 15px;
    margin-bottom: 20px;
}}

.card {{
    flex: 1;
    padding: 15px;
    color: white;
    border-radius: 10px;
    text-align: center;
}}

.total {{ background: #3498db; }}
.error {{ background: #e74c3c; }}
.failure {{ background: #f39c12; }}
.bug {{ background: #9b59b6; }}

.fix-box {{
    background: #ecf0f1;
    padding: 15px;
    border-left: 5px solid #27ae60;
    margin-bottom: 20px;
}}

code {{
    background: black;
    color: #00ff9c;
    padding: 10px;
    display: block;
    border-radius: 6px;
}}

table {{
    width: 100%;
    border-collapse: collapse;
    background: white;
}}

th, td {{
    padding: 10px;
    border-bottom: 1px solid #ddd;
}}

th {{
    background: #34495e;
    color: white;
}}

.badge {{
    padding: 4px 8px;
    border-radius: 5px;
    color: white;
}}

.Error {{ background: red; }}
.Failure {{ background: orange; }}
.BugRisk {{ background: purple; }}
.Info {{ background: gray; }}

.file {{
    font-family: monospace;
}}
</style>

</head>

<body>

<div class="header">
    <h2>Ruff Lint Report</h2>
</div>

<div class="container">

<div class="cards">
    <div class="card total">
        <h3>{total_issues}</h3>
        <p>Total Issues</p>
    </div>
    <div class="card error">
        <h3>{error_count}</h3>
        <p>Errors</p>
    </div>
    <div class="card failure">
        <h3>{failure_count}</h3>
        <p>Failures</p>
    </div>
    <div class="card bug">
        <h3>{bug_count}</h3>
        <p>Bug Risks</p>
    </div>
</div>

<div class="fix-box">
    <h3>How to Fix Issues</h3>
    <p>Run the following command to automatically fix most issues:</p>
    <code>ruff check . --fix</code>
    <code>ruff format .</code>

    <p>Then re-run the report to verify remaining issues.</p>
</div>

<table>
<thead>
<tr>
    <th>File</th>
    <th>Line</th>
    <th>Rule</th>
    <th>Severity</th>
    <th>Message</th>
</tr>
</thead>

<tbody>
{rows}
</tbody>

</table>

</div>
</body>
</html>
"""

# STEP 7: Save HTML
with open("ruff-report.html", "w") as f:
    
    f.write(html)

print("Report generated: ruff-report.html")

# STEP 8: Fail pipeline if issues exist
# if total_issues > 0:
#     print(f"Found {total_issues} issues. Failing pipeline...")
#     exit(1)
# else:
#     print("No issues found. Passing pipeline...")
#     exit(0)
