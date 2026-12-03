import base64
import hashlib
import logging
from typing import Any
from cryptography.fernet import Fernet, InvalidToken

logger = logging.getLogger("codepilot.crypto")

ENCRYPTION_PREFIX = "enc:v1:"


def derive_fernet_key(key_source: str) -> bytes:
    """Derive a valid 32-byte url-safe base64 Fernet key from any passphrase or existing key."""
    if not key_source:
        key_source = "codepilot-default-development-key-fallback"

    # Check if key_source is already a valid Fernet key (32 bytes base64 encoded -> 44 chars)
    try:
        raw = base64.urlsafe_b64decode(key_source)
        if len(raw) == 32:
            return key_source.encode("ascii")
    except Exception:
        pass

    # Deterministically derive 32 bytes via SHA-256 and base64 urlsafe encode
    digest = hashlib.sha256(key_source.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def _get_fernet(custom_key: str | None = None) -> Fernet:
    from .config import settings
    key_str = custom_key or settings.credential_encryption_key or settings.agent_api_key
    fernet_key = derive_fernet_key(key_str)
    return Fernet(fernet_key)


def encrypt_secret(plaintext: str | None, custom_key: str | None = None) -> str:
    """Encrypt a secret string using Fernet authenticated symmetric encryption.
    
    If the value is empty, returns empty string.
    If the value already starts with the encryption prefix, returns as-is.
    """
    if not plaintext:
        return ""
    plaintext_str = str(plaintext).strip()
    if not plaintext_str:
        return ""
    if plaintext_str.startswith(ENCRYPTION_PREFIX):
        return plaintext_str

    try:
        f = _get_fernet(custom_key)
        encrypted_bytes = f.encrypt(plaintext_str.encode("utf-8"))
        return f"{ENCRYPTION_PREFIX}{encrypted_bytes.decode('ascii')}"
    except Exception as exc:
        logger.error(f"Failed to encrypt credential: {type(exc).__name__}: {exc}")
        # Never silently store raw plaintext when encryption is expected
        raise RuntimeError("Credential encryption failed") from exc


def decrypt_secret(ciphertext: str | None, custom_key: str | None = None) -> str:
    """Decrypt a credential string.
    
    Backward compatibility:
    - If the value does not start with 'enc:v1:', it is treated as legacy plaintext
      and returned as-is without raising errors.
    - If empty, returns empty string.
    """
    if not ciphertext:
        return ""
    ciphertext_str = str(ciphertext).strip()
    if not ciphertext_str:
        return ""
    if not ciphertext_str.startswith(ENCRYPTION_PREFIX):
        # Legacy unencrypted plaintext credential
        return ciphertext_str

    token = ciphertext_str[len(ENCRYPTION_PREFIX):]
    try:
        f = _get_fernet(custom_key)
        decrypted_bytes = f.decrypt(token.encode("ascii"))
        logger.debug(
            "event=oauth_decryption_success prefix_detected=True length=%d",
            len(decrypted_bytes),
        )
        return decrypted_bytes.decode("utf-8")
    except InvalidToken:
        logger.warning("Failed to decrypt credential: invalid token or encryption key mismatch.")
        return ""
    except Exception as exc:
        logger.warning(f"Failed to decrypt credential: {type(exc).__name__}: {exc}")
        return ""


def mask_secret(secret: str | None, visible_end_chars: int = 4) -> str:
    """Return a masked representation of a secret safe for logging or display."""
    if not secret:
        return ""
    s = str(secret)
    # If encrypted, decrypt first to know actual value before masking
    if s.startswith(ENCRYPTION_PREFIX):
        s = decrypt_secret(s)
    if not s:
        return ""
    if len(s) <= visible_end_chars:
        return "***"
    return f"{'*' * (len(s) - visible_end_chars)}{s[-visible_end_chars:]}"
