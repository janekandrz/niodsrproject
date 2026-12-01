# Automatyczne ładowanie zbudowanego workspace'u ROS 2 w Pixi (bash i zsh)
if [ -n "${PIXI_PROJECT_ROOT:-}" ]; then
  if [ -n "${ZSH_VERSION:-}" ] && [ -f "$PIXI_PROJECT_ROOT/.pixi-ws/install/setup.zsh" ]; then
    source "$PIXI_PROJECT_ROOT/.pixi-ws/install/setup.zsh"
  elif [ -n "${BASH_VERSION:-}" ] && [ -f "$PIXI_PROJECT_ROOT/.pixi-ws/install/setup.bash" ]; then
    source "$PIXI_PROJECT_ROOT/.pixi-ws/install/setup.bash"
  elif [ -f "$PIXI_PROJECT_ROOT/.pixi-ws/install/setup.sh" ]; then
    . "$PIXI_PROJECT_ROOT/.pixi-ws/install/setup.sh"
  fi
fi
