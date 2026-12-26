# Layerwork for Homebrew

[Layerwork](https://github.com/drewhaker/layerwork) is a desktop app for designing 3D prints and preparing editable build plates for Bambu Studio.

> [!WARNING]
> Layerwork is under construction. Hands-on desktop testing has been on Ubuntu 24.04. The macOS build is experimental.

## Install

Use [Homebrew](https://brew.sh/) on x86-64 Linux or Apple Silicon with macOS 15 or newer.

```sh
brew install drewhaker/layerwork/layerwork
layerwork --version
```

The full formula name [selects this repository and trusts the formula](https://docs.brew.sh/Tap-Trust). Starting with 0.16.0, the tap offers [prebuilt packages](https://docs.brew.sh/Bottles) for standard Homebrew installations on both platforms. If a compatible package is unavailable, Homebrew can build from the pinned source. A source build can take several minutes.

## Open the app

Run `layerwork` in Terminal. On a Mac you can also open the app bundle and keep it in the Dock.

```sh
open "$(brew --prefix layerwork)/Layerwork.app"
```

On Linux, if it doesn’t appear in your desktop launcher, link its application entry once.

```sh
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$apps"
ln -s "$(brew --prefix layerwork)/share/applications/layerwork.desktop" "$apps/layerwork.desktop"
```

[Make your first part](https://github.com/drewhaker/layerwork/blob/main/quickstart.md) · [Report a problem](https://github.com/drewhaker/layerwork/issues)

## Update or uninstall

Run `brew update` followed by `brew upgrade drewhaker/layerwork/layerwork`. To remove the application, run `brew uninstall drewhaker/layerwork/layerwork`. Keep your own backups of projects and filament data.

## Maintainers

[Publish a formula](docs/publishing.md) · [Workflow runs](https://github.com/drewhaker/homebrew-layerwork/actions)

Layerwork and its Homebrew packaging were developed with help from [OpenAI Codex](https://openai.com/codex/).
