# xfwm4 images and themerc, generated at build time by xfwm4/render.py.
# Called from the top-level meson.build with variant and dir set.
custom_target('xfwm4-' + variant,
  output: xfwm4_files,
  command: [python, '-I', render, variant, '@OUTDIR@'],
  install: true,
  install_dir: dir / 'xfwm4',
)
