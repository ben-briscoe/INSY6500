#!/usr/bin/env python3
"""Install the Glue configuration and optional campaign plugins through native UAC.

The default is a read-only check. --install requests administrator elevation if
needed. No password is requested or handled by this script. No other plugins,
settings, directory trees, or security policies are changed.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from typing import Callable, Sequence


PLUGIN_ID = "org.radiance.glue.foundation"
ARTIFACTS = ("glue-foundation.jar", "plugin.xml")
CAMPAIGN_PLUGIN_ID = "org.radiance.aostudy"
CAMPAIGN_ARTIFACTS = ("ao-study-plugin.jar", "plugin.xml")
MAX_ARTIFACT_BYTES = 64 * 1024 * 1024
REPARSE_POINT = 0x400
CAMEO_LAUNCHERS = {"csm.exe", "csm64.exe", "magicdraw.exe"}
JAVA_EXECUTABLES = {"java.exe", "javaw.exe"}


def _plain_path(path: Path, *, directory: bool) -> os.stat_result:
    """Reject redirected paths before any privileged file write."""

    for ancestor in reversed((path, *path.parents)):
        info = ancestor.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & REPARSE_POINT:
            raise ValueError(f"Links and Windows reparse points are not accepted: {ancestor}")
    info = path.stat()
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise ValueError(f"Expected an existing {'directory' if directory else 'regular file'}: {path}")
    return info


def windows_processes() -> list[tuple[int, str, str | None]]:
    """Inspect executable names and Java image paths through public Windows APIs."""

    if os.name != "nt":
        raise RuntimeError("Process inspection requires Windows")
    from ctypes import wintypes

    class ProcessEntry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", wintypes.LONG), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", wintypes.WCHAR * 260)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
    kernel.Process32FirstW.restype = wintypes.BOOL
    kernel.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
    kernel.Process32NextW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                                wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    snapshot = kernel.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if snapshot == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entry = ProcessEntry()
        entry.dwSize = ctypes.sizeof(entry)
        if not kernel.Process32FirstW(snapshot, ctypes.byref(entry)):
            raise ctypes.WinError(ctypes.get_last_error())
        result = []
        while True:
            image_path = None
            if entry.szExeFile.lower() in JAVA_EXECUTABLES:
                process = kernel.OpenProcess(0x1000, False, entry.th32ProcessID)  # QUERY_LIMITED_INFORMATION
                if process:
                    try:
                        capacity = wintypes.DWORD(32768)
                        buffer = ctypes.create_unicode_buffer(capacity.value)
                        if kernel.QueryFullProcessImageNameW(process, 0, buffer, ctypes.byref(capacity)):
                            image_path = buffer.value
                    finally:
                        kernel.CloseHandle(process)
            result.append((entry.th32ProcessID, entry.szExeFile, image_path))
            if not kernel.Process32NextW(snapshot, ctypes.byref(entry)):
                if ctypes.get_last_error() != 18:  # ERROR_NO_MORE_FILES
                    raise ctypes.WinError(ctypes.get_last_error())
                return result
    finally:
        kernel.CloseHandle(snapshot)


def _read_artifact(path: Path) -> bytes:
    if path.stat().st_size > MAX_ARTIFACT_BYTES:
        raise ValueError(f"Plugin artifact exceeds the bounded file size: {path.name}")
    with path.open("rb") as stream:
        payload = stream.read(MAX_ARTIFACT_BYTES + 1)
    if len(payload) > MAX_ARTIFACT_BYTES:
        raise ValueError(f"Plugin artifact exceeds the bounded file size: {path.name}")
    return payload


def _prepare_bundle(source: Path, cameo_root: Path, expected: dict[str, str], *,
                    campaign: bool = False) -> tuple[Path, dict[str, bytes]]:
    artifacts = CAMPAIGN_ARTIFACTS if campaign else ARTIFACTS
    plugin_id = CAMPAIGN_PLUGIN_ID if campaign else PLUGIN_ID
    if set(expected) != set(artifacts) or any(not re.fullmatch(r"[0-9a-fA-F]{64}", value)
                                            for value in expected.values()):
        raise ValueError("Supply the exact SHA-256 digest of each of the two plugin artifacts")
    source, cameo_root = source.absolute(), cameo_root.absolute()
    destination = cameo_root / "plugins" / plugin_id
    for directory in (source, cameo_root, destination.parent):
        _plain_path(directory, directory=True)
    missing_directory = campaign and not os.path.lexists(destination)
    if not missing_directory:
        _plain_path(destination, directory=True)
    _plain_path(cameo_root / "bin" / "csm.exe", directory=False)
    if source == destination:
        raise ValueError("Staged source and installed plugin directories must differ")
    if {path.name for path in source.iterdir()} != set(artifacts):
        raise ValueError("The staged plugin folder must contain only " + " and ".join(artifacts))
    installed_names = set() if missing_directory else {path.name for path in destination.iterdir()}
    creating = campaign and not installed_names
    if campaign and not creating and not set(artifacts).issubset(installed_names):
        raise ValueError("Campaign destination must be empty or contain both installed campaign artifacts")
    payloads = {}
    for name in artifacts:
        staged, installed = source / name, destination / name
        _plain_path(staged, directory=False)
        if not creating:
            _plain_path(installed, directory=False)
            if installed.stat().st_nlink != 1:
                raise ValueError(f"Installed artifact has additional hard-link paths: {name}")
            if installed.stat().st_size > MAX_ARTIFACT_BYTES:
                raise ValueError(f"Plugin artifact exceeds the bounded file size: {name}")
        if staged.stat().st_size > MAX_ARTIFACT_BYTES:
            raise ValueError(f"Plugin artifact exceeds the bounded file size: {name}")
        payload = _read_artifact(staged)
        if hashlib.sha256(payload).hexdigest() != expected[name].lower():
            raise ValueError(f"Staged artifact SHA-256 mismatch: {name}")
        payloads[name] = payload
    return destination, payloads


def _check_processes(cameo_root: Path, process_reader: Callable[[], list[tuple[int, str, str | None]]],
                     other_java: list[tuple[int, str, str]] | None) -> None:
    blockers = []
    normalized_root = os.path.normcase(str(cameo_root))
    for pid, name, image_path in process_reader():
        if name.lower() in CAMEO_LAUNCHERS:
            blockers.append((pid, name))
        elif name.lower() in JAVA_EXECUTABLES:
            if not image_path or not os.path.isabs(image_path):
                blockers.append((pid, name + " (image path unavailable)"))
                continue
            normalized_image = os.path.normcase(os.path.abspath(image_path))
            try:
                inside_cameo = os.path.commonpath([normalized_root, normalized_image]) == normalized_root
            except ValueError:  # Different drives cannot be the same installation.
                inside_cameo = False
            if inside_cameo:
                blockers.append((pid, name))
            elif other_java is not None:
                other_java.append((pid, name, image_path))
    if blockers:
        detail = ", ".join(f"{name} (PID {pid})" for pid, name in blockers)
        raise RuntimeError("Close Cameo before installing. A Java process with an unreadable image path also needs "
                           f"to be identified before updating this installation: {detail}")


def prepare(source: Path, cameo_root: Path, expected: dict[str, str], *,
            process_reader: Callable[[], list[tuple[int, str, str | None]]] = windows_processes,
            other_java: list[tuple[int, str, str]] | None = None) -> tuple[Path, dict[str, bytes]]:
    """Verify the existing configuration-plugin update without writing."""

    destination, payloads = _prepare_bundle(source, cameo_root, expected)
    _check_processes(cameo_root.absolute(), process_reader, other_java)
    return destination, payloads


def prepare_bundles(source: Path, cameo_root: Path, expected: dict[str, str], *,
                    campaign_source: Path | None = None, campaign_expected: dict[str, str] | None = None,
                    process_reader: Callable[[], list[tuple[int, str, str | None]]] = windows_processes,
                    other_java: list[tuple[int, str, str]] | None = None) -> list[tuple[Path, dict[str, bytes]]]:
    """Preflight every selected artifact and inspect processes once before any write."""

    if (campaign_source is None) != (campaign_expected is None):
        raise ValueError("Campaign source and both expected campaign digests must be supplied together")
    bundles = [_prepare_bundle(source, cameo_root, expected)]
    if campaign_source is not None:
        bundles.append(_prepare_bundle(campaign_source, cameo_root, campaign_expected, campaign=True))
    _check_processes(cameo_root.absolute(), process_reader, other_java)
    return bundles


def _write_existing(path: Path, payload: bytes) -> None:
    expected = _plain_path(path, directory=False)
    with path.open("r+b") as stream:
        actual = os.fstat(stream.fileno())
        if (not stat.S_ISREG(actual.st_mode) or actual.st_nlink != 1
                or (actual.st_dev, actual.st_ino) != (expected.st_dev, expected.st_ino)):
            raise ValueError(f"Destination changed before the bounded write: {path}")
        stream.write(payload)
        stream.truncate()
        stream.flush()
        os.fsync(stream.fileno())
    if _read_artifact(path) != payload:
        raise RuntimeError(f"Installed bytes did not verify: {path.name}")


def _create_artifact(path: Path) -> os.stat_result:
    _plain_path(path.parent, directory=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o666)
    try:
        return os.fstat(descriptor)
    finally:
        os.close(descriptor)


def _remove_created(path: Path, expected: os.stat_result) -> None:
    actual = _plain_path(path, directory=False)
    if actual.st_nlink != 1 or (actual.st_dev, actual.st_ino) != (expected.st_dev, expected.st_ino):
        raise ValueError(f"New artifact changed before rollback: {path}")
    path.unlink()


def _create_campaign_directory(cameo_root: Path) -> tuple[Path, os.stat_result]:
    destination = cameo_root.absolute() / "plugins" / CAMPAIGN_PLUGIN_ID
    _plain_path(destination.parent, directory=True)
    destination.mkdir()
    return destination, _plain_path(destination, directory=True)


def _remove_created_directory(path: Path, expected: os.stat_result) -> None:
    actual = _plain_path(path, directory=True)
    if (actual.st_dev, actual.st_ino) != (expected.st_dev, expected.st_ino):
        raise ValueError(f"New plugin directory changed before rollback: {path}")
    path.rmdir()  # Refuses to remove any foreign files added after its creation.


def install(source: Path, cameo_root: Path, expected: dict[str, str], *,
            campaign_source: Path | None = None, campaign_expected: dict[str, str] | None = None,
            process_reader: Callable[[], list[tuple[int, str, str | None]]] = windows_processes) -> Path:
    create_campaign_directory = (campaign_source is not None
        and not os.path.lexists(cameo_root.absolute() / "plugins" / CAMPAIGN_PLUGIN_ID))
    bundles = prepare_bundles(source, cameo_root, expected, campaign_source=campaign_source,
                             campaign_expected=campaign_expected, process_reader=process_reader)
    operations = [(destination / name, payload) for destination, payloads in bundles
                  for name, payload in payloads.items()]
    created_directory = None
    attempted = []
    try:
        if create_campaign_directory:
            created_directory = _create_campaign_directory(cameo_root)
        previous = {path: _read_artifact(path) if path.exists() else None for path, _ in operations}
        for path, payload in operations:
            created = _create_artifact(path) if previous[path] is None else None
            attempted.append((path, created))
            _write_existing(path, payload)
    except Exception as error:
        failures = []
        for path, created in reversed(attempted):
            try:
                if created is None:
                    _write_existing(path, previous[path])
                else:
                    _remove_created(path, created)
            except Exception:
                failures.append(str(path))
        if created_directory is not None:
            try:
                _remove_created_directory(*created_directory)
            except Exception:
                failures.append(str(created_directory[0]))
        if failures:
            raise RuntimeError("Plugin update failed; restoration also failed for " + ", ".join(failures)) from error
        raise
    return bundles[0][0]


def is_administrator() -> bool:
    if os.name != "nt":
        return False
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    shell.IsUserAnAdmin.restype = ctypes.c_int
    return bool(shell.IsUserAnAdmin())


def elevate(arguments: Sequence[str]) -> int:
    """Launch this script through Windows UAC without reading credentials."""

    from ctypes import wintypes

    class ShellExecuteInfo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]

    shell = ctypes.WinDLL("shell32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    shell.ShellExecuteExW.argtypes = [ctypes.POINTER(ShellExecuteInfo)]
    shell.ShellExecuteExW.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.GetExitCodeProcess.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    info = ShellExecuteInfo()
    info.cbSize, info.fMask = ctypes.sizeof(info), 0x40  # SEE_MASK_NOCLOSEPROCESS
    info.lpVerb, info.lpFile = "runas", sys.executable
    info.lpParameters = subprocess.list2cmdline([str(Path(__file__).resolve()), *arguments, "--elevated"])
    info.nShow = 1
    if not shell.ShellExecuteExW(ctypes.byref(info)):
        error = ctypes.get_last_error()
        if error == 1223:
            raise RuntimeError("Windows administrator approval was cancelled; no plugin files were changed")
        raise ctypes.WinError(error)
    try:
        if kernel.WaitForSingleObject(info.hProcess, 600000) != 0:
            raise RuntimeError("The elevated installer has not reported completion; do not retry while it is still open")
        code = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(info.hProcess, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return code.value
    finally:
        kernel.CloseHandle(info.hProcess)


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Staged folder containing only the two built artifacts")
    parser.add_argument("--cameo-root", type=Path, required=True, help="Existing Cameo installation with the Glue plugin")
    parser.add_argument("--jar-sha256", required=True, help="Expected SHA-256 from the successful plugin build")
    parser.add_argument("--xml-sha256", required=True, help="Expected SHA-256 from the successful plugin build")
    parser.add_argument("--campaign-source", type=Path,
                        help="Optional staged folder containing only the campaign plugin pair")
    parser.add_argument("--campaign-jar-sha256", help="Expected SHA-256 of ao-study-plugin.jar")
    parser.add_argument("--campaign-xml-sha256", help="Expected SHA-256 of the campaign plugin.xml")
    parser.add_argument("--install", action="store_true", help="Write the verified artifacts, requesting native UAC if needed")
    parser.add_argument("--elevated", action="store_true", help=argparse.SUPPRESS)
    argv = list(sys.argv[1:] if arguments is None else arguments)
    args = parser.parse_args(argv)
    try:
        if os.name != "nt" or sys.version_info < (3, 12):
            raise RuntimeError("Run this companion installer using approved Windows Python 3.12 or newer")
        args.source, args.cameo_root = args.source.absolute(), args.cameo_root.absolute()
        expected = {"glue-foundation.jar": args.jar_sha256, "plugin.xml": args.xml_sha256}
        campaign_arguments = (args.campaign_source, args.campaign_jar_sha256, args.campaign_xml_sha256)
        if (any(value is not None for value in campaign_arguments)
                and not all(value is not None for value in campaign_arguments)):
            raise ValueError("Supply --campaign-source, --campaign-jar-sha256 and --campaign-xml-sha256 together")
        campaign_expected = None
        if args.campaign_source is not None:
            args.campaign_source = args.campaign_source.absolute()
            campaign_expected = {"ao-study-plugin.jar": args.campaign_jar_sha256,
                                 "plugin.xml": args.campaign_xml_sha256}
        other_java = []
        bundles = prepare_bundles(args.source, args.cameo_root, expected, campaign_source=args.campaign_source,
                                  campaign_expected=campaign_expected, other_java=other_java)
        for destination, payloads in bundles:
            print(f"Verified {len(payloads)} plugin artifacts for {destination}", flush=True)
        if other_java:
            print("Other Java processes are outside this Cameo installation and will remain running:", flush=True)
            for pid, name, image_path in other_java:
                print(f"  {name} (PID {pid}): {image_path}", flush=True)
        if not args.install:
            print("Read-only check passed. Add --install to request the bounded update.")
            return 0
        if not is_administrator():
            if args.elevated:
                raise RuntimeError("Windows did not grant administrator access; no plugin files were changed")
            print("Windows will show its administrator prompt for Python. Enter credentials only there. "
                  f"Only the {2 * len(bundles)} verified plugin files will be installed.", flush=True)
            elevated_arguments = ["--source", str(args.source), "--cameo-root", str(args.cameo_root),
                                  "--jar-sha256", args.jar_sha256, "--xml-sha256", args.xml_sha256, "--install"]
            if args.campaign_source is not None:
                elevated_arguments.extend(["--campaign-source", str(args.campaign_source),
                    "--campaign-jar-sha256", args.campaign_jar_sha256,
                    "--campaign-xml-sha256", args.campaign_xml_sha256])
            result = elevate(elevated_arguments)
            if result:
                raise RuntimeError(f"Elevated plugin installer exited with code {result}; inspect its error before retrying")
        else:
            install(args.source, args.cameo_root, expected, campaign_source=args.campaign_source,
                    campaign_expected=campaign_expected)
        print("Glue plugin update completed. You can reopen Cameo.")
        return 0
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Plugin update stopped: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
