"""Set repository metadata locally without creating a repository or uploading files."""

import argparse
import json
import re
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("repo", help="GitHub owner/repository")
parser.add_argument("--maintainer", help="GitHub username, defaults to owner")
args = parser.parse_args()
if not re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", args.repo):
    parser.error("Expected GitHub owner/repository")
owner = args.maintainer or args.repo.split("/")[0]
if not re.fullmatch(r"[a-zA-Z0-9-]+", owner):
    parser.error("Invalid username")
manifest = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "ourtime"
    / "manifest.json"
)
data = json.loads(manifest.read_text())
url = f"https://github.com/{args.repo}"
data.update(
    documentation=url + "#readme",
    issue_tracker=url + "/issues",
    codeowners=["@" + owner],
)
manifest.write_text(json.dumps(data, indent=2) + "\n")
print("Local manifest updated. Nothing uploaded.")
