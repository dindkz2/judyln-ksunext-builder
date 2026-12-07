#!/usr/bin/env python3
"""Apply KernelSU-Next (legacy manual hook) patches to N0kernel (lge_sdm845)."""

from pathlib import Path
import sys


def patch_file(path: Path, anchor: str, addition: str, check_text: str) -> None:
    """Insert addition before or replacing anchor if check_text is not already present."""
    content = path.read_text(encoding="utf-8")
    if check_text in content:
        print(f"[skip] {path}: already contains {check_text!r}")
        return
    if anchor not in content:
        raise RuntimeError(f"Anchor not found in {path}: {anchor!r}")
    path.write_text(content.replace(anchor, addition, 1), encoding="utf-8")
    print(f"[ok] patched {path}")


def main() -> int:
    root = Path.cwd()

    # 1. Patch kernel/reboot.c for KernelSU-Next supercall hook (required by legacy Kbuild)
    reboot_c = root / "kernel" / "reboot.c"
    patch_file(
        reboot_c,
        "SYSCALL_DEFINE4(reboot, int, magic1, int, magic2, unsigned int, cmd,\n\t\tvoid __user *, arg)\n{",
        (
            "#ifdef CONFIG_KSU\n"
            "extern int ksu_handle_sys_reboot(int magic1, int magic2, unsigned int cmd,\n"
            "\t\t\t\t void __user **arg);\n"
            "#endif\n\n"
            "SYSCALL_DEFINE4(reboot, int, magic1, int, magic2, unsigned int, cmd,\n"
            "\t\tvoid __user *, arg)\n{"
        ),
        "ksu_handle_sys_reboot",
    )
    patch_file(
        reboot_c,
        "\t/* We only trust the superuser with rebooting the system. */",
        (
            "#ifdef CONFIG_KSU\n"
            "\tksu_handle_sys_reboot(magic1, magic2, cmd, &arg);\n"
            "#endif\n\n"
            "\t/* We only trust the superuser with rebooting the system. */"
        ),
        "ksu_handle_sys_reboot(magic1, magic2, cmd, &arg);",
    )

    # 2. Patch fs/stat.c for init.rc stat size proxy hook in manual hook mode
    stat_c = root / "fs" / "stat.c"
    patch_file(
        stat_c,
        (
            "SYSCALL_DEFINE2(newfstat, unsigned int, fd, struct stat __user *, statbuf)\n"
            "{\n"
            "\tstruct kstat stat;\n"
            "\tint error = vfs_fstat(fd, &stat);\n\n"
            "\tif (!error)\n"
            "\t\terror = cp_new_stat(&stat, statbuf);\n\n"
            "\treturn error;\n"
            "}"
        ),
        (
            "#ifdef CONFIG_KSU\n"
            "extern void ksu_handle_newfstat_ret(unsigned int *fd, struct stat __user **statbuf_ptr);\n"
            "#endif\n\n"
            "SYSCALL_DEFINE2(newfstat, unsigned int, fd, struct stat __user *, statbuf)\n"
            "{\n"
            "\tstruct kstat stat;\n"
            "\tint error = vfs_fstat(fd, &stat);\n\n"
            "\tif (!error)\n"
            "\t\terror = cp_new_stat(&stat, statbuf);\n\n"
            "#ifdef CONFIG_KSU\n"
            "\tksu_handle_newfstat_ret(&fd, &statbuf);\n"
            "#endif\n\n"
            "\treturn error;\n"
            "}"
        ),
        "ksu_handle_newfstat_ret(&fd, &statbuf);",
    )
    patch_file(
        stat_c,
        (
            "SYSCALL_DEFINE2(fstat64, unsigned long, fd, struct stat64 __user *, statbuf)\n"
            "{\n"
            "\tstruct kstat stat;\n"
            "\tint error = vfs_fstat(fd, &stat);\n\n"
            "\tif (!error)\n"
            "\t\terror = cp_new_stat64(&stat, statbuf);\n\n"
            "\treturn error;\n"
            "}"
        ),
        (
            "#ifdef CONFIG_KSU\n"
            "extern void ksu_handle_fstat64_ret(unsigned long *fd, struct stat64 __user **statbuf_ptr);\n"
            "#endif\n\n"
            "SYSCALL_DEFINE2(fstat64, unsigned long, fd, struct stat64 __user *, statbuf)\n"
            "{\n"
            "\tstruct kstat stat;\n"
            "\tint error = vfs_fstat(fd, &stat);\n\n"
            "\tif (!error)\n"
            "\t\terror = cp_new_stat64(&stat, statbuf);\n\n"
            "#ifdef CONFIG_KSU\n"
            "\tksu_handle_fstat64_ret(&fd, &statbuf);\n"
            "#endif\n\n"
            "\treturn error;\n"
            "}"
        ),
        "ksu_handle_fstat64_ret(&fd, &statbuf);",
    )

    # 3. Ensure SECURITY_WRITABLE_HOOKS is selected when KSU_MANUAL_HOOK=y on 4.9
    ksu_kconfig = root / "drivers" / "kernelsu" / "Kconfig"
    patch_file(
        ksu_kconfig,
        "config KSU_MANUAL_HOOK\n\tbool \"KernelSU manual hook mode.\"\n\tdepends on KSU && KSU != m",
        (
            "config KSU_MANUAL_HOOK\n"
            "\tbool \"KernelSU manual hook mode.\"\n"
            "\tdepends on KSU && KSU != m\n"
            "\tselect SECURITY_WRITABLE_HOOKS if SECURITY"
        ),
        "select SECURITY_WRITABLE_HOOKS",
    )

    # 4. Update lineageos_judyln_defconfig with KernelSU-Next manual hook config
    defconfig = root / "arch" / "arm64" / "configs" / "lineageos_judyln_defconfig"
    cfg_lines = defconfig.read_text(encoding="utf-8").splitlines()
    filtered = [
        line for line in cfg_lines
        if not any(
            key in line
            for key in (
                "CONFIG_LOCALVERSION=",
                "CONFIG_KSU",
                "CONFIG_KPROBES",
                "CONFIG_OVERLAY_FS",
            )
        )
    ]
    filtered.extend([
        'CONFIG_LOCALVERSION="-N0kernel-KSUNext"',
        "CONFIG_KPROBES=y",
        "CONFIG_OVERLAY_FS=y",
        "CONFIG_KSU=y",
        "CONFIG_KSU_MANUAL_HOOK=y",
        "# CONFIG_KSU_KPROBES_HOOK is not set",
        "# CONFIG_KSU_SYSCALL_TABLE_HOOK is not set",
    ])
    defconfig.write_text("\n".join(filtered) + "\n", encoding="utf-8")
    print(f"[ok] updated {defconfig}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
