# 验证报告

[English](VALIDATION.md) | 简体中文

## 固定基线信息

- **Zsh**：`5.9.2`（标签 `zsh-5.9.2`，提交 `ddee3e7a751a4f03d5a1041fd44bb7af7bc0cebb`）
- **Oh My Zsh**：提交 `ccf23f54eafa82d7d5b3d4d4a1307b992f80d70a`
- **ncurses**：`6.5`（`136d91bc269a9a5785e5f9e980bc76ab57428f604ce3e5a5a90cebc767971cc6`）
- **补丁文件**：[patches/zsh-ohos-5.9.2.patch](../patches/zsh-ohos-5.9.2.patch)（`sha256: ecaf267563eca154885ec337b9b1e0127005f7117a12076aa1dc0fea0ef44ddc`）
- **OpenHarmony Native SDK**：`26.0.0.105` / API 26（`metadata_sha256: 3dbc4a06ffd3b1be6b45c3c346a7900ca42f8a81a5b0454dc7f5cc1e5a9509a8`）

## 验证矩阵

| 目标架构 | 干净补丁重放 | 静态 ELF 与归档校验 | 独立包模拟器实测（`127.0.0.1:5555`，API 26） | OCP Cellar 端到端测试（`core/zsh`） |
| --- | --- | --- | --- | --- |
| `arm64`（`arm64-v8a`） | [通过](test-results/patch-application.json) | [通过](test-results/verification.json) | [通过](test-results/arm64-emulator.json)（[日志](test-results/arm64-emulator.log)） | 通过 |
| `armv7a`（`armeabi-v7a`） | [通过](test-results/patch-application.json) | [通过](test-results/verification.json) | 未上机执行（仅验证 ELF 与归档） | Bottle 已构建校验（未上机执行） |
| `x86_64`（`x86_64`） | [通过](test-results/patch-application.json) | [通过](test-results/verification.json) | 未上机执行（仅验证 ELF 与归档） | Bottle 已构建校验（未上机执行） |

## 产物校验值

详见 [verification.json](test-results/verification.json)：

| 架构 | `libexec/zsh.bin` SHA-256 | 发布归档 SHA-256 |
| --- | --- | --- |
| `arm64` | `f7ac21a7d022118d220a5e2c594ab8c17fe37fad106c7b974b95dfaca2d79b83` | `e4d51954cb8c90fa5dc53234d9c68ad82893e23fc34d16e615086d76ff0f67cb` |
| `armv7a` | `a7687df5bf67728a68e79b9b8f32bb605961c922c740c54c55448bf2b3d8f35f` | `a3993ebf041e930fae64dc8071c76fbc2eb6e4f77c524884a81f4e893a8a9a94` |
| `x86_64` | `3895f583d650216b212a5c773fb3792c698ff544e91914c8a2c538651fffb986` | `2ac1214f0fb764a83169d0cfbcf5080f6925a036599a7e3d00c400e572b689c5` |

## 运行覆盖与真机边界说明

- **DevEco ARM64 API 26 模拟器（`127.0.0.1:5555`）**：
  - **独立包验证（`arm64-emulator.log`）**：在不可写 `HOME=/root` 下验证了 `zsh 5.9.2`、heredoc / herestring（依赖 `TMPPREFIX` 适配）、静态内置模块（`zsh/regex`、`zsh/datetime`、`zsh/stat`、`zsh/files`、`zsh/zpty`、`zsh/system`、`zsh/mathfunc`、`zsh/nearcolor`）、无报错交互式加载 Oh My Zsh（`robbyrussell` 主题、`_omz_git_prompt_info`、`compinit`）、提示符渲染（`➜ /`）、`$ZSH_COMPDUMP` 与 `oh-my-zsh {status,themes,plugins,init}`。
  - **OCP Cellar 端到端验证（`core/zsh`）**：验证了 `ocp tap add`、`ocp update`、`ocp install core/zsh`、`ocp-sign --check`、仅靠 `eval "$(ocp shellenv)"` 在精简环境零手动变量运行与干净 `ocp uninstall core/zsh`。（模拟器 `hdc shell` 禁止打开 `/dev/ptmx`，因此提示符渲染通过交互式 `zsh -ic` 完成，未通过 `zpty`。）
- **商用 2in1 真机（`3QC0124B25000500`、`HAD-W32`、HarmonyOS `7.0.0.130` / API 26）**：
  - 真机 `hdc shell` 运行在 `u:r:sh:s0` 域下，内核拦截 `/data/local/tmp` 中自签名 ELF64 文件的执行（`Permission denied`，`rc=126`）。本次未在 `HAD-W32` 真机直接执行该二进制；商用设备运行需处于已授权的 OCP 或终端宿主应用运行域中。
