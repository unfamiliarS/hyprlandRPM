#!/usr/bin/env bash
set -euo pipefail

dispatcher=${1:?}
target=${2:?}
monitor=${3:-}
active=$(hyprctl -j monitors | jq -er --arg name "$monitor" '
    .[] | select(if $name == "" then .focused else .name == $name end)
    | [.name, .activeWorkspace.id, .focused] | @tsv')
IFS=$'\t' read -r monitor current focused <<< "$active"

# Each monitor starts at a default workspace (1, 11, ...). Interleave
# successive blocks of ten so they never overlap, even beyond the first page.
layout=$(hyprctl -j workspacerules | jq -r --arg name "$monitor" '
    [.[] | select(.default == true and .monitor and (.workspaceString | test("^[0-9]+$")))
        | {name: .monitor, id: (.workspaceString | tonumber)}] | sort_by(.id)
    | if length > 1 and (to_entries | all(.value.id == .key * 10 + 1))
      then . as $rules | .[] | select(.name == $name) | [.id, ($rules | length)] | @tsv
      else empty end')
if [[ -z $layout ]]; then
    if [[ $target =~ ^[0-9]+$ ]]; then
        target=$(( (current - 1) / 10 * 10 + target ))
    elif [[ $target =~ ^[+-][0-9]+$ ]]; then
        target="r$target"
    fi
    exec hyprctl dispatch "$dispatcher" "$target"
fi
IFS=$'\t' read -r first count <<< "$layout"
if [[ $target =~ ^[+-][0-9]+$ ]]; then
    page=$(( (current - first) / (10 * count) ))
    local_id=$(( page * 10 + (current - 1) % 10 + 1 + target ))
elif [[ $target =~ ^[0-9]+$ ]]; then
    local_id=$target
else
    exec hyprctl dispatch "$dispatcher" "$target"
fi
(( local_id > 0 )) || exit 0
id=$(( first + (local_id - 1) / 10 * 10 * count + (local_id - 1) % 10 ))
if [[ $dispatcher == workspace && $id == "$current" ]]; then
    exit 0
fi
if [[ $dispatcher == workspace && $focused == false ]]; then
    hyprctl dispatch focusmonitor "$monitor" >/dev/null
fi
exec hyprctl dispatch "$dispatcher" "$id"
