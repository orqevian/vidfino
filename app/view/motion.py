"""Short content motion, respecting the Windows client-area animation setting."""
import sys


def isMotionEnabled() -> bool:
    if sys.platform != "win32":
        return True
    from ctypes import WinDLL, byref, wintypes
    enabled = wintypes.BOOL(True)
    user32 = WinDLL("user32", use_last_error=True)
    user32.SystemParametersInfoW(0x1042, 0, byref(enabled), 0)
    return bool(enabled.value)
