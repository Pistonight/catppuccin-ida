# catppuccin-ida

![slop](https://img.shields.io/badge/slop-90%25-blue)

![Example screenshot](./screenshot_.png)

My Custom Catppuccin Theme for IDA.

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

**Note: The plugin has a build step to generate all the colors and icons, so the source tree
cannot be used directly for installation!**

To install the out-of-box plugin package with prebuilt icons and predefined colors:
- Download the zip from the GitHub release and install it with
  `hcli plugin install catppuccin-ida-v<version>.zip`, or extract it into
  the plugins directory as `catppuccin\` (`%APPDATA%\Hex-Rays\IDA Pro\plugins\catppuccin\`).
- Restart IDA to load the plugin. The plugin will automatically extract
  the themes to the themes directory. (`%APPDATA%\Hex-Rays\IDA Pro\themes\catppuccin` on Windows).
  Note if you already have a theme named `catppuccin`, it will be overwritten.
- Select `Options` > `Colors...` and change the theme to `catppuccin`.
- Restart IDA again to load the theme (since the retagger is only active if the theme
  is selected)

If you want to customize, you have to clone the repo, change the config,
and build the plugin yourself.

## Development

Requires:
- [UV](https://docs.astral.sh/uv/)
- NPM or [PNPM](https://pnpm.io/) for getting `@vscode/codicons` for icons.
- [Task](https://taskfile.dev) for running project scripts.

Setup:
```shell
task setup-ida
```
The script detects IDA installations automatically, if not detected it will prompt you.

Build:
```shell
task build
```

Install - This copies the files to `%APPDATA%\Hex-Rays\IDA Pro`, to the `plugins`
and `themes` directories. Pass in a directory if you want it installed somewhere else.
```shell
task install
```

## Customization

To customize the colors and icons, look at `config.yaml` and `config-icons-ida.yaml`.
After editing, run `task build install` to iterate on the design.
