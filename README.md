# PURPLE HYPR RISE

My **Arch Linux + Hyprland** desktop. I like purple, a quiet bar and a slightly transparent terminal.

[Gallery](#gallery) · [Waybar](#waybar) · [Wallpapers](#wallpapers) · [Displays](#displays) · [Shortcuts](#shortcuts) · [Installation](#installation) · [Customization](#customization)

## Gallery

[![Full Hyprland desktop with Waybar, the purple Arch wallpaper and Fastfetch in Kitty](screenshots/gallery/desktop.png)](screenshots/desktop-overview.png)

**Desktop**  ·  [Full resolution](screenshots/desktop-overview.png)  ·  [Kitty + Fastfetch close-up](screenshots/gallery/overview.png)

I keep the clock in the middle and the workspaces on the left. The arrow next to the keyboard layout opens eight square tiles in two columns. Here's a closer look at the tray and three of the panels I use most.

![Clock tools, speed gauges, calendar and the eight-tile Waybar tray](screenshots/gallery/tools.png)

**Waybar**  ·  [Tray](screenshots/quick-tray.png)  ·  [Clock tools](screenshots/clock-tools.png)  ·  [Calendar](screenshots/calendar-notes.png)  ·  [Speed test](screenshots/speed-test-panel.png)

### Settings preview

Click the gear in the bottom-right corner to open [Settings](config/waybar/scripts/purple-settings). I built this home screen to try out the colors and layout. It shows a few details from your machine. The nine cards are a visual preview and don't change anything.

<p align="center">
  <a href="screenshots/desktop-settings.png"><img src="screenshots/gallery/settings.png" width="82%" alt="Settings preview with a purple mountain landscape and nine category cards"></a>
</p>

## Waybar

I like seeing the time. I don't need to watch every second go by. **Left-click the clock** to show seconds and click it again to hide them.

**A–G** stay on the bar even when empty. The layout indicator has room for both English and Ukrainian, so the arrow stays put when I switch languages.

Click a tile to open its panel on the left. Click it again to fold it away, or press **Esc** to close the tray. The gear opens a separate window.

| Left | Right |
| --- | --- |
| **Sound** · Scroll in 5% steps or click for volume, mute and Pavucontrol. | **Wallpapers** · Pick a thumbnail to change the background. |
| **Clock tools** · Set an alarm, run a timer or start the stopwatch. | **Calendar** · Pick a day to write a note. Click the month heading to jump between months and years. |
| **Codex** · Check usage limits and reset times with the local Codex CLI. | **Server** · Check a machine on your tailnet. |
| **Speed test** · Measure download and upload speeds against Cloudflare. | **Settings** · Open the desktop settings preview. |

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

Add your own images directly to **`~/.config/hypr/`**. The picker reads PNG, JPEG, WebP and BMP files in that folder each time you open it. It skips subfolders.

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
| Super + N | Toggle the SwayNC notification center |
| Super + Shift + N | Send a four-second test notification |
| Super + V | Open clipboard history in Rofi |
| Super + X | Select a region and edit the screenshot in Swappy |
| Super + L | Lock the screen |
| F8 | Toggle Enter repeat every 50 ms. Changing focus stops it. |

[All bindings and window rules](config/hypr/hyprland.lua)

## Installation

These are my daily dotfiles for Arch Linux and Hyprland with Lua support. Review the [startup commands and keybindings](config/hypr/hyprland.lua) before copying anything. If you're updating an existing setup, back up your local display rules first.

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

The gear works as soon as the Waybar scripts are in place. To add Settings to the application launcher too, install the desktop entry.

```bash
install -Dm644 assets/org.fillos.PurpleSettings.desktop ~/.local/share/applications/org.fillos.PurpleSettings.desktop
```

Review the copied settings before logging into Hyprland. I keep the [terminal](config/kitty/), [Fastfetch](config/fastfetch/), [Cava](config/cava/) and [SwayNC](config/swaync/) configs separate so they're easy to swap out.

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
