"""Pin the formula to a validated app tag and its public release bottles."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import tomllib
from urllib.request import urlopen

SOURCE = "https://github.com/drewhaker/layerwork"
FORMULA = Path("Formula/layerwork.rb")
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
CELLARS = {
    "arm64_sequoia": "/opt/homebrew/Cellar",
    "x86_64_linux": "/home/linuxbrew/.linuxbrew/Cellar",
}


def version_number(version):
    if not re.fullmatch(VERSION, version):
        raise ValueError("Expected a stable numeric X.Y.Z tag")
    return tuple(map(int, version.split(".")))


def release_url(version):
    version_number(version)
    return f"{SOURCE}/releases/download/{version}"


def release_bottles(version):
    """Require both downloads to match the public SHA256SUMS before publishing."""
    root = release_url(version)
    with urlopen(f"{root}/SHA256SUMS", timeout=60) as stream:
        manifest = stream.read(16385)
    if len(manifest) > 16384:
        raise ValueError("Oversized release manifest")
    digests = {}
    for line in manifest.decode("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9][A-Za-z0-9._-]*)", line)
        if not match or match[2] in digests:
            raise ValueError("Invalid or duplicate SHA256SUMS entry")
        digests[match[2]] = match[1]

    verified = {}
    for platform in CELLARS:
        name = f"layerwork-{version}.{platform}.bottle.tar.gz"
        if name not in digests:
            raise ValueError(f"Missing release bottle for {platform}")
        with urlopen(f"{root}/{name}", timeout=120) as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != digests[name]:
            raise ValueError(f"Unexpected digest for {name}")
        verified[platform] = actual
    return verified


def pin(version, commit, manifest, changelog, formula, previous, bottles=None):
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
    # The initial 0.15.0 tag predates the public package releases.
    if version != "0.15.0":
        if not bottles or set(bottles) != set(CELLARS) or not all(
            re.fullmatch("[0-9a-f]{64}", digest) for digest in bottles.values()
        ):
            raise ValueError("Expected one verified hash for each Homebrew platform")
        anchor = '  license "Apache-2.0"'
        if result.splitlines().count(anchor) != 1 or "  bottle do" in result:
            raise ValueError("Unexpected formula layout")
        block = ["  bottle do", f'    root_url "{release_url(version)}"']
        for platform, cellar in CELLARS.items():
            block.append(f'    sha256 cellar: "{cellar}", {platform}: "{bottles[platform]}"')
        block.append("  end")
        result = result.replace(anchor, anchor + "\n\n" + "\n".join(block))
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
        bottles = release_bottles(version) if version != "0.15.0" else None
        return pin(version, commit,
                   git("show", f"{commit}:crates/app/Cargo.toml"),
                   git("show", f"{commit}:CHANGELOG.md"),
                   git("show", f"{commit}:Formula/layerwork.rb"), previous, bottles)


if __name__ == "__main__":
    version = Path("VERSION").read_text().strip()
    previous = FORMULA.read_text() if FORMULA.is_file() else None
    formula = generate(version, previous)
    FORMULA.parent.mkdir(exist_ok=True)
    FORMULA.write_text(formula)
    print(f"Verified Layerwork {version} against the main branch")
