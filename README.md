# catppuccin-ida

![slop](https://img.shields.io/badge/slop-92%25-blue)

My Custom Catppuccin Theme for IDA, matching
[my Nvim syntax coloring scheme](https://github.com/Pistonite/shaft/blob/main/packages/registry/src/packages/nvim/config/lua/config/theme.lua).

- Applies basic coloring using CSS.
- Hooks into the decompiler highlighting to override stuff,
  because the default highlighting shares tags for things like keywords
  and numbers, which I need them to be different colors.
- Applies other things through Windows/QT so the UI looks more correct.

Quality: Mostly Slop. I made the repo structure and AI did the research and implementation :).
Scripts have been converted to non slop;

## Requirements

IDA 9.4 with IDAPython

## Installation

To install the out-of-box plugin package with prebuilt icons and predefined colors:
- Download from GitHub release and extract the archive.
- Copy `plugins/catppuccin/` to the plugins directory (`%APPDATA\Hex-Rays\IDA Pro\plugins`).
- Copy `themes/catppuccin/` to the themes directory (`%APPDATA\Hex-Rays\IDA Pro\themes`).
- Select `Options` > `Colors...` and change the theme to `catppuccin`.
- Restart IDA so the plugin loads, to patch more colors in the UI. The
  toolbar and menu icons also come from the plugin: without it, IDA's own
  icons show.

If you want to customize, you have to clone the repo, change the config,
and build the plugin yourself.

## Development
Requires:
- [UV](https://docs.astral.sh/uv/)
  - To work without UV, Create a python virtual environment at `.venv`,
    then install the necessary dependencies as specified in `pyproject.toml`.
- [PNPM](https://pnpm.io/) for getting `@vscode/codicons` for icons.

The `x.ps1` (`x` for unix) is the development workflow runner.
Run scripts like `./x <script> <args> ... <script> ...`.

Setup:
```shell
./x setup
./x setup-ida   # Link IDA Installation so python imports in IDE resolves
```

The scripts find IDA by themselves: the install directory IDA records in
`%APPDATA%\Hex-Rays\IDA Pro\ida-config.json`, or else the newest
`C:\Program Files\IDA Professional ...`. If neither is there, they ask for it
once and remember the answer in `.cache/IDA_LOCATION.txt`.

Build:
```shell
./x build
```

Install - This copies the files to `%APPDATA%\Hex-Rays\IDA Pro`, to the `plugins`
and `themes` directories. Pass in a directory if you want it installed somewhere else.
```shell
./x install
```

## Customization

To customize the colors and icons, look at `config.yaml` and `config-icons-ida.yaml`.
After editing, run `./x build install` to iterate on the design.
