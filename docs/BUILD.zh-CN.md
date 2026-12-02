# OpenHarmony 版 Zsh + Oh My Zsh 构建与打包指南

[English](BUILD.md) | 简体中文 | [使用说明](../README.zh-CN.md)

## 环境准备

- **OpenHarmony Native SDK（`26.0.0.105` / API 26）**：按 [manifest.json](../manifest.json) 中 `sdk.metadata_sha256`（`3dbc4a06ffd3b1be6b45c3c346a7900ca42f8a81a5b0454dc7f5cc1e5a9509a8`）校验；如非默认 DevEco 安装路径，可通过 `OHOS_NDK_HOME` 指定。
- **宿主机 LLVM 与 POSIX 构建工具**：Homebrew LLVM（`llvm-ar`、`llvm-ranlib`、`llvm-readelf`，默认 `/opt/homebrew/opt/llvm`）、Python 3.11+、Git、`make`、`autoconf` 与系统 `/usr/bin/diff`。
- **网络访问**：首次 `prepare` 与 `build` 需拉取上游 `zsh` / `ohmyzsh` 与 `ncurses-6.5.tar.gz`。

## 构建与打包步骤

```sh
python3 scripts/manage.py prepare
python3 scripts/manage.py build --arch all
python3 scripts/manage.py package --arch all
```

若仅需刷新供同级 `ocp-repo` 组装配方使用的 ABI 暂存目录（`.work/ocp-stage/{arm64-v8a,armeabi-v7a,x86_64}`）：

```sh
python3 scripts/manage.py stage-ocp --arch all
```

`package` 阶段会自动调用 `copy_tree_no_symlinks()` 将 Oh My Zsh 中的符号链接解引用为普通文件，并写入 `dist/zsh-5.9.2-openharmony-<arch>.tar.gz` 及其 `.sha256`。

## 交叉编译关键实现说明

- **规避 DevEco `toolchains/diff` 陷阱**：DevEco `toolchains/diff` 在对比不存在文件时仍返回退出码 `0`，导致 Autotools `config.status` 跳过生成 `../config.h`。`scripts/manage.py` 通过 `clean_host_path()` 将 `/opt/homebrew/bin:/usr/bin:/bin` 置于 `PATH` 最前，确保使用宿主机 `/usr/bin/diff`。
- **Autotools `--host` 映射**：Zsh `5.9.2` 与 `ncurses 6.5` 的 `config.sub` 不识别 `*-linux-ohos`，构建时 `--host=` 传入 `aarch64-unknown-linux-musl`、`armv7a-unknown-linux-musleabi` 和 `x86_64-unknown-linux-musl`，实际 `CC` 为指向 OpenHarmony `*-linux-ohos` 目标、使用 SDK `ld.lld` 与 `--sysroot` 的 `scripts/cc-<arch>`。
- **32 位 `armv7a` `wait3` 兼容**：OpenHarmony `arm-linux-ohos/libc.so` 缺失 `__wait3_time64` 符号，`armv7a` 配置传入 `ac_cv_func_wait3=no` 使 Zsh 改用 `waitpid()`。
- **静态模块与 `ncursesw`**：禁用动态加载（`--disable-dynamic`）并静态链接 `libncursesw.a` / `libtinfow.a`；`enable_static_modules()` 自动重写 `config.modules`，静态编入 20 个核心模块并将 `zsh/regex` 设为 `load=yes`。
- **全包零符号链接**：确保 `tar` 归档与 OCP Cellar 中不存在任何符号链接或硬链接。

## 校验与测试命令

```sh
python3 scripts/manage.py check
python3 scripts/check-patch.py
python3 scripts/test-device.py --target 127.0.0.1:5555 --arch arm64
python3 scripts/verify-release.py --require-tests
```
