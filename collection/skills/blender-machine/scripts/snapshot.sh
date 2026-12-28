#!/bin/sh
# Record and restore working-tree states without commits, refs or changes to the index.
#
#   snapshot.sh take              print the id of a tree with the current files
#   snapshot.sh diff OLD NEW      print the binary patch from OLD to NEW
#   snapshot.sh restore ID        return the working files to ID and verify the result
#
# Run it from the project root. docs/art/ is left out, so a restore never touches logs, captures
# and records kept there. Untracked files are included, ignored ones are not. Files created after
# ID are deleted by `restore`. An id is an unreferenced Git object: `git gc` removes it in time.
set -eu

take() {
  dir=$(mktemp -d)
  GIT_INDEX_FILE="$dir/index"
  export GIT_INDEX_FILE
  if git rev-parse -q --verify HEAD >/dev/null; then git read-tree HEAD; else git read-tree --empty; fi
  # git add fails when an excluded path is itself ignored.
  if git check-ignore -q --no-index docs/art; then git add -A -- .; else git add -A -- . ':!docs/art'; fi
  git write-tree
  unset GIT_INDEX_FILE
  rm -rf "$dir"
}

# Plumbing ignores the user's diff settings (color, prefixes, external tools).
changes() {
  git diff-tree -r "$@" -- . ':!docs/art'
}

tree() {
  git rev-parse -q --verify "$1^{tree}" || { echo "snapshot: unknown id: $1" >&2; exit 2; }
}

case "${1:-}" in
  take) take ;;
  diff)
    [ $# -eq 3 ] || { echo "usage: snapshot.sh diff OLD NEW" >&2; exit 2; }
    old=$(tree "$2"); new=$(tree "$3")
    changes -p --binary "$old" "$new"
    ;;
  restore)
    [ $# -eq 2 ] || { echo "usage: snapshot.sh restore ID" >&2; exit 2; }
    want=$(tree "$2")
    current=$(take)
    if changes --quiet "$current" "$want"; then echo "snapshot: already at $want"; exit 0; fi
    patch=$(mktemp)
    changes -p --binary "$current" "$want" > "$patch"
    git apply --binary --whitespace=nowarn "$patch" || { echo "snapshot: patch kept in $patch" >&2; exit 1; }
    rm -f "$patch"
    after=$(take)
    if ! changes --quiet "$after" "$want"; then
      echo "snapshot: the files differ from $want after the restore (state before it: $current)" >&2
      exit 1
    fi
    echo "snapshot: restored $want (state before it: $current)"
    ;;
  *) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2 ;;
esac
