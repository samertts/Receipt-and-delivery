"""Cryptographic primitives for BLS-Track TOTP MFA.

TOTP follows RFC 6238 (SHA-1, 30-second steps, six digits). TOTP secrets
are encrypted with AES-256-GCM using a dedicated externally managed key.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings
from app.core.exceptions import ValidationError

_TOTP_PERIOD_SECONDS = 30
_TOTP_DIGITS = 6
_TOTP_SECRET_BYTES = 20
_AEAD_NONCE_BYTES = 12
_AEAD_CONTEXT = b"bls-track:totp-secret:v1"


def generate_totp_secret() -> str:
    """Return a 160-bit random secret encoded as unpadded Base32."""
    return base64.b32encode(secrets.token_bytes(_TOTP_SECRET_BYTES)).decode("ascii").rstrip("=")


def _decode_secret(secret: str) -> bytes:
    normalized = secret.strip().replace(" ", "").upper()
    if not normalized or any(ch not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567" for ch in normalized):
        raise ValueError("Invalid TOTP secret")
    return base64.b32decode(normalized + "=" * ((8 - len(normalized) % 8) % 8))


def _decode_encryption_key(encoded: str, *, label: str) -> bytes:
    try:
        key = base64.b64decode(encoded, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise RuntimeError(f"{label} must be Base64-encoded 32-byte key material") from exc
    if len(key) != 32:
        raise RuntimeError(f"{label} must decode to exactly 32 bytes")
    return key


def _encryption_key() -> bytes:
    encoded = settings.mfa_encryption_key.strip()
    if not encoded:
        raise RuntimeError("MFA_ENCRYPTION_KEY is required to use TOTP MFA")
    return _decode_encryption_key(encoded, label="MFA_ENCRYPTION_KEY")


def _encryption_keys() -> list[bytes]:
    """Return active key first, followed by a small bounded decryption-only key ring."""
    active = _encryption_key()
    previous_values = [
        value.strip()
        for value in settings.mfa_encryption_key_previous.split(",")
        if value.strip()
    ]
    if len(previous_values) > 2:
        raise RuntimeError("At most two previous MFA encryption keys may be configured")
    keys = [active]
    for value in previous_values:
        previous = _decode_encryption_key(value, label="MFA_ENCRYPTION_KEY_PREVIOUS")
        if previous in keys:
            raise RuntimeError("MFA encryption keys must be unique")
        keys.append(previous)
    return keys


def encrypt_totp_secret(secret: str) -> str:
    """Encrypt a Base32 TOTP secret; output is versioned and authenticated."""
    key = _encryption_key()
    nonce = secrets.token_bytes(_AEAD_NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, secret.encode("ascii"), _AEAD_CONTEXT)
    packed = b"v1" + nonce + ciphertext
    return base64.urlsafe_b64encode(packed).decode("ascii")


def decrypt_totp_secret(encrypted: str) -> str:
    """Decrypt a versioned TOTP secret and fail closed on tampering/key mismatch."""
    try:
        packed = base64.urlsafe_b64decode(encrypted.encode("ascii"))
        if len(packed) < 2 + _AEAD_NONCE_BYTES + 16 or packed[:2] != b"v1":
            raise ValueError("Unsupported encrypted TOTP secret format")
        nonce = packed[2 : 2 + _AEAD_NONCE_BYTES]
        ciphertext = packed[2 + _AEAD_NONCE_BYTES :]
        for key in _encryption_keys():
            try:
                plaintext = AESGCM(key).decrypt(nonce, ciphertext, _AEAD_CONTEXT)
            except InvalidTag:
                continue
            secret = plaintext.decode("ascii")
            _decode_secret(secret)
            return secret
        raise ValueError("No configured MFA encryption key can decrypt this secret")
    except (ValueError, UnicodeError) as exc:
        raise ValueError("Encrypted TOTP secret is invalid or cannot be decrypted") from exc


def _totp_at(secret: str, timestep: int) -> str:
    key = _decode_secret(secret)
    digest = hmac.new(key, struct.pack(">Q", timestep), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    binary = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(binary % (10**_TOTP_DIGITS)).zfill(_TOTP_DIGITS)


def matching_totp_step(
    secret: str,
    code: str,
    *,
    now: float | None = None,
    window: int = 1,
) -> int | None:
    """Return the matching time-step, or None. Caller must atomically reject replay."""
    if len(code) != _TOTP_DIGITS or not code.isascii() or not code.isdigit():
        return None
    if window < 0 or window > 1:
        raise ValueError("TOTP clock-skew window must be between 0 and 1 step")
    current_step = int((time.time() if now is None else now) // _TOTP_PERIOD_SECONDS)
    for step in range(current_step - window, current_step + window + 1):
        if step >= 0 and hmac.compare_digest(_totp_at(secret, step), code):
            return step
    return None


def generate_recovery_codes(count: int = 10) -> list[str]:
    """Generate one-time recovery codes; callers must display them only once."""
    if count < 1 or count > 20:
        raise ValueError("Recovery code count must be between 1 and 20")
    def _new_code() -> str:
        raw = secrets.token_hex(16).upper()
        return "-".join(raw[index : index + 4] for index in range(0, 32, 4))

    return [_new_code() for _ in range(count)]


def hash_recovery_code(code: str) -> str:
    from app.services.security import hash_password

    normalized = code.replace("-", "").replace(" ", "").upper()
    if len(normalized) != 32 or any(ch not in "0123456789ABCDEF" for ch in normalized):
        raise ValidationError("رمز الاسترداد غير صالح")
    return hash_password(normalized)


def verify_recovery_code(code: str, hashed_code: str) -> bool:
    from app.services.security import verify_password

    normalized = code.replace("-", "").replace(" ", "").upper()
    if len(normalized) != 32 or any(ch not in "0123456789ABCDEF" for ch in normalized):
        return False
    return verify_password(normalized, hashed_code)
