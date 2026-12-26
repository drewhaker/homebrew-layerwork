"""Pin the formula to a validated app tag without running the tagged code."""
from pathlib import Path
import re
import subprocess
import tempfile
import tomllib

SOURCE = "https://github.com/drewhaker/layerwork"
FORMULA = Path("Formula/layerwork.rb")
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"


def version_number(version):
    if not re.fullmatch(VERSION, version):
        raise ValueError("Expected a stable numeric X.Y.Z tag")
    return tuple(map(int, version.split(".")))


def pin(version, commit, manifest, changelog, formula, previous):
    target = version_number(version)
    if not re.fullmatch("[a-f0-9]{40}", commit):
        raise ValueError("Expected an exact source commit")
    package = tomllib.loads(manifest)["package"]
    if package["name"] != "layerwork" or package["version"] != version:
        raise ValueError("The tag and application manifest disagree")
    if not re.search(r"^## " + re.escape(version) + r" · ", changelog, re.M):
        raise ValueError("Missing release notes for the requested version")
    # The project moved accounts after the first release supported by this tap.
    if version == "0.15.0":
        formula = formula.replace("https://github.com/mahaker1219/layerwork", SOURCE)
    expected = f'  url "{SOURCE}.git", tag: "{version}"'
    if formula.splitlines().count(expected) != 1:
        raise ValueError("Unexpected formula source URL or tag")
    result = formula.replace(expected, f'{expected}, revision: "{commit}"')
    if previous is not None:
        saved = re.search(r'tag: "([^"]+)", revision: "([a-f0-9]{40})"', previous)
        if not saved:
            raise ValueError("Unrecognized existing formula")
        existing = version_number(saved[1])
        if existing > target:
            raise ValueError("Refusing a downgrade")
        if existing == target and previous != result:
            raise ValueError("Refusing to replace an existing version")
    return result


def generate(version, previous):
    version_number(version)
    tag = f"refs/tags/{version}"
    with tempfile.TemporaryDirectory() as folder:
        def git(*args):
            return subprocess.check_output(["git", "-C", folder, *args], text=True)

        git("init", "--bare", "-q")
        git("remote", "add", "upstream", SOURCE + ".git")
        git("config", "remote.upstream.promisor", "true")
        git("config", "remote.upstream.partialclonefilter", "blob:none")
        git("fetch", "--quiet", "--filter=blob:none", "--no-tags", "upstream",
            "refs/heads/main:refs/remotes/upstream/main", f"{tag}:{tag}")
        if git("cat-file", "-t", tag).strip() != "tag":
            raise ValueError("Only annotated tags can be published")
        commit = git("rev-parse", tag + "^{commit}").strip()
        git("merge-base", "--is-ancestor", commit, "refs/remotes/upstream/main")
        return pin(version, commit,
                   git("show", f"{commit}:crates/app/Cargo.toml"),
                   git("show", f"{commit}:CHANGELOG.md"),
                   git("show", f"{commit}:Formula/layerwork.rb"), previous)


if __name__ == "__main__":
    version = Path("VERSION").read_text().strip()
    previous = FORMULA.read_text() if FORMULA.is_file() else None
    formula = generate(version, previous)
    FORMULA.parent.mkdir(exist_ok=True)
    FORMULA.write_text(formula)
    print(f"Verified Layerwork {version} against the main branch")
