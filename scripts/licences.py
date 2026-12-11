"""Write THIRD_PARTY_LICENSES.md for the packages shipped in the application."""

import json
import re
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def python_packages() -> list[tuple[str, str, str]]:
    seen: dict[str, tuple[str, str, str]] = {}
    queue = ["cellguard"]
    while queue:
        name = queue.pop()
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue  # a dependency for another platform
        meta = dist.metadata
        licence = meta.get("License-Expression") or next(
            (c.split("::")[-1].strip() for c in meta.get_all("Classifier", [])
             if c.startswith("License ::")), "") or (meta.get("License") or "see package")
        seen[meta["Name"].lower()] = (meta["Name"], dist.version, licence.splitlines()[0][:60])
        for requirement in dist.requires or []:
            child = re.split(r"[ ;<>=!~\[(]", requirement, maxsplit=1)[0]
            if "extra ==" not in requirement and child.lower() not in seen:
                queue.append(child)
    seen.pop("cellguard", None)
    return sorted(seen.values())


def node_packages() -> list[tuple[str, str, str]]:
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text(encoding="utf-8"))
    return sorted((path.split("node_modules/")[-1], info["version"], info.get("license", "?"))
                  for path, info in lock["packages"].items() if path and not info.get("dev"))


if __name__ == "__main__":
    lines = ["# Third-party licences", "",
             "Packages shipped with the application. Each keeps its own licence and notices,",
             "which are included in the installed package.", ""]
    for title, rows in (("Python", python_packages()), ("JavaScript", node_packages())):
        lines += [f"## {title}", "", "| Package | Version | Licence |", "|---|---|---|"]
        lines += [f"| {n} | {v} | {lic} |" for n, v, lic in rows] + [""]
    (ROOT / "THIRD_PARTY_LICENSES.md").write_text("\n".join(lines), encoding="utf-8")
