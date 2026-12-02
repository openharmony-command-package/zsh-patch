# Third-Party Notices

This repository contains patches, build and packaging scripts, runtime wrappers, documentation, and validation evidence for running **Zsh 5.9.2** and **Oh My Zsh** on OpenHarmony.

## Repository additions

- **Original adaptation scripts, patches, wrappers, and documentation**: Maintained under the MIT License ([LICENSE-MIT](LICENSE-MIT)).

## Bundled upstream components

- **Zsh (`5.9.2`)**: Upstream repository <https://github.com/zsh-users/zsh.git>, pinned at tag `zsh-5.9.2` (commit `ddee3e7a751a4f03d5a1041fd44bb7af7bc0cebb`) in [manifest.json](manifest.json). Licensed under the Zsh license (permissive MIT-style license; note that upstream `LICENCE` flags optional user-contributed shell functions licensed under the GNU GPL, which retain their headers and terms). Redistributed archives preserve `LICENSE-ZSH`.
- **Oh My Zsh (`ccf23f54eafa82d7d5b3d4d4a1307b992f80d70a`)**: Upstream repository <https://github.com/ohmyzsh/ohmyzsh.git>, pinned in [manifest.json](manifest.json). Licensed under the MIT License. Redistributed archives preserve `LICENSE-OHMYZSH`.
- **GNU ncurses (`6.5`)**: Pinned tarball `https://ftp.gnu.org/gnu/ncurses/ncurses-6.5.tar.gz` (`sha256: 136d91bc269a9a5785e5f9e980bc76ab57428f604ce3e5a5a90cebc767971cc6`). Statically linked as `libncursesw.a` / `libtinfow.a` and used to compile the bundled `share/terminfo` subset under the MIT/X11-style ncurses license.

## External build and validation tools (not redistributed)

- **OpenHarmony Native SDK (`26.0.0.105` / API 26)**: External cross-compilation SDK referenced via `OHOS_NDK_HOME` and pinned by `sdk.metadata_sha256` in [manifest.json](manifest.json). Not redistributed.
- **`binary-sign-tool` / `ocp-sign`**: OpenHarmony ELF64 self-signing tools used on-device (during standalone install or OCP Cellar install) and during emulator testing; not bundled inside `zsh` archives.

Local validation results do not imply endorsement by any upstream or third-party project listed above.
