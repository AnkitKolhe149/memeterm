# memeterm: bash integration
__memeterm_count=0
__memeterm_repeat=0
__memeterm_prev=""
__memeterm_last=""
__memeterm_ready=0

__memeterm_hook() {
  local status=$? num cmd
  read -r num cmd <<< "$(HISTTIMEFORMAT= builtin history 1)"
  # bash loads history after .bashrc, so on the first prompt just record
  # where history is instead of counting the previous session's last command
  if (( ! __memeterm_ready )); then
    __memeterm_ready=1
    __memeterm_last=$num
    return $status
  fi
  # Ignore empty Enter presses (history number didn't change)
  if [[ -n "$num" && "$num" != "$__memeterm_last" ]]; then
    __memeterm_last=$num
    (( __memeterm_count++ ))
    if [[ "$cmd" == "$__memeterm_prev" ]]; then
      (( __memeterm_repeat++ ))
    else
      __memeterm_repeat=1
      __memeterm_prev=$cmd
    fi
    if (( __memeterm_count % ${MEMETERM_EVERY:-5} == 0 )); then
      command memeterm show --cmd "$cmd" --status "$status" \
        --count "$__memeterm_count" --repeat "$__memeterm_repeat"
    fi
  fi
  return $status
}

# Run first so $? is still the user's exit code
PROMPT_COMMAND="__memeterm_hook${PROMPT_COMMAND:+;$PROMPT_COMMAND}"
