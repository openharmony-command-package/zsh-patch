#!/usr/bin/env python3
"""Deploy and run end-to-end validation of packaged zsh + Oh My Zsh on an OHOS target."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import manage


def selfsign_local(binary_path):
    """Self-sign an ELF64 binary on host using OHOS SDK binary-sign-tool or selfsign.py."""
    sdk = manage.sdk_root()
    jar = sdk.parent / "toolchains/lib/binary-sign-tool.jar"
    if not jar.is_file():
        jar = Path(
            "/Applications/DevEco-Studio.app/Contents/sdk/default/openharmony/toolchains/lib/binary-sign-tool.jar"
        )
    if jar.is_file() and shutil.which("java"):
        subprocess.run(
            [
                "java",
                "-jar",
                str(jar),
                "sign",
                "-inFile",
                str(binary_path),
                "-outFile",
                str(binary_path),
                "-selfSign",
                "1",
            ],
            check=True,
        )
        return "binary-sign-tool.jar"
    selfsign_py = Path(
        os.environ.get("OCP_SELFSIGN_PY", str(manage.ROOT.parent / "ocp/scripts/selfsign.py"))
    )
    if selfsign_py.is_file():
        subprocess.run(["python3", str(selfsign_py), "--force", str(binary_path)], check=True)
        return "selfsign.py"
    raise SystemExit("No OHOS ELF self-signing tool found")


def hdc(target, *args, check=True):
    """Run hdc against target and return CompletedProcess."""
    return subprocess.run(
        ["hdc", "-t", target, *args],
        text=True,
        capture_output=True,
        check=check,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--target", default="127.0.0.1:5555")
    p.add_argument("--arch", default="arm64")
    p.add_argument("--device-dir", default="/data/local/tmp/ocp-zsh-test")
    args = p.parse_args()

    name = f"zsh-{manage.VERSION}-openharmony-{args.arch}"
    product_dir = manage.ROOT / ".work/products" / name
    archive = manage.ROOT / "dist" / f"{name}.tar.gz"
    binary = product_dir / "libexec/zsh.bin"
    if not archive.is_file() or not binary.is_file():
        raise SystemExit(f"Missing packaged output for {args.arch}")

    device_root = args.device_dir
    remote_tar = f"/data/local/tmp/{name}-test.tar.gz"

    with tempfile.TemporaryDirectory(prefix="zsh-devtest-", dir=manage.ROOT / ".work") as tmp:
        tmp_path = Path(tmp)
        staged = tmp_path / name
        shutil.copytree(product_dir, staged)
        signer_used = selfsign_local(staged / "libexec/zsh.bin")
        signed_tar = tmp_path / f"{name}.tar.gz"
        subprocess.run(
            ["tar", "-czf", str(signed_tar), "-C", str(tmp_path), name],
            check=True,
        )

        hdc(args.target, "shell", f"rm -rf {device_root} {remote_tar}")
        hdc(args.target, "file", "send", str(signed_tar), remote_tar)

        test_script = f"""
set -eu
rm -rf {device_root}
mkdir -p {device_root}
tar -xzf {remote_tar} -C {device_root}
P="{device_root}/{name}"
export OCP_STATE_DIR="{device_root}/state"
export HOME=/root

echo "=== 1. version ==="
"$P/bin/zsh" --version

echo "=== 2. heredoc and herestring (TMPPREFIX on OHOS) ==="
"$P/bin/zsh" -f -c 'v=$(cat <<EOF
HEREDOC_OK
EOF
); hs=$(cat <<< "HERESTRING_OK"); print -r -- "$v $hs HOME=$HOME"'

echo "=== 3. static modules ==="
"$P/bin/zsh" -f -c '
zmodload zsh/regex zsh/datetime zsh/stat zsh/terminfo zsh/files zsh/parameter zsh/zle zsh/complete zsh/complist zsh/computil zsh/zutil zsh/zpty
[[ "ohos-arm64" =~ "^ohos-[a-z0-9]+$" ]] || exit 11
zstat -H st "$0" >/dev/null || true
print -r -- "MODS_OK"
' "$P/libexec/zsh.bin"

echo "=== 4. oh-my-zsh interactive load under unwritable HOME=/root ==="
errfile="{device_root}/omz.err"
out=$("$P/bin/zsh" -ic '
print -r -- "OMZ_ACTIVE=$ZSH THEME=$ZSH_THEME"
whence -w _omz_git_prompt_info
whence -w compinit
' 2>"$errfile")
echo "$out"
if [ -s "$errfile" ]; then
    echo "OMZ_STDERR_NONEMPTY:" >&2
    cat "$errfile" >&2
    exit 12
fi

echo "=== 5. interactive prompt rendering & compdump ==="
"$P/bin/zsh" -ic '
rendered=$(print -rP -- "$PROMPT")
print -r -- "PROMPT_RENDERED=$rendered"
test -n "$rendered" || exit 13
test -f "$ZSH_COMPDUMP" || exit 14
print -r -- "INTERACTIVE_PROMPT_OK"
'

echo "=== 6. oh-my-zsh CLI helpers ==="
"$P/bin/oh-my-zsh" status
"$P/bin/oh-my-zsh" themes | grep -q "^robbyrussell$"
"$P/bin/oh-my-zsh" plugins | grep -q "^git$"
mkdir -p "{device_root}/custom-home"
HOME="{device_root}/custom-home" "$P/bin/oh-my-zsh" init
test -f "{device_root}/custom-home/.zshrc"
test -f "{device_root}/custom-home/.zshenv"
echo "ALL_ZSH_TESTS_PASSED"
"""
        try:
            res = hdc(args.target, "shell", test_script, check=False)
            log_text = (
                f"# target: {args.target}\n"
                f"# signer: {signer_used}\n"
                f"# exit_code: {res.returncode}\n"
                f"--- STDOUT ---\n{res.stdout}\n"
                f"--- STDERR ---\n{res.stderr}\n"
            )
            log_path = manage.ROOT / f"docs/test-results/{args.arch}-emulator.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(log_text)
            if res.returncode != 0 or "ALL_ZSH_TESTS_PASSED" not in res.stdout:
                print(log_text)
                raise SystemExit(
                    f"Device tests failed (rc={res.returncode}, sentinel_present={'ALL_ZSH_TESTS_PASSED' in res.stdout})"
                )

            sysinfo = hdc(args.target, "shell", "uname -a; param get const.product.model; param get const.ohos.apiversion").stdout.strip()
            report = dict(
                status="passed",
                target=args.target,
                arch=args.arch,
                device_info=sysinfo.splitlines(),
                signer=signer_used,
                upstream=manage.LOCK["upstream"],
                oh_my_zsh=manage.LOCK["oh_my_zsh"],
                patch_sha256=manage.digest(manage.PATCH),
                binary_sha256=manage.digest(binary),
                archive_sha256=manage.digest(archive),
                log_sha256=manage.digest(log_path),
                tested_at=datetime.now(timezone.utc).isoformat(),
            )
            report_path = manage.ROOT / f"docs/test-results/{args.arch}-emulator.json"
            report_path.write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps(report, indent=2))
        finally:
            hdc(args.target, "shell", f"rm -rf {device_root} {remote_tar}", check=False)


if __name__ == "__main__":
    main()
