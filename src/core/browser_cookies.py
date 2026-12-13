from __future__ import annotations

import os
import sys

from yt_dlp.cookies import SUPPORTED_BROWSERS as _YTDLP_BROWSERS

SUPPORTED_COOKIE_BROWSERS: tuple[str, ...] = (
    "chrome",
    "firefox",
    "edge",
    "opera",
    "opera gx",
    "brave",
    "vivaldi",
    "yandex",
    "safari",
    "chromium",
    "waterfox",
    "librewolf",
    "zen",
    "floorp",
    "arc",
    "thorium",
    "whale",
)

_FORK_DEFINITIONS: dict[str, tuple[str, dict[str, str]]] = {
    "opera gx": (
        "opera",
        {
            "win32": r"%APPDATA%\Opera Software\Opera GX Stable",
            "darwin": "~/Library/Application Support/com.operasoftware.OperaGX",
            "linux": "~/.config/opera-gx",
        },
    ),
    "yandex": (
        "chrome",
        {
            "win32": r"%LOCALAPPDATA%\Yandex\YandexBrowser\User Data",
            "darwin": "~/Library/Application Support/Yandex/YandexBrowser",
            "linux": "~/.config/yandex-browser",
        },
    ),
    "waterfox": (
        "firefox",
        {
            "win32": r"%APPDATA%\Waterfox",
            "darwin": "~/Library/Application Support/Waterfox",
            "linux": "~/.waterfox",
        },
    ),
    "librewolf": (
        "firefox",
        {
            "win32": r"%APPDATA%\librewolf",
            "darwin": "~/Library/Application Support/librewolf",
            "linux": "~/.librewolf",
        },
    ),
    "zen": (
        "firefox",
        {
            "win32": r"%APPDATA%\zen",
            "darwin": "~/Library/Application Support/zen",
            "linux": "~/.zen",
        },
    ),
    "floorp": (
        "firefox",
        {
            "win32": r"%APPDATA%\Floorp",
            "darwin": "~/Library/Application Support/Floorp",
            "linux": "~/.floorp",
        },
    ),
    "arc": (
        "chrome",
        {
            "win32": r"%LOCALAPPDATA%\Packages\TheBrowserCompany.Arc_ttt1ap7aakyb4\LocalCache\Local\Arc\User Data",
            "darwin": "~/Library/Application Support/Arc/User Data",
        },
    ),
    "thorium": (
        "chrome",
        {
            "win32": r"%LOCALAPPDATA%\Thorium\User Data",
            "darwin": "~/Library/Application Support/Thorium",
            "linux": "~/.config/thorium",
        },
    ),
}


def _platform_key() -> str:
    if sys.platform in ("win32", "cygwin"):
        return "win32"
    if sys.platform == "darwin":
        return "darwin"
    return "linux"


def _has_chromium_cookies(profile_dir: str) -> bool:
    return any(
        os.path.isfile(os.path.join(profile_dir, rel))
        for rel in (os.path.join("Network", "Cookies"), "Cookies")
    )


def _resolve_chromium_profile(user_data_dir: str) -> str:
    default_dir = os.path.join(user_data_dir, "Default")
    if _has_chromium_cookies(default_dir):
        return default_dir
    if os.path.isdir(user_data_dir):
        for entry in sorted(os.listdir(user_data_dir)):
            candidate = os.path.join(user_data_dir, entry)
            if os.path.isdir(candidate) and _has_chromium_cookies(candidate):
                return candidate
    return default_dir


def resolve_cookies_from_browser(browser: str | None) -> tuple[str, ...] | None:
    if not browser:
        return None
    name = browser.strip().lower()
    if not name:
        return None
    if name in _YTDLP_BROWSERS:
        return (name,)
    fork = _FORK_DEFINITIONS.get(name)
    if not fork:
        return (name,)
    engine, platform_paths = fork
    raw_path = platform_paths.get(_platform_key())
    if not raw_path:
        return (engine,)
    base_dir = os.path.expanduser(os.path.expandvars(raw_path))
    profile = _resolve_chromium_profile(base_dir) if engine == "chrome" else base_dir
    return (engine, profile)
