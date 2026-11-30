# memeterm: zsh integration
typeset -gi __memeterm_count=0 __memeterm_repeat=0
typeset -g  __memeterm_cmd="" __memeterm_prev=""

__memeterm_preexec() { __memeterm_cmd="$1" }

__memeterm_precmd() {
  local st=$?
  [[ -z "$__memeterm_cmd" ]] && return   # empty Enter
  (( __memeterm_count++ ))
  if [[ "$__memeterm_cmd" == "$__memeterm_prev" ]]; then
    (( __memeterm_repeat++ ))
  else
    __memeterm_repeat=1
    __memeterm_prev="$__memeterm_cmd"
  fi
  if (( __memeterm_count % ${MEMETERM_EVERY:-5} == 0 )); then
    command memeterm show --cmd "$__memeterm_cmd" --status $st \
      --count $__memeterm_count --repeat $__memeterm_repeat
  fi
  __memeterm_cmd=""
}

autoload -Uz add-zsh-hook
add-zsh-hook preexec __memeterm_preexec
precmd_functions=(__memeterm_precmd $precmd_functions)  # first, to keep $?
