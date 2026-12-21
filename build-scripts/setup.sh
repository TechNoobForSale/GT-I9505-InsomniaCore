#!/bin/bash
set -eu
root="${S4_HOME:-$HOME/s4}"
mkdir -p "$root"
fetch() {
    local dest="$root/$1" repo=$2 sha=$3
    if test -e "$dest"; then echo "$dest already exists. Choose a new S4_HOME." >&2; exit 1; fi
    git init --bare -q "$dest.git"
    mkdir "$dest"
    git -C "$dest.git" fetch --depth 1 "https://github.com/$repo.git" "$sha"
    test "$(git -C "$dest.git" rev-parse FETCH_HEAD)" = "$sha"
    git -C "$dest.git" -c core.autocrlf=false archive FETCH_HEAD | tar -xf - -C "$dest"

}
set -o pipefail
fetch src JDCTeam/platform_kernel_samsung_jf 621f0149bd7277fe4ddc68bb2d13befc18589cc8
fetch tc B--B/Custom_Toolchains 01c1642341d3825eb0e3f50036e795353bf2bd48
