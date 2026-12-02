# Build and Package Zsh + Oh My Zsh for OpenHarmony

English | [简体中文](BUILD.zh-CN.md) | [Usage](../README.md)

## Prerequisites

- **OpenHarmony Native SDK (`26.0.0.105` / API 26)**: Verified against `sdk.metadata_sha256` (`3dbc4a06ffd3b1be6b45c3c346a7900ca42f8a81a5b0454dc7f5cc1e5a9509a8`) in [manifest.json](../manifest.json). Set `OHOS_NDK_HOME` if DevEco Studio is installed outside `/Applications/DevEco-Studio.app/Contents/sdk/default/openharmony/native`.
- **Host LLVM & POSIX build tools**: LLVM (`llvm-ar`, `llvm-ranlib`, `llvm-readelf`, defaulting to `/opt/homebrew/opt/llvm`), Python 3.11+, Git, `make`, `autoconf`, and standard `/usr/bin/diff`.
- **Network access**: Needed on the first run to clone `zsh` / `ohmyzsh` and download `ncurses-6.5.tar.gz`.

## Build and packaging steps

```sh
python3 scripts/manage.py prepare
python3 scripts/manage.py build --arch all
python3 scripts/manage.py package --arch all
```

To refresh only the ABI-keyed directories consumed by sibling `ocp-repo` (`../zsh-patch/.work/ocp-stage/{arm64-v8a,armeabi-v7a,x86_64}`):

```sh
python3 scripts/manage.py stage-ocp --arch all
```

Note that `package` also populates `.work/ocp-stage/<abi>` automatically after dereferencing all Oh My Zsh symlinks into regular files and verifying zero symlinks remain.

## Cross-compilation design notes

- **Standard host `PATH` before DevEco toolchains**: DevEco Studio ships a `toolchains/diff` executable that exits `0` when comparing against a missing file, breaking Autotools `config.status` header generation (`../config.h`). `scripts/manage.py` prepends `/opt/homebrew/bin:/usr/bin:/bin` via `clean_host_path()` so `/usr/bin/diff` is used.
- **Autotools host triples**: `config.sub` in Zsh `5.9.2` and `ncurses 6.5` does not accept `*-linux-ohos`, so `--host=` uses `aarch64-unknown-linux-musl`, `armv7a-unknown-linux-musleabi`, and `x86_64-unknown-linux-musl`, while `CC` points to `scripts/cc-<arch>` targeting `*-linux-ohos` with `ld.lld` and `--sysroot` from the OpenHarmony SDK.
- **32-bit `armv7a` `wait3` workaround**: OpenHarmony's 32-bit `arm-linux-ohos/libc.so` lacks `__wait3_time64`. Passing `ac_cv_func_wait3=no` for `armv7a` cleanly switches Zsh to `waitpid()`.
- **Static modules & `ncursesw`**: Zsh is built with `--disable-dynamic` and static `libncursesw.a` / `libtinfow.a`. `enable_static_modules()` rewrites `config.modules` to statically compile 20 essential modules (`zsh/regex` with `load=yes`, `zsh/datetime`, `zsh/stat`, `zsh/files`, `zsh/zpty`, `zsh/system`, `zsh/mathfunc`, `zsh/nearcolor`, `zsh/curses`, `zsh/zselect`, etc.).
- **Zero symlinks in packages**: Upstream `ohmyzsh` contains symlinks; `copy_tree_no_symlinks()` materializes them as regular files before packaging so OCP Bottle unpacking stays portable across OpenHarmony filesystems.

## Verification commands

```sh
python3 scripts/manage.py check
python3 scripts/check-patch.py
python3 scripts/test-device.py --target 127.0.0.1:5555 --arch arm64
python3 scripts/verify-release.py --require-tests
```
