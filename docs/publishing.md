# Publishing Layerwork to Homebrew

The `VERSION` file selects an annotated Layerwork tag on the app’s main branch. Starting with 0.16.0, publish the matching [GitHub release](https://github.com/drewhaker/layerwork/releases) first. Leave the public assets available for existing installations. The [publish workflow](https://github.com/drewhaker/homebrew-layerwork/actions/workflows/publish.yml) checks the manifest, changelog and canonical Git source. It pins the tag and full commit in `Formula/layerwork.rb`. An older release or a different commit under an existing version is rejected.

## Publish a stable tag

1. Check that the app’s GitHub release includes `SHA256SUMS` and both [Homebrew bottles](https://docs.brew.sh/Bottles) for Apple Silicon macOS 15 and x86-64 Linux. Set `VERSION` to the exact tag, such as `0.15.0`. Commit that file to the main branch of this tap, directly or through a reviewed pull request.
2. Wait for **Publish Layerwork**. The publisher downloads both public bottles, verifies their digests against the release manifest and writes only the formula using the tap’s temporary GitHub Actions token. The two install jobs use read-only access to install the public formula, confirm Homebrew used the prebuilt package and run `brew test` on Linux and macOS.
3. Confirm that the formula points to the intended commit and that both installs passed. To retry the current version, select **Run workflow** on the main branch. Repeating an identical publication leaves the history unchanged.

The app was renamed on GitHub after 0.15.0. The 0.15.0 formula builds from source and receives that address correction. Future tags must already reference `drewhaker/layerwork`.

## Local checks

Run `bash scripts/setup-secrets.sh` once to enable staged secret scanning. Use Python 3.11 or newer. Run `python3 -B -m unittest discover -s scripts` for offline checks. Run `python3 -B scripts/publish.py` in a clean test checkout to preview the formula. No GitHub credentials are needed to read the public source. Leave publication to Actions.
