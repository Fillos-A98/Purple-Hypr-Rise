# PURPLE HYPR RISE

My **Arch Linux + Hyprland** desktop. I like purple, a quiet bar and a slightly transparent terminal.

[Gallery](#gallery) · [Waybar](#waybar) · [Shortcuts](#shortcuts) · [Installation](#installation) · [Customization](#customization)

## Gallery

[![Full Hyprland desktop with Waybar, the purple Arch wallpaper and Fastfetch in Kitty](screenshots/desktop-overview.png)](screenshots/desktop-overview.png)

**Desktop**  ·  [Kitty + Fastfetch close-up](screenshots/gallery/overview.png)  ·  [Wallpaper collection](https://drive.google.com/drive/folders/1ubTPX-AHSEwgFKzmN4rK6RSA_vKdBR9p?usp=sharing)

I keep the clock in the middle, workspaces on the left and most of the little tools behind one arrow on the right. Here's a closer look at the panels. On the desktop I open one at a time.

![Clock tools and speed gauges on the left, a monthly calendar in the middle and the seven Waybar tiles on the right](screenshots/gallery/tools.png)

**Waybar**  ·  [Tray](screenshots/quick-tray.png)  ·  [Clock tools](screenshots/clock-tools.png)  ·  [Calendar](screenshots/calendar-notes.png)  ·  [Speed test](screenshots/speed-test-panel.png)

### Settings preview

I tried the same colors on a settings home screen. It's a visual prototype. The cards don't change system settings, and the app isn't bundled with these dotfiles.

<p align="center">
  <a href="screenshots/desktop-settings.png"><img src="screenshots/gallery/settings.png" width="82%" alt="Settings preview with a purple mountain landscape and nine category cards"></a>
</p>

## Waybar

I like seeing the time. I don't need to watch every second go by. **Left-click the clock** to show seconds and click it again to hide them.

**A–G** stay on the bar even when empty. The layout indicator has room for both English and Ukrainian, so the arrow stays put when I switch languages.

Click the arrow next to the keyboard layout. Pick a tile to open its panel on the left, click it again to fold it away, or press **Esc** to close the tray.

| From top to bottom | What I use it for |
| --- | --- |
| Sound | Scroll in 5% steps or click for the slider, mute and Pavucontrol. |
| Wallpapers | Pick a thumbnail. The last selection comes back when Hyprland starts. |
| Clock tools | Set an alarm, run a timer or use the stopwatch. Closing the tray keeps them running while Waybar is active. |
| Calendar | Click the month heading to jump between months and years. Pick a day to write a note. |
| Codex | Check remaining usage and reset times through the local Codex CLI. |
| Server | Check whether a machine on my tailnet is reachable. |
| Speed test | Measure download and upload speeds against Cloudflare. |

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

## Shortcuts

| Keys | Action |
| --- | --- |
| Super + Q / E / R | Open Kitty, Dolphin or Hyprlauncher |
| Super + 1–9 / 0 | Switch to workspace 1–9 or 10 |
| Super + Shift + 1–9 / 0 | Move the focused window to that workspace |
| Super + Tab | Jump to workspace 10 |
| Super + V | Open clipboard history in Rofi |
| Super + X | Select a region and edit the screenshot in Swappy |
| Super + L | Lock the screen |
| F8 | Toggle Enter repeat every 50 ms. Changing focus stops it. |

[All bindings and window rules](config/hypr/hyprland.lua)

## Installation

These are my daily dotfiles. I use `HDMI-A-2` at 1920×1080 and 144 Hz. Check the [monitor settings and startup commands](config/hypr/hyprland.lua) before copying anything.

### 1. Get the files

```bash
git clone https://github.com/Fillos-A98/Purple-Hypr-Rise.git
cd Purple-Hypr-Rise
```

### 2. Review the packages

The [dependency script](scripts/install-dependencies.sh) runs a full Arch upgrade with `pacman -Syu --needed` and installs the listed packages. It uses `yay` or `paru` for `mpvpaper` from the AUR. Without a helper, it prints the manual step.

```bash
bash scripts/install-dependencies.sh
```

### 3. Copy what you want

**Back up your existing files first.** The commands below copy the whole setup and can overwrite matching files. For just the bar, start with [Waybar](config/waybar/) and its [scripts](config/waybar/scripts/).

```bash
mkdir -p ~/.config
install -Dm755 scripts/ee-preset-overlay ~/.local/bin/ee-preset-overlay
cp -r config/* ~/.config/
cp .bashrc ~/.bashrc
cp .bash_profile ~/.bash_profile
```

Review the copied settings before logging into Hyprland. I keep the [terminal](config/kitty/), [Fastfetch](config/fastfetch/), [Cava](config/cava/) and [SwayNC](config/swaync/) configs separate so they're easy to swap out.

## Customization

<details>
<summary><strong>Wallpapers and fonts</strong></summary>

Drop PNG, JPEG, WebP or BMP files directly into `~/.config/hypr/`. If your last pick is missing, the wallpaper helper falls back to the included [wallpaper22.png](config/hypr/wallpaper22.png).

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

Close Dolphin and back up `~/.config/dolphinrc` and any existing `~/.local/share/color-schemes/HyprLavender.colors`. From the repository root, install the scheme and select it for Dolphin only.

```bash
install -Dm644 assets/color-schemes/HyprLavender.colors ~/.local/share/color-schemes/HyprLavender.colors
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

The clock and speed test checks use temporary state and simulated transfers.

```bash
python -m unittest discover -s tests -v
```

## License

MIT
