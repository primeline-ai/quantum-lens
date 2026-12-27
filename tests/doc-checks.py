"""Check documentation claims against the files shipped in this repository."""

import json
import posixpath
import re
import shlex
from itertools import takewhile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / ".claude/scenarios/quantum-lens"
WORKFLOW = ROOT / ".github/workflows/check-personal-refs.yml"


def read(path):
    return path.read_text(encoding="utf-8")


def command_names(markdown, scenario_commands):
    names = re.findall(r"(?<![\w./:~%-])/([a-z][a-z0-9-]*)(?![\w./-])", markdown)
    return {name for name in names
            if name in scenario_commands or name.startswith(("quantum-", "lens-"))}


def section(markdown, heading):
    match = re.search(rf"^## {heading}\b[^\n]*\n(.*?)(?=^## |\Z)", markdown, re.M | re.S)
    return match[1] if match else ""


def shell_blocks(markdown):
    fences = re.finditer(r"^```([^`\n]*)$", markdown, re.M)
    return [markdown[opening.end() + 1:closing.start()]
            for opening, closing in zip(fences, fences)
            if opening[1].strip() in ("", "bash", "sh", "shell")]


def shell_commands(block):
    for line in block.replace("\\\n", " ").splitlines():
        if re.match(r"\s*(?:cp|ln|git\s+submodule\s+add)\s", line):
            yield shlex.split(line, comments=True)


def installs_commands(block):
    for args in shell_commands(block):
        if args[0] != "cp" and args[:2] != ["ln", "-s"]:
            continue
        sources = args[1:-1]
        destination = PurePosixPath(args[-1])
        if any("commands" in PurePosixPath(source).parts for source in sources) and (
            destination.parts[-2:] == (".claude", "commands")
            or destination.parent.parts[-2:] == (".claude", "commands")
        ):
            return True
    return False


def lifecycle_count(taxonomy):
    lines = iter(taxonomy.splitlines())
    for line in lines:
        if re.match(r"\s*\|\s*Stage\s*\|", line):
            next(lines, None)  # Skip the table separator.
            return sum(1 for _ in takewhile(lambda row: row.lstrip().startswith("|"), lines))
    return 0


def personal_ref_hits(documents):
    rules = re.findall(r'^\s*if grep -(ri?) [^"\n]*"([^"\n]+)"', read(WORKFLOW), re.M)
    if {flags for flags, _ in rules} != {"r", "ri"}:
        return ["could not read both grep rules from the workflow"]
    hits = set()
    for flags, pattern in rules:
        terms = "|".join(re.escape(term) for term in pattern.split(r"\|"))
        for name, markdown in documents.items():
            for number, line in enumerate(markdown.splitlines(), 1):
                if re.search(terms, line, re.I if "i" in flags else 0):
                    hits.add(f"{name}:{number}")
    return sorted(hits)


def symlink_operands(markdown):
    for block in shell_blocks(markdown):
        for args in shell_commands(block):
            if args[:2] == ["ln", "-s"]:
                yield args[3:] if args[2:3] == ["--"] else args[2:]


def absolute_link_target(target):
    return posixpath.isabs(target) or target.startswith(("$PWD", "$HOME"))


def relative_link_issues(readme, setup):
    def vendor_paths(markdown):
        return {
            PurePosixPath(args[-1])
            for block in shell_blocks(markdown)
            for args in shell_commands(block)
            if args[:3] == ["git", "submodule", "add"] and len(args) >= 5
        }

    vendors = vendor_paths(readme) or vendor_paths(setup)
    issues = []
    for operands in symlink_operands(setup):
        if len(operands) != 2:
            continue
        target, link = operands
        if absolute_link_target(target):
            continue
        resolved = PurePosixPath(posixpath.normpath(posixpath.join(posixpath.dirname(link), target)))
        if not any(
            resolved.is_relative_to(vendor)
            and any(ROOT.glob(resolved.relative_to(vendor).as_posix()))
            for vendor in vendors
        ):
            issues.append(f"{link} resolves to {resolved}")
    return issues


def absolute_link_issues(markdown):
    return [target for operands in symlink_operands(markdown)
            for target in (operands[:-1] or operands) if absolute_link_target(target)]


def main():
    documents = {name: read(ROOT / name) for name in ("README.md", "SETUP.md")}
    readme, setup = documents.values()
    scenario = json.loads(read(SCENARIO / "scenario.json"))
    scenario_commands = set(scenario["commands"])
    failed = False

    def check(passed, label, detail=""):
        nonlocal failed
        failed |= not passed
        print(f"ok: {label}" if passed else f"FAIL: {label} ({detail})")

    for name, markdown in documents.items():
        missing = sorted(command for command in command_names(markdown, scenario_commands)
                         if not (SCENARIO / "commands" / f"{command}.md").is_file())
        check(not missing, f"{name} slash commands have command files", ", ".join(missing))
    undocumented = sorted(scenario_commands - command_names(readme, scenario_commands))
    check(not undocumented, "README lists all scenario commands", ", ".join(undocumented))

    quick_install = shell_blocks(section(readme, "Quick Install"))
    tier_one = shell_blocks(section(setup, "Tier 1"))
    check(bool(quick_install) and installs_commands(quick_install[0]),
          "README Quick Install registers commands", "missing install to .claude/commands/")
    check(bool(tier_one) and all(map(installs_commands, tier_one)),
          "SETUP Tier 1 registers commands in every option", "missing install to .claude/commands/")

    phases = scenario["workflow"]["perception"]["phases"]
    workers = {agent for phase in phases if phase.get("parallel") for agent in phase["agents"]}
    interference = {phase["agent"] for phase in phases if phase["name"] == "interfere"}
    agent_files = {path.name.removesuffix("-agent.md") for path in (SCENARIO / "agents").glob("*-agent.md")}
    lenses = (workers | interference) & agent_files
    counts = {int(count) for count in re.findall(r"\b(\d+)\s+cognitive lenses\b", readme, re.I)}
    check(counts == {len(lenses)}, "README cognitive lens count",
          f"found {sorted(counts)}, expected {len(lenses)}")
    parallel = {int(count) for count in re.findall(
        r"\b(\d+)\s+(?:(?:cognitive\s+)?lenses|lens agents|(?:worker\s+)?lenses)?\s*run in parallel\b",
        readme, re.I,
    )}
    check(not parallel or parallel == {len(workers)}, "README lenses that run in parallel",
          f"found {sorted(parallel)}, expected {len(workers)}")

    badge = re.search(r"\[!\[Version\]\([^)]*/version-v?([0-9.]+)-[^)]+\)\]\(([^)]+)\)", readme, re.I)
    version = badge[1] if badge else "missing"
    check(version == scenario["version"], "README version badge",
          f"found {version}, expected {scenario['version']}")
    link = urlsplit(badge[2]) if badge else None
    check(bool(link) and not (link.hostname == "github.com" and "/releases/tag/" in link.path),
          "README version badge link", "missing badge link or GitHub releases/tag URL")

    stages = lifecycle_count(read(SCENARIO / "knowledge/barrier-taxonomy.md"))
    claims = {int(count) for count in re.findall(r"\b(\d+)-stage\s+(?:barrier\s+)?lifecycle\b", readme, re.I)}
    check(stages > 0 and claims == {stages}, "README barrier lifecycle stage count",
          f"found {sorted(claims)}, expected {stages}")

    hits = personal_ref_hits(documents)
    check(not hits, "README and SETUP pass personal-refs rules", ", ".join(hits))
    for name, markdown in documents.items():
        issues = absolute_link_issues(markdown)
        check(not issues, f"{name} symlink targets are relative", ", ".join(issues))
    issues = relative_link_issues(readme, setup)
    check(not issues, "SETUP relative vendor symlinks resolve", "; ".join(issues))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
