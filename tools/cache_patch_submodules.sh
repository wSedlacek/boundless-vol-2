#!/bin/sh
# Install a repository-local post-checkout hook from an initialized checkout.
set -eu

if [ "${1-}" = --install ]; then
    if git config --get core.hooksPath >/dev/null; then
        echo "Custom core.hooksPath in use, leaving hooks alone." >&2
        exit 1
    fi
    hook=$(git rev-parse --git-path hooks/post-checkout)
    if [ -L "$hook" ] || { [ -e "$hook" ] && ! cmp -s "$0" "$hook"; }; then
        echo "Refusing to replace $hook" >&2
        exit 1
    fi
elif [ "${1-}" != 0000000000000000000000000000000000000000 ] || [ "${3-}" != 1 ] ||
     [ "$(git rev-parse --absolute-git-dir)" = "$(git rev-parse --path-format=absolute --git-common-dir)" ]; then
    exit 0
fi

root=$(git rev-parse --path-format=absolute --git-common-dir)/patch-cache
for module in bb2-definitive-edition bb2-ost-patch bb2-patch-collection; do
    path=patches/nds/upstream/$module
    pin=$(git rev-parse --verify -q ":$path") || continue
    cache=$root/$pin
    if [ "${1-}" = --install ]; then
        if [ ! -f "$path/.git" ] || [ "$(git -C "$path" rev-parse HEAD)" != "$pin" ]; then
            echo "Initialize $path at $pin first." >&2
            exit 1
        fi
        [ -d "$cache" ] || git init -q --bare -b main "$cache"
        git -C "$cache" -c fetch.unpackLimit=1 fetch --quiet --depth=1 --no-tags \
            "$PWD/$path" "$pin:refs/heads/main"
    elif [ -d "$cache" ] && [ ! -e "$path/.git" ]; then
        # Rewrite only this clone's transport so origin stays on GitHub.
        key=submodule.patches/upstream/$module
        [ "$(git config -f .gitmodules --get "$key.path")" = "$path" ] || continue
        url=$(git config --get "$key.url") || continue
        case "$url" in https://github.com/*) ;; *) continue ;; esac
        GIT_ALLOW_PROTOCOL=file git -c "url.$cache.insteadOf=$url" \
            submodule update --quiet --no-recommend-shallow --checkout -- "$path" ||
            echo "Could not seed $path, run git submodule update --init --depth 1." >&2
    fi
done

if [ "${1-}" = --install ] && [ ! -e "$hook" ]; then
    mkdir -p "$(dirname "$hook")"
    install -m 755 "$0" "$hook"
fi
