# PURPLE HYPR RISE

A personal **Arch Linux + Hyprland** desktop configuration built around a deep-purple aesthetic, transparent surfaces, custom Waybar modules, terminal theming and a practical keyboard-driven workflow.

> Personal setup. Made to be used, tweaked and broken until it feels right.

---

## Preview

<p align="center">
  <img src="screenshots/desktop-main.png" alt="Purple-Hypr-Rise desktop" width="100%">
</p>

<p align="center">
  <img src="screenshots/desktop-apps.png" alt="Hyprland desktop with the system settings window" width="49%">
  <img src="screenshots/terminal-cava.png" alt="Waybar clock and timer controls" width="49%">
  <img src="screenshots/clock-tools.png" alt="Waybar alarm, timer and stopwatch controls" width="49%">
  <img src="screenshots/calendar-notes.png" alt="Waybar calendar with a note field" width="49%">
</p>

---

## Highlights

- **Hyprland** — Lua-based configuration, animations, gestures, keybindings and window rules.
- **Purple visual identity** — dark surfaces, vivid accents, transparency and blur.
- **Waybar** — a centered clock and seven little tiles tucked behind one arrow, with quick access to sound, wallpapers, timers and more.
- **Dolphin** — Hypr Lavender matches the dark purple surfaces and lavender accents of Waybar.
- **Kitty + Cava** — themed terminal and audio visualizer.
- **Fastfetch** — customized system information display.
- **Speed test** — live download and upload gauges, with results shown in Mbps.
- **Desktop integration** — Qt6ct, GTK font settings, clipboard history, notifications and OSD.
- **Wallpaper setup** — a thumbnail picker in Waybar and wallpaper selection that sticks between sessions.

## Stack

| Area | Components |
|---|---|
| Compositor | Hyprland |
| Bar | Waybar, GTK 3, GTK Layer Shell, PyGObject, Pycairo |
| File manager | Dolphin |
| Terminal | Kitty |
| Launcher | Hyprlauncher, Rofi |
| System info | Fastfetch |
| Audio visualizer | Cava |
| Notifications / OSD | SwayNC, SwayOSD |
| Clipboard | Cliphist |
| Qt appearance | Qt6ct |
| Wallpaper | mpvpaper |
| Screenshot workflow | grim, slurp, Swappy |
| Media controls | Playerctl |

Some tools are optional and can be removed from the configuration if you do not use them.

## Typography

The setup uses different typefaces for different parts of the desktop:

| Component | Typeface |
|---|---|
| Kitty | Unbounded Nerd Font |
| Waybar | SF Pro Display |
| Workspaces and keyboard layout | JetBrainsMono Nerd Font Mono |
| Tray icons | JetBrainsMono Nerd Font Propo |
| Qt applications | Unbounded |
| GTK interface | Noto Sans |

Install the fonts separately before applying the configuration. Font package names may differ depending on the source you use.

To restore the GTK interface font:

```bash
./scripts/set-font.sh
```

## Installation

This repository is a personal configuration, not a universal installer. Review the files before copying them: some settings (monitor output, wallpaper paths, autostart commands and installed applications) are specific to my machine.

```bash
git clone https://github.com/Fillos-A98/Purple-Hypr-Rise.git
cd Purple-Hypr-Rise
```

Install the required Arch Linux packages:

```bash
bash scripts/install-dependencies.sh
```

The installer uses `pacman` for official repository packages and `yay` or `paru` for AUR packages. Install an AUR helper first if you want it to install `mpvpaper` automatically.

Back up your existing configuration, then copy the included configs:

```bash
mkdir -p ~/.config
install -Dm755 scripts/ee-preset-overlay ~/.local/bin/ee-preset-overlay
cp -r config/* ~/.config/
cp .bashrc ~/.bashrc
cp .bash_profile ~/.bash_profile
```

Apply the GTK font setting:

```bash
chmod +x scripts/set-font.sh
./scripts/set-font.sh
```

Log into Hyprland and adjust the machine-specific values before relying on the setup.

### Waybar

I like seeing the time. I don't need to watch every second go by. **Left-click the clock** to show seconds and click it again to hide them.

I keep **A–G** on the bar even when they're empty. The layout indicator has enough room for both English and Ukrainian, so the tray stays put when I switch languages.

Click the arrow next to the keyboard layout. Each tile opens a panel on the left. Click the same tile again to put it away, or press **Esc** to close the whole tray.

![Vertical Waybar tray with its seven tiles](screenshots/waybar-tray.png)

The clock tools panel includes an alarm, timer and stopwatch. The calendar panel lets you add a note to a selected day.

<p align="center">
  <img src="screenshots/clock-tools.png" alt="Alarm, timer and stopwatch panel" width="49%">
  <img src="screenshots/calendar-notes.png" alt="Calendar panel with a note field" width="49%">
</p>

| Tile | What it does |
|---|---|
| Sound | Scroll in 5% steps or click for the volume slider, mute and Pavucontrol. |
| Wallpapers | Pick a wallpaper from the thumbnails. |
| Clock tools | Set an alarm, start a timer or run the stopwatch. They keep running with the tray closed while Waybar is running. |
| Calendar | Pick a day and type a note. Click the month heading to jump to another month or year. |
| Codex | Check remaining usage and reset times. Requires the local Codex CLI. |
| Server | Check whether a machine on your tailnet is reachable. |
| Speed test | Measure download and upload speeds against Cloudflare. |

The calendar starts on Monday. A mint line marks days with notes. Notes save as you type in `~/.local/state/waybar/calendar.sqlite3` (or under `$XDG_STATE_HOME`). Clear the field to remove a note.

For the optional server check, install Tailscale and set `WAYBAR_SERVER_HOST` to your machine's Tailscale name or IP in Waybar's environment before starting it. Set `WAYBAR_SERVER_NAME` if you want a custom label. With no host set, the tile stays gray and skips the check.

SwayNC popups sit in the bottom-right corner, leaving room for the tray. The notification center still opens at the top right.

### Speed test

![Speed test panel with download and upload results](screenshots/speed-test.png)

Opening the panel uses no test traffic. Click **Start test** to measure download and upload in Mbps. Click **Stop** or close the panel to cancel. A full run transfers up to 128 MB of test data. The numbers are an estimate for a single HTTPS connection to Cloudflare.

I also use it from the terminal when I just want the numbers.

```bash
~/.config/waybar/scripts/speed_test.py
```

### Wallpapers

Drop your PNG, JPEG, WebP or BMP files directly into `~/.config/hypr/` and open the picker. Click a thumbnail to apply it with mpvpaper. Hyprland loads your last pick on startup. If the file is gone, it falls back to the included `wallpaper22.png`.

### Hyprland indicators

**F8** toggles Enter repeat every 50 ms for the focused window. Press F8 again or change focus to stop. The top-right indicator stays visible while repeat is active.

The EasyEffects indicator follows the microphone preset, including changes made in the app. Start EasyEffects 8 and create or import the following input presets to use the shortcuts. The preset files are local to this setup.

| Shortcut | Microphone preset | Indicator |
| --- | --- | --- |
| Ctrl + F1 | Reverberation | Reverberation |
| Ctrl + F2 | Noise Reduction | Hidden |
| Ctrl + F3 | Pitch | Pitch |

Hyprland starts the Python helper automatically. It reads the local EasyEffects socket and hides the indicator when EasyEffects is unavailable.

The OBS shortcuts use local helpers in `~/.local/bin`. Supply your own `obs-scene` for Ctrl + F5 and Ctrl + F6 and `obs-start` for Super + O, or remove those bindings. Keep OBS credentials out of the repository.

### Dolphin colors

Close Dolphin and back up any existing `~/.config/dolphinrc` and `~/.local/share/color-schemes/HyprLavender.colors` files. From the repository root, install the scheme and select it for Dolphin only.

```bash
install -Dm644 assets/color-schemes/HyprLavender.colors ~/.local/share/color-schemes/HyprLavender.colors
kwriteconfig6 --file dolphinrc --group UiSettings --key ColorScheme HyprLavender
```

Reopen Dolphin with **Super + E**. To switch back, select your previous scheme from Dolphin’s color scheme menu.

## Repository layout

```text
Purple-Hypr-Rise/
├── assets/
│   ├── color-schemes/
│   └── icons/
├── config/
│   ├── cava/
│   ├── fastfetch/
│   ├── hypr/
│   ├── kitty/
│   ├── qt6ct/
│   ├── swaync/
│   └── waybar/
│       └── scripts/
├── scripts/
│   ├── ee-preset-overlay
│   ├── install-dependencies.sh
│   └── set-font.sh
├── screenshots/
├── tests/
├── .bashrc
├── .bash_profile
└── README.md
```

## Customization notes

- Update the monitor name and resolution in the Hyprland configuration.
- Review the autostart commands and add your own wallpapers to `~/.config/hypr/`.
- Install the fonts listed above separately; SF Pro Display and Unbounded Nerd Font are not installed by the dependency script.
- Review keybindings and scripts before using them.

The screenshots show the current desktop, Waybar tray, clock tools, calendar notes and speed test. The wallpaper shown here is available [here](https://drive.google.com/drive/folders/1ubTPX-AHSEwgFKzmN4rK6RSA_vKdBR9p?usp=sharing); the setup ships with `wallpaper22.png`.

## Checks

Run the clock and speed test checks from the repository root. They use temporary state and simulated transfers.

```bash
python -m unittest discover -s tests -v
```

## License

MIT
