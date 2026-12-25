# PURPLE HYPR RISE

My **Arch Linux + Hyprland** desktop. I like purple, a quiet bar and a slightly transparent terminal.

[Installation](#installation) · [Updates](#updates) · [Gallery](#gallery) · [Settings](#settings) · [Waybar](#waybar) · [Wallpapers](#wallpapers) · [Displays](#displays) · [Shortcuts](#shortcuts) · [Customization](#customization)

## Gallery

[![Full Hyprland desktop with Waybar, the purple Arch wallpaper and Fastfetch in Kitty](screenshots/gallery/desktop.png)](screenshots/originals/desktop-overview.png)

**Desktop**  ·  [Full resolution](screenshots/originals/desktop-overview.png)  ·  [Kitty + Fastfetch close-up](screenshots/gallery/overview.png)

I keep the clock in the middle and the workspaces on the left. The arrow next to the keyboard layout opens eight square tiles in two columns. Here's a closer look at the tray and three of the panels I use most.

![Clock tools, speed gauges, calendar and the eight-tile Waybar tray](screenshots/gallery/tools.png)

**Waybar**  ·  [Tray](screenshots/originals/quick-tray.png)  ·  [Clock tools](screenshots/originals/clock-tools.png)  ·  [Calendar](screenshots/originals/calendar-notes.png)  ·  [Speed test](screenshots/originals/speed-test-panel.png)

## Settings

I use **Super + I** for [Settings](scripts/purple-settings). The gear in the tray opens the same window. Click any card to get started. **Esc** takes you back.

[![Settings with nine desktop controls and a purple mountain landscape](screenshots/gallery/settings.png)](screenshots/gallery/settings.png)

- **Display** lets you preview a resolution, refresh rate and scale on a single unrotated monitor. It reverts after ten seconds unless you confirm.
- **Sound** has a mixer for running apps. **Network** shows live traffic. I keep the speed test in the tray.
- **Appearance** has wallpaper previews, corner radius, gaps and opacity. **Input devices** covers keyboard layout, key repeat and pointer controls.
- **Notifications**, **Default apps**, **Date & time** and **About** cover the rest, including calendar notes and live resource usage.

Display effects, window styling and input adjustments last until Hyprland reloads. Save profiles to reuse those controls later.

## Waybar

I like seeing the time. I don't need to watch every second go by. **Left-click the clock** to show seconds and click it again to hide them.

**A–G** stay on the bar even when empty. The layout indicator has room for both English and Ukrainian, so the arrow stays put when I switch languages.

Click a tile to open its panel on the left. Click it again to fold it away, or press **Esc** to close the tray. The gear opens a separate window.

| Left | Right |
| --- | --- |
| **Sound** · Scroll in 5% steps or click for volume, mute and Pavucontrol. | **Wallpapers** · Pick a thumbnail to change the background. |
| **Clock tools** · Set an alarm, run a timer or start the stopwatch. | **Calendar** · Pick a day to write a note. Click the month heading to jump between months and years. |
| **Codex** · Check usage limits and reset times with the local Codex CLI. | **Server** · Check a machine on your tailnet. |
| **Speed test** · Measure download and upload speeds against Cloudflare. | **Settings** · Open Settings. |

Closing the tray keeps the alarm, timer and stopwatch running while Waybar is active.

The calendar starts on Monday. A mint line marks days with notes. Notes save as you type in `~/.local/state/waybar/calendar.sqlite3`, or under `$XDG_STATE_HOME` if set. Clear the field to remove a note.

SwayNC popups appear at the bottom right, clear of the tray. **Super + N** opens the notification center at the top right.

<details>
<summary><strong>Server check and speed test</strong></summary>

For the optional server tile, install Tailscale and set `WAYBAR_SERVER_HOST` to the machine's Tailscale name or IP in Waybar's environment before starting it. Use `WAYBAR_SERVER_NAME` for a custom label. Leave the host unset to keep the tile gray and skip the check.

Opening the speed panel uses no test traffic. **Start test** measures throughput in Mbps over a single HTTPS connection. A full run transfers up to 128 MB of test data. Click **Stop** or close the panel to cancel.

I also run it from Kitty when I just want the numbers.

```bash
~/.config/waybar/scripts/speed_test.py
```

</details>

## Wallpapers

Put PNG, JPEG, WebP or BMP files in **`~/.config/hypr/wallpapers/`**. I use **Settings → Appearance** for a larger preview before applying one. Images in the old `~/.config/hypr/` folder still work. If a filename appears in both places, the new folder wins.

Open the tray and click the **picture tile** in the top-right corner. Click a thumbnail to apply it with mpvpaper. Hyprland remembers the filename in `~/.config/hypr/.selected-wallpaper`. If the file is gone, the included `wallpaper22.png` takes its place.

## Displays

My monitor runs at 144 Hz. Yours can use its own preferred mode. The [Hyprland config](config/hypr/hyprland.lua) matches any connector, lets each display choose its preferred resolution and refresh rate, and uses automatic positioning and scaling. Waybar follows the screen width with a 10 px margin on each side.

**Preferred doesn't always mean fastest.** Run `hyprctl monitors all` to see the connector names and available modes. To pin a specific rate, keep the automatic rule and add a second one for your monitor. Here's my local example. Use it only if the connector and mode match your display.

```lua
hl.monitor({
    output = "HDMI-A-2",
    mode = "1920x1080@144",
    position = "auto",
    scale = 1,
})
```

After editing `~/.config/hypr/hyprland.lua`, run `hyprctl reload` and check the active mode with `hyprctl monitors`.

## Shortcuts

| Keys | Action |
| --- | --- |
| Super + Q / E / R | Open Kitty, Dolphin or Hyprlauncher |
| Super + 1–9 / 0 | Switch to workspace 1–9 or 10 |
| Super + Shift + 1–9 / 0 | Move the focused window to that workspace |
| Super + Tab | Jump to workspace 10 |
| Super + I | Open Settings |
| Super + N | Toggle the SwayNC notification center |
| Super + Shift + N | Send a four-second test notification |
| Super + V | Open clipboard history in Rofi |
| Super + X | Select a region and edit the screenshot in Swappy |
| Super + L | Lock the screen |
| F8 | Toggle Enter repeat every 50 ms. Changing focus stops it. |

[All bindings and window rules](config/hypr/hyprland.lua)

## Installation

I use Arch Linux and the Lua version of Hyprland. Read the [startup commands and keybindings](config/hypr/hyprland.lua) first. The installer uses Python 3 and the standard Arch desktop paths under your home directory.

```bash
git clone https://github.com/Fillos-A98/Purple-Hypr-Rise.git
cd Purple-Hypr-Rise
./install.sh --dry-run
./install.sh --auto
```

Run this as your desktop user. **`--auto` installs the files now and adds a Git post-merge hook to this clone.** Only enable it for a checkout you trust. It runs the updated installer after a merge, including a fast-forward pull. It leaves custom hooks alone. For a one-time install, use `./install.sh` instead.

| What you see | What happens |
| --- | --- |
| `CREATE` | A missing file gets installed. |
| `UPDATE` | An unchanged managed file gets backed up, then updated. |
| `KEEP local` | Your copy differs. It stays yours, even on the first run. |
| `SKIP` | A symlink or special path stays untouched. |

The installer covers [app configs](config/), the bundled wallpaper, Settings, its launcher, the EasyEffects indicator and the Hypr Lavender color scheme. I keep shell startup files and the [optional microphone service](extras/microphone/) separate. It won't install packages or restart applications. Hyprland itself may detect changes to its config.

**Already have dotfiles?** Review `./install.sh --dry-run --replace` first. Running `./install.sh --replace` backs up and overwrites **all conflicting regular files** in the plan, including your Hyprland config. Backups live in timestamped folders under `~/.local/state/purple-hypr-rise/`. Each backup mirrors your home directory. To restore a file, copy it from there to the same path under `~`.

### Updates

With automatic updates enabled, I just run this in the clone.

```bash
git pull --ff-only
```

Run `./install.sh` after a rebase, a branch switch or a manual download. You can also run it again to retry a failed update. `./install.sh --no-auto` removes the project's hook and leaves the installed files in place. Files removed upstream stay on disk for you to review.

If you're upgrading from the old layout, check the `KEEP local` entries for Waybar, Settings and the desktop launcher together. The new Waybar config contains its own modules. Once you switch, the old `Modules` and `ModulesCustom` files are unused.

### Packages

Review [install-dependencies.sh](scripts/install-dependencies.sh) before running it. This separate step runs a full Arch upgrade with `sudo pacman -Syu --needed`. It uses `yay` or `paru` for `mpvpaper` from the AUR. Without a helper, it prints the manual step.

```bash
bash scripts/install-dependencies.sh
```

After installing, sign into Hyprland or reload the relevant apps. Open Settings with **Super + I**.

### Repository map

| Directory | Contents |
| --- | --- |
| [config](config/) | Hyprland, Waybar, SwayNC, Kitty, Fastfetch, Cava, Qt6ct and Swappy |
| [scripts](scripts/) | Installer, Settings and desktop helpers |
| [assets](assets/) | Application launcher, icons and color scheme |
| [extras](extras/) | Optional hardware-specific files |
| [screenshots](screenshots/) | README gallery and original captures |
| [tests](tests/) | Offline checks for installation, updates and Waybar |

## Customization

<details>
<summary><strong>Fonts</strong></summary>

| Where | Typeface |
| --- | --- |
| Kitty | Unbounded Nerd Font |
| Waybar | SF Pro Display |
| Workspaces and keyboard layout | JetBrainsMono Nerd Font Mono |
| Tray icons | JetBrainsMono Nerd Font Propo |
| Qt applications | Unbounded |
| GTK | Noto Sans |

Install SF Pro Display and Unbounded Nerd Font separately. To apply the GTK font setting, run `bash scripts/set-font.sh`.

</details>

<details>
<summary><strong>Dolphin and Hypr Lavender</strong></summary>

The installer copies the color scheme. To use it in Dolphin, close Dolphin and back up `~/.config/dolphinrc` first.

```bash
kwriteconfig6 --file dolphinrc --group UiSettings --key ColorScheme HyprLavender
```

Reopen Dolphin with **Super + E**. To switch back, select your previous scheme in Dolphin's color scheme menu.

</details>

<details>
<summary><strong>EasyEffects, indicators and local helpers</strong></summary>

The Enter repeat indicator stays in the top-right corner while F8 repeat is active. The [EasyEffects helper](scripts/ee-preset-overlay) follows the microphone preset through the local socket and hides itself when EasyEffects is unavailable.

Create or import these input presets in EasyEffects 8. The preset files are local to my machine.

| Shortcut | Microphone preset | Indicator |
| --- | --- | --- |
| Ctrl + F1 | Reverberation | Reverberation |
| Ctrl + F2 | Noise Reduction | Hidden |
| Ctrl + F3 | Pitch | Pitch |

My OBS shortcuts call `~/.local/bin/obs-scene` for Ctrl + F5 and Ctrl + F6, and `~/.local/bin/obs-start` for Super + O. Supply your own helpers or remove those bindings. Keep OBS credentials out of the repository.

Check the local `memepicker` binding and `hyprwave` startup path too. Both depend on files outside this repository.

</details>

## Checks

The tests use temporary home directories, local Git clones and simulated transfers.

```bash
python -B -m unittest discover -s tests -v
```

## License

MIT
