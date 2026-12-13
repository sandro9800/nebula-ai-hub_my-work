# product feedback analyst: groups Duolingo reviews and picks two priority themes
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from dotenv import load_dotenv

# folder of this script, NVIDIA endpoint and model
FOLDER = Path(__file__).resolve().parent
URL = "https://integrate.api.nvidia.com/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-bolt-e4b"

# read the API key from the .env file in this folder
load_dotenv(FOLDER / ".env")
API_KEY = os.environ["NVIDIA_API_KEY"]
headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

# load the reviews and remember every review id
source = json.loads((FOLDER / "duolingo-reviews.json").read_text(encoding="utf-8"))
reviews = source["reviews"]
ids = {review["id"] for review in reviews}

# request 1: ask the model to group similar reviews
prompt = (
    "Group similar reviews. Include every ID at least once and do not invent IDs. "
    'Return JSON: {"groups":[{"topic":"...","evidence_ids":["..."]}]}.'
)
data = {"product": source["product"], "reviews": [
    {"id": review["id"], "text": review["text"]} for review in reviews
]}
body = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": prompt},
        {"role": "user", "content": json.dumps(data)},
    ],
}
request = Request(URL, data=json.dumps(body).encode(), headers=headers)
with urlopen(request) as response:
    text = json.loads(response.read())["choices"][0]["message"]["content"].strip()

# the model sometimes wraps the JSON in ``` fences, remove them
if text.startswith("```"):
    text = text.strip("`").removeprefix("json").strip()
groups = json.loads(text)["groups"]

# collect the review ids for every topic
grouped = {}
for group in groups:
    grouped.setdefault(group["topic"], set()).update(group["evidence_ids"])

# every id must be used and no id may be invented
if set().union(*grouped.values()) != ids:
    raise ValueError("AI returned review IDs that do not match the source.")

# request 2: ask the model to choose two priority groups
prompt = (
    "Choose two high-priority groups based on user impact and review count. "
    "Use their exact topic names and give one recommendation each. Explain in "
    '2-3 sentences why the first matters. Return JSON: {"themes":[{"topic":"...",'
    '"recommendation":"..."}],"priority_rationale":"..."}.'
)
data = {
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
}
body = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": prompt},
        {"role": "user", "content": json.dumps(data)},
    ],
}
request = Request(URL, data=json.dumps(body).encode(), headers=headers)
with urlopen(request) as response:
    text = json.loads(response.read())["choices"][0]["message"]["content"].strip()

# remove ``` fences here too
if text.startswith("```"):
    text = text.strip("`").removeprefix("json").strip()
priorities = json.loads(text)

# build the report, the topic names must match the groups from request 1
report = []
for item in priorities["themes"]:
    if item["topic"] not in grouped:
        raise ValueError(f"AI returned an unknown topic: {item['topic']}")
    report.append({
        "topic": item["topic"],
        "report_count": len(grouped[item["topic"]]),
        "evidence_ids": sorted(grouped[item["topic"]]),
        "recommendation": item["recommendation"],
    })

# save the report and the short explanation next to this script
(FOLDER / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
(FOLDER / "priority_rationale.txt").write_text(priorities["priority_rationale"], encoding="utf-8")
print("Done. See report.json.")
