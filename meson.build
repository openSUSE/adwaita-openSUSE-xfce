project('adwaita-opensuse-xfce',
  version: '0.1.0',
  license: 'GPL-3.0-or-later',
  license_files: 'COPYING',
  meson_version: '>= 1.3.0',
)

theme = 'Adwaita-openSUSE-xfce'
themes_dir = get_option('datadir') / 'themes'

# The xfwm4 images and themerc are generated at build time by xfwm4/render.py.
python = find_program('python3')
render = files('xfwm4/render.py')
xfwm4_files = run_command(python, '-I', render, '--list', check: true
                         ).stdout().strip().split('\n')

# light/ and dark/ hold what differs per variant (colours, index.theme),
# common/ the widget rules both share. The light theme also gets the dark
# CSS as gtk-dark.css, for apps that prefer dark.
foreach variant, suffix : {'light': '', 'dark': '-dark'}
  dir = themes_dir / (theme + suffix)
  install_data(variant / 'index.theme', install_dir: dir)

  # GTK 4
  install_data(variant / 'gtk-4.0/gtk.css', 'common/gtk-4.0/common.css',
               install_dir: dir / 'gtk-4.0')
  install_data('dark/gtk-4.0/gtk.css', rename: 'gtk-dark.css',
               install_dir: dir / 'gtk-4.0')

  # GTK 3: gtk.css imports colors-<variant>.css and common.css
  install_data(variant / 'gtk-3.0/gtk.css',
               variant / 'gtk-3.0/colors-@0@.css'.format(variant),
               'common/gtk-3.0/common.css', install_dir: dir / 'gtk-3.0')
  install_data('dark/gtk-3.0/gtk.css', rename: 'gtk-dark.css',
               install_dir: dir / 'gtk-3.0')
  if variant == 'light'
    install_data('dark/gtk-3.0/colors-dark.css', install_dir: dir / 'gtk-3.0')
  endif

  # GTK 2 (Murrine engine): gtkrc sets the colours and includes common.rc
  install_data(variant / 'gtk-2.0/gtkrc', 'common/gtk-2.0/common.rc',
               install_dir: dir / 'gtk-2.0')

  # xfwm4, see <variant>/meson.build
  subdir(variant)
endforeach
