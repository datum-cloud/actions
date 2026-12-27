import argparse
import re
import sys
from importlib import metadata

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?==([^\s;\\]+)")

EXCEPTIONS = {
    ("semgrep", "mcp"): {
        "version": "1.30.0",
        "declared": "==1.29.0",
        "reason": "1.29.0 has five published advisories, one of them high, that 1.30.0 fixes. "
        "Semgrep pins 1.29.0 exactly, so no fixed version is in its range.",
        "ends": "when Semgrep declares a requirement that allows 1.30.0 or later",
    },
}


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
        exception = EXCEPTIONS.get((package, canonicalize_name(requirement.name)))
        if exception:
            problems.extend(exception_problems(package, installed, requirement, versions, exception))
            continue
        for version in versions:
            if not requirement.specifier.contains(version, prereleases=True):
                problems.append(f"{package} {installed} requires {line}, but the lock pins {version}")
    required = {canonicalize_name(Requirement(line).name) for line in metadata.requires(package) or []}
    for owner, name in EXCEPTIONS:
        if owner == package and name not in required:
            problems.append(f"{package} {installed} no longer requires {name}; remove its exception")
    return checked, problems


def exception_problems(package, installed, requirement, versions, exception):
    name, allowed = requirement.name, exception["version"]
    if requirement.specifier.contains(allowed, prereleases=True):
        return [f"{package} {installed} requires {requirement}, which allows {allowed}; remove the exception for {name}"]
    problems = []
    if str(requirement.specifier) != exception["declared"]:
        problems.append(
            f"{package} {installed} requires {requirement}, but the exception for {name} "
            f"was written for {exception['declared']}; review it"
        )
    problems.extend(
        f"the exception for {name} allows only {allowed}, but the lock pins {version}"
        for version in versions
        if version != allowed
    )
    return problems


def pip_check_problems(output, package):
    installed = metadata.version(package)
    expected = {
        f"{package} {installed} has requirement {name}{exception['declared']}, "
        f"but you have {name} {exception['version']}."
        for (owner, name), exception in EXCEPTIONS.items()
        if owner == package
    }
    reported = {line.strip() for line in output.splitlines() if line.strip()}
    return [f"pip check: {line}" for line in sorted(reported - expected)] + [
        f"pip check did not report an exception it should: {line}" for line in sorted(expected - reported)
    ]


def main():
    parser = argparse.ArgumentParser(
        description="Check that a requirements lock satisfies what the installed package declares. "
        "Exits 1 for a pin that doesn't, 2 when there is nothing to check."
    )
    parser.add_argument("lock")
    parser.add_argument("--package", default="semgrep")
    parser.add_argument("--pip-check-output", help="a file with the output of pip check, compared with the exceptions")
    args = parser.parse_args()

    pins = read_pins(args.lock)
    if not pins:
        print(f"no pins found in {args.lock}")
        return 2
    checked, problems = find_problems(pins, args.package)
    if not checked:
        print(f"{args.package} declares no requirements to check")
        return 2
    if args.pip_check_output:
        with open(args.pip_check_output, encoding="utf-8") as output:
            problems.extend(pip_check_problems(output.read(), args.package))
    for problem in problems:
        print(problem)
    if problems:
        return 1
    for (owner, name), exception in EXCEPTIONS.items():
        if owner == args.package:
            print(f"exception: {name} {exception['version']}. {exception['reason']} Ends {exception['ends']}.")
    print(f"{checked} requirements of {args.package} satisfied by {len(pins)} pins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
