"""Read the optional technical review tables in plan.md. No Markdown runs as HTML."""

from __future__ import annotations

import re

TABLES = {
    "Service Ownership": ("services", r"S\d+", "ID|Service|Today|Target|Excludes"),
    "Functional Requirements": ("requirements", r"FR-\d+", "ID|Behavior|Check"),
    "Interactions": ("flows", r"I\d+", "ID|Requirements|From|To|Today|Target|Failure"),
    "Contracts": ("contracts", r"C\d+", "ID|Requirements|Service|Kind|Name|Today|Target|Access"),
    "Review Questions": ("questions", r"Q\d+", "ID|About|Question|Recommendation|Alternative|Impact"),
}


def table(text, heading, pattern, columns):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return []
    fields = columns.lower().split("|")
    result = []
    for index, line in enumerate(lines):
        cells = [part.strip().replace(r"\|", "|") for part in
                 re.split(r"(?<!\\)\|", line.strip("|"))]
        if len(cells) != len(fields) or not all(cells):
            raise ValueError(f"{heading} row {index + 1}: expected {columns}")
        if index == 0:
            if [s.lower() for s in cells] != fields:
                raise ValueError(f"{heading}: expected {columns}")
        elif index == 1:
            if not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                raise ValueError(f"{heading}: missing Markdown separator")
        else:
            if not re.fullmatch(pattern, cells[0]):
                raise ValueError(f"{heading}: invalid ID {cells[0]!r}")
            result.append(dict(zip(fields, cells)))
    if not result:
        raise ValueError(f"{heading}: missing data rows")
    return result


def review_data(name, sections, tasks, checks, decision_re):
    sections = {heading.lower(): body.strip() for heading, body in sections.items()}
    text = sections.get("__preamble__", "")
    title = re.search(r"^#\s+(?:Project:\s*)?(.+)", text, re.M | re.I)
    data = {"project": name, "title": title[1].strip() if title else name, "tasks": tasks}
    for heading, (key, pattern, columns) in TABLES.items():
        data[key] = table(sections.get(heading.lower(), ""), heading, pattern, columns)

    def body(key):
        return sections.get(key, "").replace("**", "").strip()

    for key in ("goal", "context", "scope", "constraints", "implementation approach", "trade-offs"):
        data[key] = body(key)
    data["decisions"] = []
    for line in sections.get("key decisions", "").splitlines():
        match = decision_re.match(line)
        if match:
            data["decisions"].append({"id": match[1].upper(),
                "text": line[match.end():].replace("**", "").strip(" —:-")})

    def ids(key):
        values = [row["id"] for row in data[key]]
        if len(set(values)) != len(values):
            raise ValueError(f"Duplicate ID in {key}")
        return set(values)

    services = ids("services")
    requirements = ids("requirements")
    if not requirements:
        raise ValueError("Add Functional Requirements to the design draft first")
    references = services | requirements | ids("contracts") | ids("flows") | ids("decisions") | {"W1"}
    ids("questions")
    results = {}
    for row in table(checks, "Requirement Checks", r"FR-\d+", "ID|Result|Evidence"):
        if row["id"] not in requirements or row["id"] in results:
            raise ValueError(f"Unknown or repeated requirement check {row['id']}")
        results[row["id"]] = row
        if row["result"] not in ("Pending", "Passed", "Failed"):
            raise ValueError(f"{row['id']}: use Pending, Passed or Failed")
        if row["result"] != "Pending" and row["evidence"] in ("-", "—"):
            raise ValueError(f"{row['id']}: a test result needs evidence")
    for req in data["requirements"]:
        req.update(results.get(req["id"], {"result": "Pending", "evidence": "—"}))
    for row in data["flows"] + data["contracts"]:
        for key in ("from", "to", "service"):
            if key in row and row[key] not in services:
                raise ValueError(f"{row['id']}: unknown service {row[key]}")
        row["requirements"] = row["requirements"].replace(",", " ").split()
        if not row["requirements"] or set(row["requirements"]) - requirements:
            raise ValueError(f"{row['id']}: check requirement IDs")
    for row in data["questions"]:
        if row["about"] not in references:
            raise ValueError(f"{row['id']}: unknown review target {row['about']}")
    for row in tasks:
        row["requirements"] = re.findall(r"\[(FR-\d+)\]", row["text"])
        if set(row["requirements"]) - requirements:
            raise ValueError(f"Unknown requirement on task {row['text']}")
    return data
