#!/usr/bin/env bash
# A trial, on a branch of its own: what does tmux answer to the calls that open a second window beside
# the present one, find it again and close it? It prints each call, what came back and the exit status,
# and judges nothing. It ends with status 1 only when it did not reach its own end.
#
#   bash scripts/tmux-try.sh            starts a tmux server and runs the second part in a window of it
#   bash scripts/tmux-try.sh inside     that second part; the first one calls it
#
# What it prints of the machine: of the environment the names alone, and values only of what it set
# itself, of TMUX, TMUX_PANE and TERM; its working folder; the command lines of the processes it started;
# the prompt of a shell; and the first screen of Claude Code, where nobody has signed in. Written for bash
# 3.2, which is what macOS brings.
#
# It ends the tmux server it talks to, with every session in it. So it runs on a machine of GitHub's alone.

set -u
if [ "${GITHUB_ACTIONS-}" != true ]; then
  echo 'tmux-try: refused, since this is no machine of GitHub Actions: it would end every tmux session here' >&2
  exit 2
fi
SELF=$(cd "$(dirname "$0")" && pwd)/$(basename "$0")
S=trial
ALL='#{session_name} #{window_id} #{window_index} #{pane_id} #{pane_pid} active=#{window_active} [#{window_name}]'

say() { printf '\n===== %s\n' "$*"; }

shown() {
  local a
  for a in "$@"; do
    case $a in
      '' | *[!A-Za-z0-9@%_./:=+-]*) printf " '%s'" "$a" ;;
      *) printf ' %s' "$a" ;;
    esac
  done
}

# Prints the call, its output behind "|" and its exit status. Leaves the first line in $ANSWER.
run() {
  local out rc
  printf '$%s\n' "$(shown "$@")"
  out=$("$@" 2>&1)
  rc=$?
  if [ -n "$out" ]; then printf '%s\n' "$out" | sed 's/^/  | /'; else echo '  (it printed nothing)'; fi
  printf '  rc=%s\n' "$rc"
  ANSWER=$(printf '%s\n' "$out" | head -n 1)
  return 0
}

# The same for a call that may not come back: it is stopped after 30 seconds. Its output goes to a file and
# not through a pipe, because a pipe would wait for every process that the call leaves behind.
bounded() {
  local rc
  printf '$%s\n' "$(shown "$@")"
  perl -e 'alarm 30; exec @ARGV' "$@" < /dev/null > bounded.txt 2>&1
  rc=$?
  if [ -s bounded.txt ]; then sed 's/^/  | /' bounded.txt; else echo '  (it printed nothing)'; fi
  printf '  rc=%s\n' "$rc"
}

# Takes the window id that the last answer begins with. Without one, WIN names no window, so that no later
# call falls back on the window this script runs in.
window_from_answer() {
  case ${ANSWER%% *} in
    @[0-9]*) WIN=${ANSWER%% *} ;;
    *) WIN=@none; echo '  NO WINDOW ID CAME: what this play says of that window means nothing' ;;
  esac
}

# The same for the process id that the last answer ends with.
process_from_answer() {
  case ${ANSWER##* } in
    '' | *[!0-9]*) PID=none; echo '  NO PROCESS ID CAME: what this play says of that process means nothing' ;;
    *) PID=${ANSWER##* } ;;
  esac
}

# One target, asked in two ways: display-message may print an empty line and end with 0 where it finds
# nothing, and list-panes says so.
target() {
  run tmux display-message -p -t "$1" '#{window_id} #{pane_id}'
  run tmux list-panes -t "$1" -F '#{window_id} #{pane_id}'
}

# Waits up to 10 seconds until a window shows a text.
until_seen() {
  local n=0
  while [ "$n" -lt 10 ]; do
    tmux capture-pane -p -t "$1" 2>/dev/null | grep -qF -- "$2" && return 0
    sleep 1
    n=$((n + 1))
  done
  echo "  NOT SEEN within 10 seconds: $2"
}

# A process and all below it: the ids alone.
below() {
  ps -A -o pid=,ppid= | awk -v root="$1" '
    { parent[$1] = $2 }
    END {
      for (one in parent) {
        up = one
        while ((up in parent) && up != root && up + 0 > 1) up = parent[up]
        if (up == root) print one
      }
    }'
}

# The same with their command lines, and no other line of the process list. Leaves the ids in $FAMILY.
family() {
  FAMILY=$(below "$1" | sort -n | tr '\n' ' ')
  echo "  process $1 and all below it: ${FAMILY:-none}"
  local one
  for one in $FAMILY; do ps -ww -o pid=,ppid=,command= -p "$one" | sed 's/^/  | /'; done
}

alive() {
  local one
  for one in "$@"; do
    case $one in
      *[!0-9]*) echo "  process $one: not known" ;;
      *) if kill -0 "$one" 2>/dev/null; then echo "  process $one: alive"; else echo "  process $one: gone"; fi ;;
    esac
  done
}

windows() { run tmux list-windows -t "$S" -F "$ALL"; }

outside() {
  say 'O1. The machine'
  run uname -srm
  echo "  bash $BASH_VERSION"
  run tmux -V
  echo "  TMUX is ${TMUX-not set}"

  say 'O2. No server runs yet'
  run tmux list-sessions
  run tmux new-window -d -n nobody
  run tmux display-message -p '#{session_name}'

  say 'O3. A server and its first session'
  TRY_SERVER=set-when-the-server-started run tmux new-session -d -s "$S" -n first -x 160 -y 50
  run tmux list-sessions
  run tmux show-options -g default-shell
  windows

  say 'O4. From outside tmux, with the server running'
  run tmux display-message -p '#{session_name} #{window_name}'
  run tmux new-window -d -t "$S:" -P -F "$ALL" -n from-outside 'sleep 300'
  run tmux kill-window -t "$S:from-outside"

  export TRY_DIR
  TRY_DIR=$(mktemp -d)
  say 'The second part, in a window that is not the active one'
  tmux new-window -d -t "$S:" -n inside -e "TRY_DIR=$TRY_DIR" "bash '$SELF' inside > '$TRY_DIR/inside.txt' 2>&1"
  local n=0
  while [ ! -e "$TRY_DIR/done" ] && [ "$n" -lt 300 ]; do
    sleep 1
    n=$((n + 1))
  done
  cat "$TRY_DIR/inside.txt"
  tmux kill-server
  if [ -e "$TRY_DIR/done" ]; then
    printf '\nTHE END WAS REACHED after %s seconds\n' "$n"
  else
    printf '\nTHE SECOND PART DID NOT REACH ITS END in %s seconds\n' "$n"
    exit 1
  fi
}

inside() {
  local a b n name client
  cd "$TRY_DIR" || exit 1
  mkdir 'a folder'

  cat > argv.sh <<'EOF'
echo "arguments: $#"
for a in "$@"; do echo "<$a>"; done
echo 'that is all'
sleep 300
EOF
  cat > names.sh <<'EOF'
{
  echo "names: $(compgen -e | grep -v '^TRY_' | sort | tr '\n' ' ')"
  echo "TERM=${TERM-} TMUX=${TMUX-} TMUX_PANE=${TMUX_PANE-}"
  env | grep '^TRY_' | grep -v '^TRY_DIR=' | sort
  echo "folder: $PWD"
  ps -ww -o pid=,ppid=,command= -p "$$"
  ps -ww -o pid=,ppid=,command= -p "$PPID"
} > "$1.part" 2>&1
mv "$1.part" "$1"
EOF

  say 'I1. What this window got, and where it is'
  bash names.sh i1.txt
  sed 's/^/  | /' i1.txt
  run tmux display-message -p "$ALL"
  run tmux display-message -p -t "$TMUX_PANE" "$ALL"

  say 'I2. A new window: the reply, the folder, the list'
  run tmux new-window -d -P -F "$ALL" -n aor-try-01 -c "$TRY_DIR/a folder" 'sleep 300'
  windows
  run tmux list-windows -t "$S"
  a=$(tmux list-windows -t "$S" -F '#{window_id} #{window_name}' | sed -n 's/ aor-try-01$//p')
  echo "  its id: ${a:-none}"
  run tmux display-message -p -t "${a:-@none}" '#{pane_start_path} #{pane_current_path} #{pane_current_command}'

  say 'I3. The same name twice, and the ways to name a window'
  run tmux new-window -d -P -F '#{window_id} #{pane_id}' -n aor-try-01 'sleep 300'
  window_from_answer
  b=${ANSWER##* }
  target "$S:aor-try-01"
  target "=$S:=aor-try-01"
  target "$S:aor-try"
  target "$WIN"
  target "$S:$WIN"
  target "${b:-%none}"
  target "$S:${b:-%none}"
  target "$S:$WIN.${b:-%none}"
  target @999
  run tmux kill-window -t @999

  say 'I4. Names with a blank, a colon, a dot, and with all three'
  for name in 'two words' 'a:colon' 'a.dot' 'try: two words 1.5'; do
    run tmux new-window -d -P -F "$ALL" -n "$name" 'sleep 300'
    target "$S:$name"
    target "$S:=$name"
  done

  say 'I5. Which variables a new window gets'
  export TRY_CALLER=set-by-the-caller
  run tmux set-environment -t "$S" TRY_SESSION set-for-the-session
  run tmux new-window -d -n vars -e TRY_E=given-with-e "bash '$TRY_DIR/names.sh' '$TRY_DIR/i5a.txt'"
  run tmux new-window -d -n vars "env -u TRY_SERVER -u TRY_SESSION bash '$TRY_DIR/names.sh' '$TRY_DIR/i5b.txt'"
  n=0
  while { [ ! -e i5a.txt ] || [ ! -e i5b.txt ]; } && [ "$n" -lt 10 ]; do
    sleep 1
    n=$((n + 1))
  done
  echo '  with -e TRY_E:'
  sed 's/^/  | /' i5a.txt
  echo '  behind env -u TRY_SERVER -u TRY_SESSION:'
  sed 's/^/  | /' i5b.txt

  say 'I6. Arguments: as separate words, and as one string'
  run tmux new-window -d -P -F '#{window_id}' -n words bash "$TRY_DIR/argv.sh" -n 'try: two words' "it's" 'a"b' '$HOME' ''
  window_from_answer
  until_seen "$WIN" 'that is all'
  run tmux capture-pane -p -t "$WIN"
  run tmux new-window -d -P -F '#{window_id}' -n string "bash '$TRY_DIR/argv.sh' -n 'try: two words' \"it's\" 'a\"b' '\$HOME' ''"
  window_from_answer
  until_seen "$WIN" 'that is all'
  run tmux capture-pane -p -t "$WIN"

  say 'I7. What is left when the command ends'
  echo '  the command ends, nothing else is said:'
  run tmux new-window -d -P -F '#{window_id}' -n ends 'sleep 2; echo last words; exit 3'
  window_from_answer
  sleep 5
  target "$WIN"
  run tmux capture-pane -p -t "$WIN"
  echo '  with remain-on-exit, set while the command still runs:'
  run tmux new-window -d -P -F '#{window_id}' -n stays 'sleep 2; echo last words; exit 3'
  window_from_answer
  run tmux set-option -w -t "$WIN" remain-on-exit on
  sleep 5
  run tmux list-panes -t "$WIN" -F 'dead=#{pane_dead} status=#{pane_dead_status} #{pane_pid}'
  run tmux capture-pane -p -t "$WIN"
  echo '  with a shell after it:'
  run tmux new-window -d -P -F '#{window_id}' -n shell 'sleep 2; echo last words; exec "${SHELL:-/bin/sh}"'
  window_from_answer
  sleep 5
  run tmux list-panes -t "$WIN" -F 'dead=#{pane_dead} #{pane_pid} #{pane_current_command}'
  run tmux capture-pane -p -t "$WIN"

  say 'I8. The two screens of a window, and a program that gives itself a name'
  run tmux new-window -d -P -F '#{window_id}' -n screens "printf 'on the first screen\\n'; printf '\\033[?1049h'; printf '\\033ka name by the program\\033\\\\'; printf '\\033]2;a title by the program\\007'; printf 'on the second screen\\n'; sleep 300"
  window_from_answer
  until_seen "$WIN" 'on the second screen'
  run tmux capture-pane -p -t "$WIN"
  run tmux capture-pane -p -a -t "$WIN"
  run tmux display-message -p -t "$WIN" '[#{window_name}] [#{pane_title}]'
  run tmux show-options -w -t "$WIN" -A automatic-rename
  run tmux show-options -w -t "$WIN" -A allow-rename

  say 'I9. Closing a window, and what becomes of its processes'
  run tmux new-window -d -P -F '#{window_id} #{pane_pid}' -n plain 'sleep 300; true'
  window_from_answer
  process_from_answer
  sleep 2
  family "$PID"
  run tmux kill-window -t "$WIN"
  sleep 2
  alive $FAMILY
  echo '  closed a second time:'
  run tmux kill-window -t "$WIN"
  echo '  a process that ignores the hangup signal:'
  run tmux new-window -d -P -F '#{window_id} #{pane_pid}' -n stubborn "trap '' HUP; while :; do sleep 1; done"
  window_from_answer
  process_from_answer
  sleep 2
  family "$PID"
  run tmux kill-window -t "$WIN"
  sleep 2
  alive "$PID"
  [ "$PID" = none ] || kill -9 "$PID" 2>/dev/null

  say 'I10. Which window a person sees: nobody attached, then one client'
  run tmux list-clients
  run tmux new-window -d -P -F '#{window_id}' -n behind 'sleep 300'
  window_from_answer
  a=$WIN
  run tmux list-windows -t "$S" -f '#{window_active}' -F "$ALL"
  run tmux select-window -t "$a"
  run tmux list-windows -t "$S" -f '#{window_active}' -F "$ALL"
  run tmux new-session -d -s other -n elsewhere 'sleep 300'
  case $(uname -s) in
    Darwin) (sleep 60 | env -u TMUX -u TMUX_PANE TERM=xterm script -q /dev/null tmux attach-session -t other) > attach.txt 2>&1 & ;;
    *) (sleep 60 | env -u TMUX -u TMUX_PANE TERM=xterm script -qc 'tmux attach-session -t other' /dev/null) > attach.txt 2>&1 & ;;
  esac
  sleep 4
  run tmux list-clients -F '#{client_name} session=#{client_session} window=#{window_id}'
  client=${ANSWER%% *}
  if [ -z "$client" ]; then
    echo '  NO CLIENT CAME, so the rest of this play is left out. What the attempt said:'
    head -c 1000 attach.txt | tr -cd '[:print:]\n' | sed 's/^/  | /'
    echo
  else
    echo '  the person looks at the session "other"; now this session gets a new active window:'
    run tmux new-window -P -F "$ALL" -n in-front 'sleep 300'
    run tmux list-clients -F '#{client_name} session=#{client_session} window=#{window_id}'
    echo '  the client is sent to the window by its id alone, then by session and id:'
    run tmux switch-client -c "$client" -t "$a"
    run tmux list-clients -F '#{client_name} session=#{client_session} window=#{window_id}'
    run tmux switch-client -c "$client" -t other
    run tmux switch-client -c "$client" -t "$S:$a"
    run tmux list-clients -F '#{client_name} session=#{client_session} window=#{window_id}'
    run tmux list-windows -t "$S" -f '#{window_active}' -F "$ALL"
  fi

  say 'I11. Claude Code where nobody has signed in'
  if command -v claude > /dev/null; then
    bounded claude --version
    bounded claude agents --json
    run tmux new-window -d -P -F '#{window_id} #{pane_pid}' -n claude -c "$TRY_DIR/a folder" "claude -n 'try: two words'"
    window_from_answer
    process_from_answer
    sleep 15
    run tmux list-panes -t "$WIN" -F 'dead=#{pane_dead} #{pane_current_command} [#{window_name}]'
    family "$PID"
    run tmux capture-pane -p -t "$WIN"
    bounded claude agents --json
    run tmux kill-window -t "$WIN"
    sleep 3
    alive $FAMILY
  else
    echo '  claude is not installed here'
  fi

  say 'I12. All that is left'
  run tmux list-windows -a -F "$ALL"
  : > done
}

case ${1-} in
  inside) inside ;;
  *) outside ;;
esac
