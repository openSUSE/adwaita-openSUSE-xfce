# Adwaita-openSUSE-xfce

A libadwaita-style theme for the Xfce desktop on openSUSE, in light and dark variants.

![Dark variant](screenshots/compare-dark.png)

| Variant | Folder |
|---|---|
| Light | `Adwaita-openSUSE-xfce` |
| Dark | `Adwaita-openSUSE-xfce-dark` |

Components:

- **Xfwm4** – window borders and titlebar buttons matching libadwaita 1.10
- **GTK 3** – Xfce itself (panel, Thunar, settings, menus) and other GTK 3 apps
- **GTK 4** – plain GTK 4 apps (pavucontrol, Shotwell, Transmission…)
- **GTK 2** – old GTK 2 apps, and Qt apps that use the gtk2 style

libadwaita apps (Files, Text Editor, File Roller…) always draw their own
libadwaita style and ignore GTK themes, so they already match.

## Requirements

- Meson 1.3 or newer
- GTK 4.16 or newer (tested on 4.24)
- Python 3 (draws the window manager images at build time)
- xfwm4 4.16 or newer (tested on 4.20)
- Murrine GTK 2 engine (only for the GTK 2 part)

On openSUSE Tumbleweed, install everything with:

```sh
sudo zypper install meson python3 xfwm4 libgtk-3-0 libgtk-4-1 gtk2-engine-murrine
```

## Install

### Current user only

```sh
meson setup build --prefix=$HOME/.local
meson install -C build
```

This installs the themes to `~/.local/share/themes`.

### All users

```sh
meson setup build --prefix=/usr
sudo meson install -C build
```

This installs the themes to `/usr/share/themes`.


### Using the settings apps

1. Open **Settings → Appearance → Style** and pick `Adwaita-openSUSE-xfce`
   or `Adwaita-openSUSE-xfce-dark`.
2. Open **Settings → Window Manager → Style** and pick the same name.
3. Optional, for the libadwaita look: set **Title font** to `Cantarell Bold 11`, and
   drag the window menu button off the **Button layout** so only
   minimize, maximize and close remain.

### From a terminal

```sh
# Light (add -dark for the dark variant)
xfconf-query -c xsettings -p /Net/ThemeName -s Adwaita-openSUSE-xfce
xfconf-query -c xfwm4 -p /general/theme -s Adwaita-openSUSE-xfce

# Optional libadwaita look
xfconf-query -c xfwm4 -p /general/title_font -s "Cantarell Bold 11"
xfconf-query -c xfwm4 -p /general/button_layout -s "|HMC"
```

To try the theme on a single app without changing your desktop:

```sh
GTK_THEME=Adwaita-openSUSE-xfce-dark thunar
```

### Qt apps

Qt apps can take this theme's colours and widget shapes through the GTK 2
part. Install the gtk2 style for Qt (`libqt5-qtstyleplugins-platformtheme-gtk2`
for Qt 5, `qt6gtk2` for Qt 6), then either:

- in **qt5ct** / **qt6ct**, set **Style** to `gtk2` / `qt6gtk2` and the
  **Palette** to *Default* (a custom palette overrides the theme colours), or
- set `QT_QPA_PLATFORMTHEME=gtk2` in your session environment.


## Uninstall

From the project folder, using the same `build` folder you installed from:

```sh
ninja -C build uninstall          # current user
sudo ninja -C build uninstall     # all users
```

Or delete the two theme folders from `~/.local/share/themes` or `/usr/share/themes`.

## Development

The source is split by variant:

| Folder | Contents |
|---|---|
| `light/`, `dark/` | What differs per variant: `index.theme` and the colours for GTK 2, 3 and 4 |
| `common/` | Widget rules shared by both variants, per GTK version |
| `xfwm4/` | `render.py`, which draws the window manager images |

Meson combines them at install time into the two theme folders. The light
theme also gets the dark CSS as `gtk-dark.css`, for apps that prefer dark.

The xfwm4 images and `themerc` are generated, not drawn by hand. Sizes,
colours and icon shapes live in `xfwm4/render.py`, which meson runs at build
time; the output goes to `build/light/` and `build/dark/`. Corners are XPM
files because xfwm4 takes the window shape from XPM transparency only;
everything else is PNG.

GTK 3 loads GTK 3's built-in Adwaita at runtime and restyles it.
`<variant>/gtk-3.0/colors-<variant>.css` sets the colours and
`common/gtk-3.0/common.css` holds the widget rules (including Xfce panel and
Thunar details). GTK 3 CSS has no `oklab()`, so the accent text colours are
precomputed libadwaita values. Preview with `gtk3-widget-factory` (package
`gtk3-devel`).

GTK 4 works the same way with GTK's built-in theme: `<variant>/gtk-4.0/gtk.css`
sets the colours and `common/gtk-4.0/common.css` holds the widget rules.
Preview with `gtk4-widget-factory` (package `gtk4-devel-tools`).

GTK 2 is drawn by the Murrine engine with gradients and gloss turned off.
`<variant>/gtk-2.0/gtkrc` sets the colours (pre-blended, GTK 2 has no
transparency) and includes `common/gtk-2.0/common.rc`, which holds the widget
rules. Preview it with any GTK 2 app.

## License

GNU General Public License, version 3 or later (GPL-3.0-or-later). See [COPYING](COPYING).

Written with help from Claude Code.
