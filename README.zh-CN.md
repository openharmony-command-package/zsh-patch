# Zsh & Oh My Zsh OpenHarmony 适配仓库

[English](README.md) | 简体中文

用于将 **Zsh 5.9.2** 与内置 **Oh My Zsh** 开箱即用移植到 OpenHarmony（`arm64`、`armv7a`、`x86_64`）的补丁、跨平台构建脚本、自适应包装入口与验证证据仓库。上游 Zsh 提交、Oh My Zsh 提交、`ncurses 6.5` 校验值及 OpenHarmony SDK 基线均固定在 [manifest.json](manifest.json)。

## 适配内容概览

- **受限挂载点命令探测（`Src/exec.c`、`Src/hashtable.c`）**：在 OpenHarmony 受限目录上允许 `access(path, X_OK) == 0` 但 `stat()` 返回 `EACCES` 的可执行文件通过 `iscom()` 与 `hashdir()` 检查。
- **空 `passwd` 条目回退（`Src/init.c`）**：当 `getpwuid()` 返回空的 `pw_dir` / `pw_name` 时，自动回退到环境变量 `$HOME` 或 `/data/local/tmp`，用户名回退为 `"ohos"`。
- **可重定位 `TMPPREFIX`（`Src/params.c`）**：按 `$TMPDIR/zsh` -> 可写 `/tmp/zsh` -> `/data/local/tmp/zsh` 顺序初始化临时文件前缀，确保无 `/tmp` 环境下 heredoc（`<<`）和 herestring（`<<<`）正常可用。
- **静态链接 `ncursesw` 与 20 个内建模块**：静态链接 `ncursesw 6.5`（含 `tic`/精简 `terminfo`），以 `--disable-dynamic` 静态编入 `zsh/regex`（自动加载 `load=yes`）、`zsh/datetime`、`zsh/stat`、`zsh/files`、`zsh/zpty`、`zsh/system`、`zsh/mathfunc`、`zsh/nearcolor`、`zsh/curses`、`zsh/zselect` 等 20 个模块，并保证发布归档内不含任何符号链接。
- **开箱即用包装脚本（`runtime/zsh`、`runtime/oh-my-zsh`）**：基于 `/system/bin/sh` 与 `readlink -f` 自动定位前缀，零配置注入可写 `HOME`、`TMPDIR`、`TERMINFO`、`TERM`、`FPATH`、默认 starter `ZDOTDIR`、`ZSH`、`ZSH_CACHE_DIR` 与 `ZSH_COMPDUMP`；运行 `oh-my-zsh init` 可将模板 `.zshenv`/`.zshrc` 复制到用户可写 `$HOME`。

| 目标架构 | 编译器三元组 | OCP ABI | OpenHarmony 动态链接器 |
| --- | --- | --- | --- |
| `arm64` | `aarch64-linux-ohos` | `arm64-v8a` | `/lib/ld-musl-aarch64.so.1` |
| `armv7a` | `arm-linux-ohos` | `armeabi-v7a` | `/lib/ld-musl-arm.so.1` |
| `x86_64` | `x86_64-linux-ohos` | `x86_64` | `/lib/ld-musl-x86_64.so.1` |

补丁 [patches/zsh-ohos-5.9.2.patch](patches/zsh-ohos-5.9.2.patch) 干净应用于上游标签 `zsh-5.9.2`（`ddee3e7a751a4f03d5a1041fd44bb7af7bc0cebb`）。本地构建缓存 `.work/` 与输出包 `dist/` 由 `.gitignore` 忽略。

## 在 OpenHarmony 上快速使用

### 通过 OCP 安装

```sh
eval "$(/data/service/hnp/bin/ocp shellenv)"
ocp install core/zsh
zsh
```

内置 `oh-my-zsh` 辅助命令可直接运行：

```sh
oh-my-zsh status
oh-my-zsh themes
oh-my-zsh plugins
oh-my-zsh init
```

### 独立解压运行

解压 `zsh-5.9.2-openharmony-<arch>.tar.gz` 后，通过 `install-ohos.sh`（如环境中有 `BINARY_SIGN_TOOL` 或 `binary-sign-tool` 会自动自签名 `libexec/zsh.bin`）启动：

```sh
sh zsh-5.9.2-openharmony-arm64/install-ohos.sh -i
```

## 构建、验证与说明文档

- **构建与打包指南**：[docs/BUILD.zh-CN.md](docs/BUILD.zh-CN.md)
- **验证报告**：[docs/VALIDATION.zh-CN.md](docs/VALIDATION.zh-CN.md) 及 [docs/test-results/verification.json](docs/test-results/verification.json)
- **维护与贡献**：[CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md)
- **第三方许可说明**：[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)
