# 贡献与维护说明

[English](CONTRIBUTING.md) | 简体中文

使用说明见 [README.zh-CN.md](README.zh-CN.md)，源码准备、交叉编译、OCP 暂存与验证流程见 [构建指南](docs/BUILD.zh-CN.md)。

## 仓库目录结构

| 路径 | 内容 |
| --- | --- |
| `manifest.json` | 固定的上游 Zsh 标签/提交、Oh My Zsh 提交、`ncurses 6.5` 压缩包校验值与 OHOS SDK 校验值 |
| `patches/` | 可重放补丁 `zsh-ohos-5.9.2.patch` 及其 `.sha256` 校验文件 |
| `runtime/` | `/system/bin/sh` 包装入口（`zsh`、`oh-my-zsh`、`install-ohos.sh`）与默认 starter `ZDOTDIR` 配置 |
| `scripts/` | `ohos-cc.py`、`cc-*` 包装器、`manage.py`、`check-patch.py`、`test-device.py`、`verify-release.py` |
| `docs/` | 中英文构建/验证文档以及 `docs/test-results/` 下的机器可读报告 |
| `.work/`、`dist/`、`artifacts/` | 本地源码下载、构建缓存、OCP 暂存目录与归档产物，已由 Git 忽略 |

## 更新补丁流程

1. 运行 `python3 scripts/manage.py prepare` 验证上游检出并应用 [patches/zsh-ohos-5.9.2.patch](patches/zsh-ohos-5.9.2.patch)。
2. 在 `.work/upstream/zsh/` 中修改代码。
3. 重新生成补丁与 SHA-256 校验文件：
   ```sh
   git -C .work/upstream/zsh diff --binary > patches/zsh-ohos-5.9.2.patch
   (cd patches && shasum -a 256 zsh-ohos-5.9.2.patch > zsh-ohos-5.9.2.patch.sha256)
   ```
   若上游提交、依赖版本或 SDK 发生变化，需同步更新 [manifest.json](manifest.json)。
4. 执行干净重放检查、全架构重编、打包、模拟器测试与校验：
   ```sh
   python3 scripts/check-patch.py
   python3 scripts/manage.py build --arch all
   python3 scripts/manage.py package --arch all
   python3 scripts/test-device.py --target 127.0.0.1:5555 --arch arm64
   python3 scripts/verify-release.py --require-tests
   ```

## 规范要求

- 严禁将 `.work/`、`dist/`、`artifacts/` 提交到 Git。
- 保持打包目录与归档中零符号链接、零硬链接（`verify-release.py` 会直接报错拦截，以确保 OCP HNP / Bottle 打包兼容性）。
- 若修改构建行为、补丁或验证结果，请同步更新中英文文档。
