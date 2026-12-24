from __future__ import annotations

import base64
import json
import re
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC = b"BLSA"
FORMAT_VERSION = 1
NONCE_BYTES = 12
TAG_BYTES = 16
MAX_KEY_ID_BYTES = 32


class EncryptionConfigurationError(RuntimeError):
    """Encryption key material is missing or invalid."""


class EncryptedDocumentIntegrityError(RuntimeError):
    """Encrypted archive bytes or their bound metadata were modified."""


def load_keyring(serialized_keys: str, active_key_id: str) -> dict[str, bytes]:
    if not serialized_keys or not active_key_id:
        raise EncryptionConfigurationError("Administrative-order encryption keys are not configured")
    try:
        values = json.loads(serialized_keys)
    except (TypeError, json.JSONDecodeError) as exc:
        raise EncryptionConfigurationError("Encryption keyring must be a JSON object") from exc
    if not isinstance(values, dict) or active_key_id not in values:
        raise EncryptionConfigurationError("Active encryption key is missing from the keyring")

    keyring: dict[str, bytes] = {}
    for key_id, encoded_key in values.items():
        if (
            not isinstance(key_id, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", key_id)
            or not isinstance(encoded_key, str)
        ):
            raise EncryptionConfigurationError("Encryption key IDs or values are invalid")
        try:
            key = base64.b64decode(encoded_key, validate=True)
        except (ValueError, TypeError) as exc:
            raise EncryptionConfigurationError(f"Encryption key {key_id} is not valid base64") from exc
        if len(key) != 32:
            raise EncryptionConfigurationError(f"Encryption key {key_id} must decode to exactly 32 bytes")
        keyring[key_id] = key
    return keyring


def _associated_data(
    key_id_bytes: bytes,
    document_id: str,
    target_type: str,
    target_id: str,
) -> bytes:
    return b"\x00".join(
        (
            b"BLS-ADMIN-ORDER",
            bytes([FORMAT_VERSION]),
            key_id_bytes,
            document_id.encode("utf-8"),
            target_type.encode("utf-8"),
            target_id.encode("utf-8"),
        )
    )


def encrypt_document(
    plaintext: bytes,
    *,
    document_id: str,
    target_type: str,
    target_id: str,
    serialized_keys: str,
    active_key_id: str,
) -> tuple[bytes, str]:
    if not plaintext:
        raise EncryptedDocumentIntegrityError("Cannot encrypt an empty administrative document")
    keyring = load_keyring(serialized_keys, active_key_id)
    key_id_bytes = active_key_id.encode("ascii")
    if not 1 <= len(key_id_bytes) <= MAX_KEY_ID_BYTES:
        raise EncryptionConfigurationError("Active encryption key ID length is invalid")

    nonce = secrets.token_bytes(NONCE_BYTES)
    header = MAGIC + bytes([FORMAT_VERSION, len(key_id_bytes)]) + key_id_bytes + nonce
    aad = _associated_data(key_id_bytes, document_id, target_type, target_id)
    ciphertext = AESGCM(keyring[active_key_id]).encrypt(nonce, plaintext, aad)
    return header + ciphertext, active_key_id


def decrypt_document(
    envelope: bytes,
    *,
    document_id: str,
    target_type: str,
    target_id: str,
    serialized_keys: str,
    active_key_id: str,
) -> bytes:
    minimum_size = len(MAGIC) + 2 + 1 + NONCE_BYTES + TAG_BYTES
    if len(envelope) < minimum_size or not envelope.startswith(MAGIC):
        raise EncryptedDocumentIntegrityError("Encrypted archive header is invalid")

    version = envelope[len(MAGIC)]
    key_id_length = envelope[len(MAGIC) + 1]
    if version != FORMAT_VERSION or not 1 <= key_id_length <= MAX_KEY_ID_BYTES:
        raise EncryptedDocumentIntegrityError("Encrypted archive format is unsupported")

    key_id_start = len(MAGIC) + 2
    key_id_end = key_id_start + key_id_length
    nonce_end = key_id_end + NONCE_BYTES
    if len(envelope) < nonce_end + TAG_BYTES:
        raise EncryptedDocumentIntegrityError("Encrypted archive is truncated")

    try:
        key_id_bytes = envelope[key_id_start:key_id_end]
        key_id = key_id_bytes.decode("ascii")
    except UnicodeDecodeError as exc:
        raise EncryptedDocumentIntegrityError("Encrypted archive key ID is invalid") from exc

    keyring = load_keyring(serialized_keys, active_key_id)
    key = keyring.get(key_id)
    if key is None:
        raise EncryptionConfigurationError(
            f"Encryption key {key_id} is required to decrypt this archive document"
        )

    nonce = envelope[key_id_end:nonce_end]
    ciphertext = envelope[nonce_end:]
    aad = _associated_data(key_id_bytes, document_id, target_type, target_id)
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, aad)
    except InvalidTag as exc:
        raise EncryptedDocumentIntegrityError(
            "Encrypted archive authentication failed"
        ) from exc
