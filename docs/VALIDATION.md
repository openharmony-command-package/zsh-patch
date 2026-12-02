# Validation Report

English | [简体中文](VALIDATION.zh-CN.md)

## Pinned baseline

- **Zsh**: `5.9.2` (tag `zsh-5.9.2`, commit `ddee3e7a751a4f03d5a1041fd44bb7af7bc0cebb`)
- **Oh My Zsh**: commit `ccf23f54eafa82d7d5b3d4d4a1307b992f80d70a`
- **ncurses**: `6.5` (`136d91bc269a9a5785e5f9e980bc76ab57428f604ce3e5a5a90cebc767971cc6`)
- **Patch**: [patches/zsh-ohos-5.9.2.patch](../patches/zsh-ohos-5.9.2.patch) (`sha256: ecaf267563eca154885ec337b9b1e0127005f7117a12076aa1dc0fea0ef44ddc`)
- **OpenHarmony Native SDK**: `26.0.0.105` / API 26 (`metadata_sha256: 3dbc4a06ffd3b1be6b45c3c346a7900ca42f8a81a5b0454dc7f5cc1e5a9509a8`)

## Verification matrix

| Architecture | Patch replay & source check | Static `llvm-readelf` & archive verification | Standalone emulator test (`127.0.0.1:5555`, API 26) | OCP Cellar e2e test (`core/zsh`, `127.0.0.1:5555`) |
| --- | --- | --- | --- | --- |
| `arm64` (`arm64-v8a`) | [Passed](test-results/patch-application.json) | [Passed](test-results/verification.json) | [Passed](test-results/arm64-emulator.json) ([log](test-results/arm64-emulator.log)) | Passed |
| `armv7a` (`armeabi-v7a`) | [Passed](test-results/patch-application.json) | [Passed](test-results/verification.json) | Not run on device (binary/archive verified) | Bottle built & verified (not executed on device) |
| `x86_64` (`x86_64`) | [Passed](test-results/patch-application.json) | [Passed](test-results/verification.json) | Not run on device (binary/archive verified) | Bottle built & verified (not executed on device) |

## Verified artifact checksums

Recorded in [verification.json](test-results/verification.json):

| Arch | `libexec/zsh.bin` SHA-256 | Release Archive SHA-256 |
| --- | --- | --- |
| `arm64` | `f7ac21a7d022118d220a5e2c594ab8c17fe37fad106c7b974b95dfaca2d79b83` | `e4d51954cb8c90fa5dc53234d9c68ad82893e23fc34d16e615086d76ff0f67cb` |
| `armv7a` | `a7687df5bf67728a68e79b9b8f32bb605961c922c740c54c55448bf2b3d8f35f` | `a3993ebf041e930fae64dc8071c76fbc2eb6e4f77c524884a81f4e893a8a9a94` |
| `x86_64` | `3895f583d650216b212a5c773fb3792c698ff544e91914c8a2c538651fffb986` | `2ac1214f0fb764a83169d0cfbcf5080f6925a036599a7e3d00c400e572b689c5` |

## Runtime scope and device boundaries

- **DevEco ARM64 API 26 Emulator (`127.0.0.1:5555`)**:
  - **Standalone archive (`arm64-emulator.log`)**: Tested `zsh 5.9.2`, heredoc/herestring temp-file creation under unwritable `HOME=/root`, static built-in modules (`zsh/regex`, `zsh/datetime`, `zsh/stat`, `zsh/files`, `zsh/zpty`, `zsh/system`, `zsh/mathfunc`, `zsh/nearcolor`), interactive `zsh -ic` loading bundled Oh My Zsh (`robbyrussell` theme, `_omz_git_prompt_info`, `compinit`) with zero stderr, rendered prompt (`➜ /`), `$ZSH_COMPDUMP`, and `oh-my-zsh {status,themes,plugins,init}`.
  - **OCP Cellar e2e (`core/zsh`)**: Verified `ocp tap add`, `ocp update`, `ocp install core/zsh`, automatic `ocp-sign` `.codesign` injection (`ocp-sign --check`), `eval "$(ocp shellenv)"` command resolution without manual environment variables, zero-stderr interactive Oh My Zsh execution, and clean `ocp uninstall core/zsh`. Note `/dev/ptmx` inside emulator `hdc shell` denies PTY open (`zpty`), so prompt expansion is exercised via interactive `zsh -ic` subshells.
- **Commercial 2in1 real device (`3QC0124B25000500`, `HAD-W32`, HarmonyOS `7.0.0.130` / API 26)**:
  - `hdc shell` runs in `u:r:sh:s0` and blocks executing self-signed ELF64 binaries in `/data/local/tmp` (`Permission denied`, `rc=126`). No `zsh` binaries were executed on `HAD-W32`; commercial-device usage relies on running inside an authorized OCP or terminal host application domain.
