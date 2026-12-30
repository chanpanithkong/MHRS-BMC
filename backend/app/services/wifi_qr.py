"""ZXing / iOS / Android standards-compliant Wi-Fi QR payload builder (BR-SUP-01)."""


def _escape_wifi_field(value: str) -> str:
    escaped = value.replace("\\", "\\\\")
    for ch in (";", ",", ":", '"'):
        escaped = escaped.replace(ch, f"\\{ch}")
    return escaped


def build_wifi_qr_payload(ssid: str, password: str, security: str = "WPA") -> str:
    safe_ssid = _escape_wifi_field(ssid or "")
    safe_pass = _escape_wifi_field(password or "")
    return f"WIFI:T:{security};S:{safe_ssid};P:{safe_pass};;"
