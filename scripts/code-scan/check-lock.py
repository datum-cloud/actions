import argparse
import re
import sys
from importlib import metadata

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?==([^\s;\\]+)")


def read_pins(path):
    pins = {}
    with open(path, encoding="utf-8") as lock:
        for line in lock:
            match = PIN.match(line)
            if match:
                pins.setdefault(canonicalize_name(match[1]), []).append(match[2])
    return pins


def find_problems(pins, package):
    installed = metadata.version(package)
    problems = [
        f"the lock pins {package} {version}, but {installed} is installed"
        for version in pins.get(canonicalize_name(package), ["(nothing)"])
        if version != installed
    ]
    checked = 0
    for line in metadata.requires(package) or []:
        requirement = Requirement(line)
        if requirement.marker and "extra" in str(requirement.marker):
            continue
        checked += 1
        versions = pins.get(canonicalize_name(requirement.name))
        if not versions:
            problems.append(f"{package} {installed} requires {line}, but the lock has no pin for it")
            continue
        for version in versions:
            if not requirement.specifier.contains(version, prereleases=True):
                problems.append(f"{package} {installed} requires {line}, but the lock pins {version}")
    return checked, problems


def main():
    parser = argparse.ArgumentParser(
        description="Check that a requirements lock satisfies what the installed package declares. "
        "Exits 1 for a pin that doesn't, 2 when there is nothing to check."
    )
    parser.add_argument("lock")
    parser.add_argument("--package", default="semgrep")
    args = parser.parse_args()

    pins = read_pins(args.lock)
    if not pins:
        print(f"no pins found in {args.lock}")
        return 2
    checked, problems = find_problems(pins, args.package)
    if not checked:
        print(f"{args.package} declares no requirements to check")
        return 2
    for problem in problems:
        print(problem)
    if problems:
        return 1
    print(f"{checked} requirements of {args.package} satisfied by {len(pins)} pins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
