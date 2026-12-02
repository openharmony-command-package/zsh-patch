# Zsh & Oh My Zsh OHOS Patch

English | [简体中文](README.zh-CN.md)

Reusable patches, build scripts, self-contained wrappers, and validation evidence for running **Zsh 5.9.2** with bundled **Oh My Zsh** out of the box on OpenHarmony (`arm64`, `armv7a`, and `x86_64`). Upstream commits, `ncurses 6.5` dependency checksum, and OpenHarmony SDK pins are recorded in [manifest.json](manifest.json).

## What this repository adds

- **Command lookup on restricted OHOS mounts (`Src/exec.c`, `Src/hashtable.c`)**: Treats `access(path, X_OK) == 0` commands whose `stat()` returns `EACCES` on restricted OpenHarmony mounts as executable candidates in `iscom()` and `hashdir()`.
- **Empty/missing `passwd` fallback (`Src/init.c`)**: Falls back cleanly to `$HOME` or `/data/local/tmp` for `HOME`, and `"ohos"` for `USERNAME`, when `getpwuid()` returns empty or missing `pw_dir` / `pw_name`.
- **Relocatable `TMPPREFIX` (`Src/params.c`)**: Sets `TMPPREFIX` from `$TMPDIR/zsh`, `/tmp/zsh` (if writable), or `/data/local/tmp/zsh` so heredocs and herestrings (`<<`, `<<<`) work when `/tmp` is absent or read-only.
- **Static `ncursesw` + 20 built-in Zsh modules**: Cross-compiled against static `ncursesw 6.5` with `zsh/regex` (`load=yes`), `zsh/datetime`, `zsh/stat`, `zsh/files`, `zsh/zpty`, `zsh/system`, `zsh/mathfunc`, `zsh/nearcolor`, `zsh/curses`, `zsh/zselect`, and related modules statically linked (`--disable-dynamic`) and zero symlinks in release tarballs.
- **Zero-config Oh My Zsh runtime (`runtime/zsh`, `runtime/oh-my-zsh`)**: Relocatable `/system/bin/sh` entry wrappers (using `readlink -f`) automatically configure writable `HOME`, `TMPDIR`, `TERMINFO`, `TERM`, `FPATH`, starter `ZDOTDIR`, `ZSH`, `ZSH_CACHE_DIR`, and `ZSH_COMPDUMP`. Run `oh-my-zsh init` to copy starter `.zshenv`/`.zshrc` files into writable `$HOME`.

| Target | Toolchain triple | OCP ABI | OHOS dynamic linker |
| --- | --- | --- | --- |
| `arm64` | `aarch64-linux-ohos` | `arm64-v8a` | `/lib/ld-musl-aarch64.so.1` |
| `armv7a` | `arm-linux-ohos` | `armeabi-v7a` | `/lib/ld-musl-arm.so.1` |
| `x86_64` | `x86_64-linux-ohos` | `x86_64` | `/lib/ld-musl-x86_64.so.1` |

The patch ([patches/zsh-ohos-5.9.2.patch](patches/zsh-ohos-5.9.2.patch)) applies cleanly to Zsh tag `zsh-5.9.2` (`ddee3e7a751a4f03d5a1041fd44bb7af7bc0cebb`). Generated `.work/` and `dist/` outputs are excluded from Git.

## Quick start on OpenHarmony

### With OCP

```sh
eval "$(/data/service/hnp/bin/ocp shellenv)"
ocp install core/zsh
zsh
```

`oh-my-zsh` helper commands work immediately as well:

```sh
oh-my-zsh status
oh-my-zsh themes
oh-my-zsh plugins
oh-my-zsh init
```

### Standalone archive

Extract `zsh-5.9.2-openharmony-<arch>.tar.gz` and run `install-ohos.sh` (which self-signs `libexec/zsh.bin` if `BINARY_SIGN_TOOL` / `binary-sign-tool` is available in `PATH` and launches `bin/zsh`):

```sh
sh zsh-5.9.2-openharmony-arm64/install-ohos.sh -i
```

## Build, documentation, and provenance

- **Build & packaging guide**: [docs/BUILD.md](docs/BUILD.md)
- **Validation report**: [docs/VALIDATION.md](docs/VALIDATION.md) and [docs/test-results/verification.json](docs/test-results/verification.json)
- **Contributing**: [CONTRIBUTING.md](CONTRIBUTING.md)
- **Third-party notices**: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)
