# Contributing

English | [简体中文](CONTRIBUTING.zh-CN.md)

Usage instructions are documented in [README.md](README.md). Source preparation, cross-compilation, OCP staging, and validation are documented in [docs/BUILD.md](docs/BUILD.md).

## Repository layout

| Path | Contents |
| --- | --- |
| `manifest.json` | Pinned upstream Zsh tag/commit, Oh My Zsh commit, `ncurses 6.5` tarball hash, and OHOS SDK pins |
| `patches/` | Reusable `zsh-ohos-5.9.2.patch` and `zsh-ohos-5.9.2.patch.sha256` |
| `runtime/` | Relocatable `/system/bin/sh` wrappers (`zsh`, `oh-my-zsh`, `install-ohos.sh`) and starter `ZDOTDIR` files |
| `scripts/` | `ohos-cc.py`, `cc-*` wrappers, `manage.py`, `check-patch.py`, `test-device.py`, `verify-release.py` |
| `docs/` | Build and validation guides alongside machine-readable reports under `docs/test-results/` |
| `.work/`, `dist/`, `artifacts/` | Local downloads, builds, OCP stages, and release tarballs; ignored by Git |

## Updating the patch

1. Run `python3 scripts/manage.py prepare` to verify clean upstream checkouts and apply [patches/zsh-ohos-5.9.2.patch](patches/zsh-ohos-5.9.2.patch).
2. Make changes in `.work/upstream/zsh/`.
3. Export the diff and refresh its SHA-256 sidecar:
   ```sh
   git -C .work/upstream/zsh diff --binary > patches/zsh-ohos-5.9.2.patch
   (cd patches && shasum -a 256 zsh-ohos-5.9.2.patch > zsh-ohos-5.9.2.patch.sha256)
   ```
   Update [manifest.json](manifest.json) if upstream commits, dependencies, or SDK pins change.
4. Verify clean replay, rebuild all architectures, repackage, re-run emulator validation, and re-verify:
   ```sh
   python3 scripts/check-patch.py
   python3 scripts/manage.py build --arch all
   python3 scripts/manage.py package --arch all
   python3 scripts/test-device.py --target 127.0.0.1:5555 --arch arm64
   python3 scripts/verify-release.py --require-tests
   ```

## Integrity rules

- Do not commit `.work/`, `dist/`, or `artifacts/`.
- Preserve zero symlinks across packaged trees (`verify-release.py` rejects both symlinks and hardlinks so OCP HNP/Bottle assembly remains portable).
- Keep English and Simplified Chinese documentation synchronized when behavior or pinned hashes change.
