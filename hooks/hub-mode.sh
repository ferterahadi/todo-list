# Sourced by the local maintenance hooks. Never migrate a previous checkout
# or make an unsolicited network request when a remote hub is configured.
if [ "${TODO_HUB_MODE-}" = local ] ||
   { [ -z "${TODO_HUB_MODE+x}" ] && [ ! -e "$HOME/.config/todo-list/hub.json" ]; }; then
  return 0
fi
if [ "${0##*/}" = bootstrap-hub.sh ]; then
  printf '%s\n' 'todo-list: remote hub configured. For any hub request use a todo-list skill and its todo-conventions/scripts/hub.py open and save/close protocol. Never read or edit the old local hub. Local maintenance hooks are disabled.'
fi
exit 0
