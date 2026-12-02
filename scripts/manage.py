#!/usr/bin/env python3
"""Manage upstream preparation, cross-compilation, and packaging for zsh-patch."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
LOCK = json.loads((ROOT / "manifest.json").read_text())
VERSION = LOCK["upstream"]["version"]
OMZ_COMMIT = LOCK["oh_my_zsh"]["commit"]
SOURCE = ROOT / ".work/upstream/zsh"
OMZ_SOURCE = ROOT / ".work/upstream/ohmyzsh"
PATCH = ROOT / f"patches/zsh-ohos-{VERSION}.patch"
TARGETS = {x["name"]: x["triple"] for x in LOCK["targets"]}
ABIS = {x["name"]: x["abi"] for x in LOCK["targets"]}
AUTOTOOLS_HOSTS = {
    "arm64": "aarch64-unknown-linux-musl",
    "armv7a": "armv7a-unknown-linux-musleabi",
    "x86_64": "x86_64-unknown-linux-musl",
}

TERMINFO_NAMES = (
    "ansi",
    "dumb",
    "linux",
    "rxvt",
    "rxvt-unicode",
    "rxvt-unicode-256color",
    "screen",
    "screen-256color",
    "tmux",
    "tmux-256color",
    "vt100",
    "vt102",
    "vt220",
    "xterm",
    "xterm-color",
    "xterm-256color",
    "alacritty",
    "xterm-kitty",
)


def digest(path):
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_clean_checkout(repo, url, commit, tag=None):
    """Clone or verify a pinned git checkout."""
    if not (repo / ".git").exists():
        repo.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["git", "clone", "--depth", "1"]
        if tag:
            cmd += ["--branch", tag]
        cmd += [url, str(repo)]
        subprocess.run(cmd, check=True)
    head = subprocess.check_output(
        ["git", "-C", repo, "rev-parse", "HEAD"], text=True
    ).strip()
    if head != commit:
        subprocess.run(["git", "-C", repo, "fetch", "--depth", "1", "origin", commit], check=True)
        subprocess.run(["git", "-C", repo, "checkout", "--force", commit], check=True)


def source_check():
    """Assert upstream checkouts and applied patch match manifest.json."""
    commit = subprocess.check_output(
        ["git", "-C", SOURCE, "rev-parse", "HEAD"], text=True
    ).strip()
    if commit != LOCK["upstream"]["commit"]:
        raise SystemExit(f"upstream zsh commit mismatch: {commit}")
    omz_commit = subprocess.check_output(
        ["git", "-C", OMZ_SOURCE, "rev-parse", "HEAD"], text=True
    ).strip()
    if omz_commit != OMZ_COMMIT:
        raise SystemExit(f"upstream ohmyzsh commit mismatch: {omz_commit}")
    diff = subprocess.check_output(["git", "-C", SOURCE, "diff", "--binary"])
    if diff != PATCH.read_bytes():
        raise SystemExit("zsh source differs from the pinned patch")
    if subprocess.check_output(["git", "-C", SOURCE, "diff", "--cached", "--binary"]):
        raise SystemExit("zsh source has staged changes")
    if subprocess.check_output(
        ["git", "-C", SOURCE, "ls-files", "--others", "--exclude-standard"]
    ):
        raise SystemExit("zsh source has untracked files")


def sdk_root():
    """Locate and verify the pinned OpenHarmony NDK root."""
    sdk = Path(
        os.environ.get(
            "OHOS_NDK_HOME",
            "/Applications/DevEco-Studio.app/Contents/sdk/default/openharmony/native",
        )
    )
    if (sdk / "native").is_dir():
        sdk /= "native"
    if digest(sdk / "oh-uni-package.json") != LOCK["sdk"]["metadata_sha256"]:
        raise SystemExit("SDK metadata checksum mismatch")
    return sdk


def download_deps():
    """Ensure third-party dependency tarballs exist and match SHA-256."""
    downloads = ROOT / ".work/downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    dep = LOCK["dependencies"]["ncurses"]
    tarball = downloads / f"ncurses-{dep['version']}.tar.gz"
    if not tarball.exists():
        urllib.request.urlretrieve(dep["url"], tarball)
    if digest(tarball) != dep["sha256"]:
        raise SystemExit(f"ncurses checksum mismatch: {digest(tarball)}")
    return tarball


def prepare():
    """Prepare upstream repositories, download deps, apply patch, and verify state."""
    ensure_clean_checkout(
        SOURCE,
        LOCK["upstream"]["repository"],
        LOCK["upstream"]["commit"],
        LOCK["upstream"].get("tag"),
    )
    ensure_clean_checkout(
        OMZ_SOURCE,
        LOCK["oh_my_zsh"]["repository"],
        OMZ_COMMIT,
    )
    download_deps()
    if PATCH.exists() and not subprocess.check_output(["git", "-C", SOURCE, "diff", "--binary"]):
        subprocess.run(["git", "-C", SOURCE, "apply", "--check", PATCH], check=True)
        subprocess.run(["git", "-C", SOURCE, "apply", PATCH], check=True)
    source_check()
    print("prepare: ok")


def ensure_host_tic(tarball, log_file):
    """Build native tic/infocmp from ncurses-6.5 for consistent terminfo compilation."""
    host_prefix = ROOT / ".work/host-tools"
    tic_bin = host_prefix / "bin/tic"
    infocmp_bin = host_prefix / "bin/infocmp"
    if tic_bin.is_file() and infocmp_bin.is_file():
        return tic_bin
    src = ROOT / ".work/build/host-ncurses-src"
    bld = ROOT / ".work/build/host-ncurses-bld"
    shutil.rmtree(src, ignore_errors=True)
    shutil.rmtree(bld, ignore_errors=True)
    src.mkdir(parents=True, exist_ok=True)
    bld.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tarball, "r:gz") as tf:
        tf.extractall(src, filter="tar")
    inner = src / f"ncurses-{LOCK['dependencies']['ncurses']['version']}"
    env = dict(os.environ)
    env["CC"] = "/usr/bin/clang"
    env["CXX"] = "/usr/bin/clang++"
    env["CPPFLAGS"] = "-P"
    cmd_cfg = [
        str(inner / "configure"),
        f"--prefix={host_prefix}",
        "--without-shared",
        "--with-normal",
        "--without-debug",
        "--without-ada",
        "--without-cxx-binding",
        "--without-manpages",
        "--without-tests",
        "--enable-widec",
    ]
    subprocess.run(cmd_cfg, cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(["make", "-j4", "-C", "include"], cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(["make", "-j4", "-C", "ncurses"], cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(["make", "-j4", "-C", "progs", "tic", "infocmp"], cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    (host_prefix / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copy2(bld / "progs/tic", tic_bin)
    shutil.copy2(bld / "progs/infocmp", infocmp_bin)
    return tic_bin


def clean_host_path(extra_front=()):
    """Ensure standard POSIX tools (/usr/bin/diff, etc.) precede DevEco toolchains."""
    parts = [str(p) for p in extra_front] + ["/opt/homebrew/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry and entry not in parts:
            parts.append(entry)
    return os.pathsep.join(parts)


def build_ncurses(arch, triple, sdk, jobs, log_file):
    """Cross-compile static ncursesw 6.5 and extract portable terminfo database."""
    dep_prefix = ROOT / ".work/deps" / arch
    lib_check = dep_prefix / "usr/lib/libncursesw.a"
    terminfo_dir = dep_prefix / "terminfo"
    if lib_check.is_file() and (terminfo_dir / "x/xterm-256color").is_file():
        return dep_prefix

    tarball = download_deps()
    tic_bin = ensure_host_tic(tarball, log_file)
    host_llvm = Path(os.environ.get("OHOS_HOST_LLVM", "/opt/homebrew/opt/llvm"))
    src = ROOT / ".work/build" / arch / "ncurses-src"
    bld = ROOT / ".work/build" / arch / "ncurses-bld"
    shutil.rmtree(src, ignore_errors=True)
    shutil.rmtree(bld, ignore_errors=True)
    shutil.rmtree(dep_prefix, ignore_errors=True)
    src.mkdir(parents=True, exist_ok=True)
    bld.mkdir(parents=True, exist_ok=True)
    dep_prefix.mkdir(parents=True, exist_ok=True)

    with tarfile.open(tarball, "r:gz") as tf:
        tf.extractall(src, filter="tar")
    inner = src / f"ncurses-{LOCK['dependencies']['ncurses']['version']}"

    env = dict(os.environ)
    env["PATH"] = clean_host_path([tic_bin.parent])
    env.update(
        {
            "CC": str(ROOT / f"scripts/cc-{arch}"),
            "AR": str(host_llvm / "bin/llvm-ar"),
            "RANLIB": str(host_llvm / "bin/llvm-ranlib"),
            "STRIP": str(sdk / "llvm/bin/llvm-strip"),
            "BUILD_CC": "/usr/bin/clang",
            "CPPFLAGS": "-P",
            "CFLAGS": "-O2",
            "TIC_PATH": str(tic_bin),
        }
    )
    cfg = [
        str(inner / "configure"),
        f"--host={AUTOTOOLS_HOSTS[arch]}",
        "--prefix=/usr",
        "--without-shared",
        "--with-normal",
        "--without-debug",
        "--without-ada",
        "--without-cxx-binding",
        "--without-manpages",
        "--without-tests",
        "--enable-widec",
        "--with-termlib",
        "--disable-stripping",
        "--with-build-cc=/usr/bin/clang",
        "--with-fallbacks=xterm-256color,xterm,vt100,ansi,linux,screen-256color,tmux-256color",
    ]
    subprocess.run(cfg, cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(["make", f"-j{jobs}"], cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(
        ["make", f"DESTDIR={dep_prefix}", "install.libs", "install.includes"],
        cwd=bld,
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        check=True,
    )

    # Compile full terminfo DB into a scratch tree, then keep essential entries without symlinks
    raw_ti = ROOT / ".work/build" / arch / "terminfo-all"
    shutil.rmtree(raw_ti, ignore_errors=True)
    raw_ti.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(tic_bin), "-x", "-o", str(raw_ti), str(inner / "misc/terminfo.src")],
        stdout=log_file,
        stderr=subprocess.STDOUT,
        check=True,
    )
    terminfo_dir.mkdir(parents=True, exist_ok=True)
    for term_name in TERMINFO_NAMES:
        bucket = term_name[0]
        src_entry = raw_ti / bucket / term_name
        if not src_entry.exists():
            # Darwin hex bucket fallback just in case
            hex_bucket = f"{ord(bucket):02x}"
            src_entry = raw_ti / hex_bucket / term_name
        if src_entry.exists():
            dst_entry = terminfo_dir / bucket / term_name
            dst_entry.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src_entry, dst_entry)
    return dep_prefix


def copy_tree_no_symlinks(src, dst, exclude=()):
    """Copy a directory tree, dereferencing symlinks into regular files."""
    src = Path(src)
    dst = Path(dst)
    for root_str, dirs, files in os.walk(src, followlinks=False):
        rel = Path(root_str).relative_to(src)
        dirs[:] = sorted(d for d in dirs if d not in exclude)
        out_dir = dst / rel
        out_dir.mkdir(parents=True, exist_ok=True)
        for d in list(dirs):
            p = Path(root_str) / d
            if p.is_symlink():
                target = p.resolve()
                if target.is_dir():
                    copy_tree_no_symlinks(target, out_dir / d, exclude=exclude)
                dirs.remove(d)
        for f in sorted(files):
            if f in exclude:
                continue
            p = Path(root_str) / f
            if p.is_symlink():
                target = p.resolve()
                if not target.is_file():
                    continue
                shutil.copy2(target, out_dir / f)
            else:
                shutil.copy2(p, out_dir / f)


STATIC_MODULES = {
    "zsh/attr",
    "zsh/clone",
    "zsh/curses",
    "zsh/datetime",
    "zsh/deltochar",
    "zsh/files",
    "zsh/langinfo",
    "zsh/mapfile",
    "zsh/mathfunc",
    "zsh/nearcolor",
    "zsh/net/socket",
    "zsh/net/tcp",
    "zsh/param/private",
    "zsh/regex",
    "zsh/stat",
    "zsh/system",
    "zsh/watch",
    "zsh/zprof",
    "zsh/zpty",
    "zsh/zselect",
}
AUTOLOAD_MODULES = {"zsh/regex"}


def enable_static_modules(config_modules_path):
    """Enable essential zsh modules statically in config.modules."""
    lines = []
    for line in config_modules_path.read_text().splitlines():
        if line.startswith("name="):
            mod_name = line.split()[0].split("=", 1)[1]
            if mod_name in STATIC_MODULES:
                line = line.replace(" link=no ", " link=static ").replace(" auto=yes ", " auto=no ")
                if mod_name in AUTOLOAD_MODULES:
                    line = line.replace(" load=no", " load=yes")
        lines.append(line)
    config_modules_path.write_text("\n".join(lines) + "\n")


def build(arch, jobs):
    """Cross-compile zsh and stage build outputs for one architecture."""
    source_check()
    patch_hash = digest(PATCH)
    triple = TARGETS[arch]
    sdk = sdk_root()
    host_llvm = Path(os.environ.get("OHOS_HOST_LLVM", "/opt/homebrew/opt/llvm"))
    log = ROOT / f".work/build-{arch}.log"
    with log.open("w") as output:
        dep_prefix = build_ncurses(arch, triple, sdk, jobs, output)

        work_src = ROOT / ".work/build" / arch / "zsh-src"
        stage_dir = ROOT / ".work/build" / arch / "zsh-install"
        out_dir = ROOT / ".work/build" / arch / "out"
        shutil.rmtree(work_src, ignore_errors=True)
        shutil.rmtree(stage_dir, ignore_errors=True)
        shutil.rmtree(out_dir, ignore_errors=True)
        shutil.copytree(
            SOURCE,
            work_src,
            symlinks=True,
            ignore=shutil.ignore_patterns(".git"),
        )
        (work_src / "Src/patchlevel.h.release").write_text(
            f'#define ZSH_PATCHLEVEL "{LOCK["upstream"]["tag"]}"\n'
        )
        subprocess.run(["sh", "./Util/preconfig"], cwd=work_src, stdout=output, stderr=subprocess.STDOUT, check=True)

        is_64 = "yes" if arch in ("arm64", "x86_64") else "no"
        rlim_longer = "no" if arch in ("arm64", "x86_64") else "yes"

        env = dict(os.environ)
        env["PATH"] = clean_host_path()
        env.update(
            {
                "CC": str(ROOT / f"scripts/cc-{arch}"),
                "CPP": f"{ROOT / 'scripts' / ('cc-' + arch)} -E",
                "AR": str(host_llvm / "bin/llvm-ar"),
                "RANLIB": str(host_llvm / "bin/llvm-ranlib"),
                "STRIP": str(sdk / "llvm/bin/llvm-strip"),
                "CPPFLAGS": f"-I{dep_prefix}/usr/include -I{dep_prefix}/usr/include/ncursesw",
                "CFLAGS": "-O2 -std=gnu11",
                "LDFLAGS": f"-L{dep_prefix}/usr/lib",
                "zsh_cv_long_is_64_bit": is_64,
                "zsh_cv_off_t_is_64_bit": "yes",
                "zsh_cv_ino_t_is_64_bit": "yes",
                "zsh_cv_printf_has_lld": "yes",
                "zsh_cv_rlim_t_is_longer": rlim_longer,
                "zsh_cv_type_rlim_t_is_unsigned": "yes",
                "zsh_cv_func_tgetent_accepts_null": "yes",
                "zsh_cv_func_tgetent_zero_success": "no",
                "zsh_cv_func_realpath_accepts_null": "yes",
                "zsh_cv_sys_fifo": "yes",
                "zsh_cv_sys_lseek": "yes",
                "zsh_cv_sys_link": "yes",
                "zsh_cv_sys_elf": "yes",
                "ac_cv_have_dev_ptmx": "yes",
                **(
                    {"ac_cv_func_wait3": "no"}
                    if arch == "armv7a"
                    else {}
                ),
            }
        )
        cfg_cmd = [
            "./configure",
            f"--host={AUTOTOOLS_HOSTS[arch]}",
            "--prefix=/opt/ocp/zsh",
            "--bindir=/opt/ocp/zsh/libexec",
            f"--enable-fndir=/opt/ocp/zsh/share/zsh/{VERSION}/functions",
            "--disable-function-subdirs",
            "--enable-multibyte",
            "--disable-dynamic",
            "--with-term-lib=tinfow ncursesw",
        ]
        subprocess.run(cfg_cmd, cwd=work_src, env=env, stdout=output, stderr=subprocess.STDOUT, check=True)
        enable_static_modules(work_src / "config.modules")
        subprocess.run(["make", "-C", "Src", "headers"], cwd=work_src, env=env, stdout=output, stderr=subprocess.STDOUT, check=True)
        subprocess.run(["make", f"-j{jobs}"], cwd=work_src, env=env, stdout=output, stderr=subprocess.STDOUT, check=True)
        subprocess.run(
            ["make", f"DESTDIR={stage_dir}", "install.bin", "install.fns"],
            cwd=work_src,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
            check=True,
        )

        # Stage stripped ELF binary and installed zsh functions
        (out_dir / "libexec").mkdir(parents=True, exist_ok=True)
        raw_bin = stage_dir / "opt/ocp/zsh/libexec/zsh"
        stripped_bin = out_dir / "libexec/zsh.bin"
        shutil.copy2(raw_bin, stripped_bin)
        subprocess.run(
            [str(sdk / "llvm/bin/llvm-strip"), "--strip-unneeded", str(stripped_bin)],
            stdout=output,
            stderr=subprocess.STDOUT,
            check=True,
        )
        stripped_bin.chmod(0o755)

        fns_src = stage_dir / f"opt/ocp/zsh/share/zsh/{VERSION}/functions"
        fns_dst = out_dir / f"share/zsh/{VERSION}/functions"
        copy_tree_no_symlinks(fns_src, fns_dst)

    source_check()
    if digest(PATCH) != patch_hash:
        raise SystemExit("patch changed during the build")

    clang_ver = subprocess.check_output(
        [str(ROOT / f"scripts/cc-{arch}"), "--version"], text=True
    ).strip()
    record = dict(
        arch=arch,
        triple=triple,
        abi=ABIS[arch],
        upstream=LOCK["upstream"],
        oh_my_zsh=LOCK["oh_my_zsh"],
        dependencies=LOCK["dependencies"],
        patch_sha256=digest(PATCH),
        binary_sha256=digest(stripped_bin),
        command=cfg_cmd,
        sdk=LOCK["sdk"],
        compiler=clang_ver,
        built_at=datetime.now(timezone.utc).isoformat(),
        build_log_sha256=digest(log),
    )
    (ROOT / f".work/build-{arch}.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f'{arch}: built {record["binary_sha256"]}', flush=True)


def assert_no_symlinks(path):
    """Fail if any symlink exists under path."""
    for p in Path(path).rglob("*"):
        if p.is_symlink():
            raise SystemExit(f"forbidden symlink in staged package: {p}")


def package(arch):
    """Assemble relocatable, symlink-free tarball for one architecture."""
    source_check()
    record = json.loads((ROOT / f".work/build-{arch}.json").read_text())
    out_dir = ROOT / ".work/build" / arch / "out"
    binary = out_dir / "libexec/zsh.bin"
    if record["binary_sha256"] != digest(binary) or record["patch_sha256"] != digest(PATCH):
        raise SystemExit("stale build")

    name = f"zsh-{VERSION}-openharmony-{arch}"
    prefix = ROOT / ".work/products" / name
    shutil.rmtree(prefix, ignore_errors=True)
    (prefix / "bin").mkdir(parents=True, exist_ok=True)
    (prefix / "libexec").mkdir(parents=True, exist_ok=True)
    (prefix / "share/ocp-zdotdir").mkdir(parents=True, exist_ok=True)

    shutil.copy2(binary, prefix / "libexec/zsh.bin")
    (prefix / "libexec/zsh.bin").chmod(0o755)

    for script_name in ("zsh", "oh-my-zsh"):
        dst = prefix / "bin" / script_name
        shutil.copy2(ROOT / "runtime" / script_name, dst)
        dst.chmod(0o755)

    shutil.copy2(ROOT / "runtime/zdotdir-zshenv", prefix / "share/ocp-zdotdir/.zshenv")
    shutil.copy2(ROOT / "runtime/zdotdir-zshrc", prefix / "share/ocp-zdotdir/.zshrc")

    copy_tree_no_symlinks(
        out_dir / f"share/zsh/{VERSION}/functions",
        prefix / f"share/zsh/{VERSION}/functions",
    )
    copy_tree_no_symlinks(
        OMZ_SOURCE,
        prefix / "share/oh-my-zsh",
        exclude={".git", ".github", ".devcontainer", ".editorconfig"},
    )
    copy_tree_no_symlinks(
        ROOT / ".work/deps" / arch / "terminfo",
        prefix / "share/terminfo",
    )

    shutil.copy2(SOURCE / "LICENCE", prefix / "LICENSE-ZSH")
    shutil.copy2(OMZ_SOURCE / "LICENSE.txt", prefix / "LICENSE-OHMYZSH")
    install_sh = prefix / "install-ohos.sh"
    shutil.copy2(ROOT / "runtime/install-ohos.sh", install_sh)
    install_sh.chmod(0o755)
    (prefix / "BUILD-INFO.json").write_text(json.dumps(record, indent=2) + "\n")

    assert_no_symlinks(prefix)
    stage_ocp(arch, prefix)

    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    archive = dist / f"{name}.tar.gz"
    with tarfile.open(archive, "w:gz", compresslevel=6) as tf:
        tf.add(prefix, arcname=name)
    (dist / (archive.name + ".sha256")).write_text(
        digest(archive) + "  " + archive.name + "\n"
    )
    print(archive)


def stage_ocp(arch, prefix=None):
    """Mirror staged product into ABI-keyed directory for OCP source_dir assembly."""
    if prefix is None:
        prefix = ROOT / ".work/products" / f"zsh-{VERSION}-openharmony-{arch}"
    if not prefix.is_dir():
        raise SystemExit(f"missing staged product directory: {prefix}")
    ocp_stage = ROOT / ".work/ocp-stage" / ABIS[arch]
    shutil.rmtree(ocp_stage, ignore_errors=True)
    copy_tree_no_symlinks(prefix, ocp_stage)
    assert_no_symlinks(ocp_stage)
    print(ocp_stage)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["prepare", "build", "package", "stage-ocp", "check"])
    p.add_argument("--arch", choices=[*TARGETS, "all"], default="all")
    p.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 4)
    args = p.parse_args()

    arches = list(TARGETS) if args.arch == "all" else [args.arch]
    if args.command == "prepare":
        prepare()
    elif args.command == "check":
        source_check()
        print("check: ok")
    elif args.command == "build":
        for arch in arches:
            build(arch, args.jobs)
    elif args.command == "package":
        for arch in arches:
            package(arch)
    elif args.command == "stage-ocp":
        for arch in arches:
            stage_ocp(arch)


if __name__ == "__main__":
    main()
