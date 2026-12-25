"""Authenticated encryption for administrative-order archive blobs."""

from __future__ import annotations

import base64
import binascii
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_MAGIC = b"BLSAEG1"


def is_encrypted_archive(payload: bytes) -> bool:
    return payload.startswith(_MAGIC)


_NONCE_BYTES = 12
_AAD_PREFIX = b"bls-track:administrative-order:v1:"


class ArchiveEncryptionError(RuntimeError):
    """Archive encryption configuration or ciphertext is invalid."""


def _key_from_config(encoded_key: str) -> bytes:
    if not encoded_key:
        raise ArchiveEncryptionError("Archive encryption key is not configured")
    try:
        key = base64.b64decode(encoded_key.encode("ascii"), altchars=b"-_", validate=True)
    except (UnicodeEncodeError, binascii.Error, ValueError) as exc:
        raise ArchiveEncryptionError("Archive encryption key must be URL-safe base64") from exc
    if len(key) != 32:
        raise ArchiveEncryptionError("Archive encryption key must decode to exactly 32 bytes")
    return key


def encrypt_archive_bytes(payload: bytes, *, encoded_key: str, storage_name: str) -> bytes:
    key = _key_from_config(encoded_key)
    nonce = os.urandom(_NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, payload, _AAD_PREFIX + storage_name.encode("utf-8"))
    return _MAGIC + nonce + ciphertext


def decrypt_archive_bytes(payload: bytes, *, encoded_key: str, storage_name: str) -> bytes:
    key = _key_from_config(encoded_key)
    if not payload.startswith(_MAGIC) or len(payload) < len(_MAGIC) + _NONCE_BYTES + 16:
        raise ArchiveEncryptionError("Archive ciphertext header is invalid")
    nonce_start = len(_MAGIC)
    nonce = payload[nonce_start : nonce_start + _NONCE_BYTES]
    ciphertext = payload[nonce_start + _NONCE_BYTES :]
    try:
        return AESGCM(key).decrypt(
            nonce, ciphertext, _AAD_PREFIX + storage_name.encode("utf-8")
        )
    except InvalidTag as exc:
        raise ArchiveEncryptionError("Archive ciphertext authentication failed") from exc
