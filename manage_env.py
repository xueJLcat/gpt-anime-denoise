"""Interactive launcher for independent NVIDIA, Intel and CPU environments."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from contextlib import contextmanager

import setup_env as setup

ENVIRONMENTS = setup.ROOT / ".denoise-envs"
DEVICES = {"cuda": "NVIDIA CUDA", "xpu": "Intel XPU", "cpu": "CPU"}


class EnvironmentBusy(Exception):
    pass


def interpreter(kind):
    return ENVIRONMENTS / kind / ("Scripts/python.exe" if setup.WINDOWS else "bin/python")


@contextmanager
def exclusive(kind):
    """Let the OS release this per-environment lock even if the launcher exits abruptly."""
    ENVIRONMENTS.mkdir(exist_ok=True)
    with (ENVIRONMENTS / f"{kind}.lock").open("a+b") as lock:
        try:
            if setup.WINDOWS:
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise EnvironmentBusy(f"{DEVICES[kind]} 环境正在使用，请先关闭该环境的启动窗口。") from None
        yield


def run_app(kind, *args):
    env = {**os.environ, "ANIME_DENOISE_PROFILE": kind}
    return subprocess.run([interpreter(kind), setup.ROOT / "denoise_app.py", *args],
                          cwd=setup.ROOT, env=env).returncode


def status(kind=None):
    failed = False
    for key in ([kind] if kind else DEVICES):
        print(f"\n{DEVICES[key]}  {ENVIRONMENTS / key}", flush=True)
        try:
            with exclusive(key):
                if not interpreter(key).is_file():
                    print("未安装")
                    failed |= kind is not None
                elif run_app(key, "--check-env"):
                    failed = True
                    print("自检失败，请检查驱动，或使用安装 / 修复。")
        except EnvironmentBusy:
            print("环境使用中（安装或运行），暂时无法自检。")
            failed |= kind is not None
    return int(failed)


def execute(action, kind, no_browser=False):
    if action == "status":
        return status(kind)
    with exclusive(kind):
        if action == "install" or not interpreter(kind).is_file():
            print(f"安装 / 修复 {DEVICES[kind]} → {ENVIRONMENTS / kind}", flush=True)
            info = setup.detect() if kind == "cuda" else {}
            setup.install(kind, info, allow_cpu_fallback=False, venv=ENVIRONMENTS / kind)
        if action == "install":
            return run_app(kind, "--check-env")
        print(f"正在启动 {DEVICES[kind]}，退出网页工具或按 Ctrl+C 可返回。", flush=True)
        return run_app(kind, *(["--no-browser"] if no_browser else []))


def menu():
    choices = {"1": "cuda", "2": "xpu", "3": "cpu"}
    while True:
        print("\n去噪工具 · 设备与环境管理\n1  NVIDIA CUDA\n2  Intel XPU\n3  CPU\n4  查看环境并自检\n5  安装 / 修复环境\n0  退出")
        try:
            choice = input("选择启动设备或操作：").strip()
            if choice == "0":
                return 0
            if choice == "4":
                execute("status", None)
                continue
            action = "start"
            if choice == "5":
                action = "install"
                choice = input("选择环境（1 NVIDIA / 2 Intel / 3 CPU，回车返回）：").strip()
                if not choice:
                    continue
            if choice not in choices:
                print("无效选项，请输入菜单中的数字。")
                continue
            kind = choices[choice]
            if action == "start" and not interpreter(kind).is_file():
                answer = input(f"首次使用需下载 {DEVICES[kind]} 环境，回车确认，或输入 n 返回：").strip().lower()
                if answer not in ("", "y", "yes"):
                    print("已取消安装。")
                    continue
            code = execute(action, kind)
            if code:
                print(f"{DEVICES[kind]} 操作失败（退出码 {code}），请查看上方提示。")
        except EOFError:
            return 0
        except KeyboardInterrupt:
            print("\n已中断。")
        except (SystemExit, EnvironmentBusy, OSError) as error:
            print(error, file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=("start", "install", "status"))
    parser.add_argument("device", nargs="?", choices=DEVICES)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if args.action in ("start", "install") and not args.device:
        parser.error("请选择 cuda、xpu 或 cpu")
    if args.no_browser and args.action != "start":
        parser.error("--no-browser 仅用于 start")
    if args.action is None:
        return menu()
    try:
        return execute(args.action, args.device, args.no_browser)
    except (EnvironmentBusy, OSError) as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    raise SystemExit(main())
