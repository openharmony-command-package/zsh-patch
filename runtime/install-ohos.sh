#!/system/bin/sh
set -eu
prefix=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
signer=${BINARY_SIGN_TOOL:-binary-sign-tool}
chmod 755 "$prefix/libexec/zsh.bin" "$prefix/bin/zsh" "$prefix/bin/oh-my-zsh"
if command -v "$signer" >/dev/null 2>&1; then
    "$signer" sign -inFile "$prefix/libexec/zsh.bin" -outFile "$prefix/libexec/zsh.bin" -selfSign 1
fi
exec "$prefix/bin/zsh" "$@"
