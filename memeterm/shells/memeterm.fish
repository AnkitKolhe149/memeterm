# memeterm: fish integration
set -g __memeterm_count 0
set -g __memeterm_repeat 0
set -g __memeterm_prev ""

function __memeterm_postexec --on-event fish_postexec
    set -l st $status
    test -z "$argv[1]"; and return
    set -g __memeterm_count (math $__memeterm_count + 1)
    if test "$argv[1]" = "$__memeterm_prev"
        set -g __memeterm_repeat (math $__memeterm_repeat + 1)
    else
        set -g __memeterm_repeat 1
        set -g __memeterm_prev "$argv[1]"
    end
    set -l every 5
    set -q MEMETERM_EVERY; and set every $MEMETERM_EVERY
    if test (math $__memeterm_count % $every) -eq 0
        command memeterm show --cmd "$argv[1]" --status $st \
            --count $__memeterm_count --repeat $__memeterm_repeat
    end
end
