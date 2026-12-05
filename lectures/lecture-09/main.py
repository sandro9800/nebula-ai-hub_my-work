import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from dotenv import load_dotenv

FOLDER = Path(__file__).resolve().parent
URL = "https://integrate.api.nvidia.com/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-bolt-e4b"
load_dotenv(FOLDER / ".env")
API_KEY = os.environ["NVIDIA_API_KEY"]


def ask(prompt, data):
    request = Request(
        URL,
        data=json.dumps({
            "model": MODEL,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": json.dumps(data)},
            ],
        }).encode(),
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
    )
    with urlopen(request) as response:
        return json.loads(json.loads(response.read())["choices"][0]["message"]["content"])


source = json.loads((FOLDER / "duolingo-reviews.json").read_text(encoding="utf-8"))
reviews = source["reviews"]
ids = {review["id"] for review in reviews}

groups = ask(
    "Group similar reviews. Include every ID at least once and do not invent IDs. "
    'Return JSON: {"groups":[{"topic":"...","evidence_ids":["..."]}]}.',
    {"product": source["product"], "reviews": [
        {"id": review["id"], "text": review["text"]} for review in reviews
    ]},
)["groups"]

grouped = {}
for group in groups:
    grouped.setdefault(group["topic"], set()).update(group["evidence_ids"])
if set().union(*grouped.values()) != ids:
    raise ValueError("AI returned review IDs that do not match the source.")

priorities = ask(
    "Choose two high-priority groups based on user impact and review count. "
    "Use their exact topic names and give one recommendation each. Explain in "
    '2-3 sentences why the first matters. Return JSON: {"themes":[{"topic":"...",'
    '"recommendation":"..."}],"priority_rationale":"..."}.',
    {
        "product": source["product"],
        "groups": [
            {
                "topic": topic,
                "reviews": [
                    {"id": review["id"], "text": review["text"]}
                    for review in reviews
                    if review["id"] in evidence_ids
                ],
            }
            for topic, evidence_ids in grouped.items()
        ],
    },
)

report = [
    {
        "topic": item["topic"],
        "report_count": len(grouped[item["topic"]]),
        "evidence_ids": sorted(grouped[item["topic"]]),
        "recommendation": item["recommendation"],
    }
    for item in priorities["themes"]
]
(FOLDER / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
(FOLDER / "priority_rationale.txt").write_text(
    priorities["priority_rationale"], encoding="utf-8"
)
print("Done. See report.json.")
