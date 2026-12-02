"""md5crypt.py - pure-Python MD5-crypt ($1$salt$hash) implementation."""
import hashlib

_ITOA64 = "./0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def _to64(value, n):
    out = []
    for _ in range(n):
        out.append(_ITOA64[value & 0x3F])
        value >>= 6
    return "".join(out)


def md5_crypt(password, salt, magic="$1$"):
    pw = password.encode("utf-8")
    salt_b = salt.encode("utf-8")

    ctx1 = hashlib.md5()
    ctx1.update(pw)
    ctx1.update(magic.encode("utf-8"))
    ctx1.update(salt_b)

    ctx2 = hashlib.md5()
    ctx2.update(pw)
    ctx2.update(salt_b)
    ctx2.update(pw)
    mixed = ctx2.digest()

    remaining = len(pw)
    while remaining > 0:
        ctx1.update(mixed[: min(16, remaining)])
        remaining -= 16

    bit_count = len(pw)
    while bit_count:
        ctx1.update(b"\x00" if bit_count & 1 else pw[0:1])
        bit_count >>= 1

    digest = ctx1.digest()
    for i in range(1000):
        ctx = hashlib.md5()
        ctx.update(pw if i & 1 else digest)
        if i % 3:
            ctx.update(salt_b)
        if i % 7:
            ctx.update(pw)
        ctx.update(digest if i & 1 else pw)
        digest = ctx.digest()

    b = digest
    encoded = (
        _to64((b[0] << 16) | (b[6] << 8) | b[12], 4)
        + _to64((b[1] << 16) | (b[7] << 8) | b[13], 4)
        + _to64((b[2] << 16) | (b[8] << 8) | b[14], 4)
        + _to64((b[3] << 16) | (b[9] << 8) | b[15], 4)
        + _to64((b[4] << 16) | (b[10] << 8) | b[5], 4)
        + _to64(b[11], 2)
    )
    return f"{magic}{salt}${encoded}"


def verify(password, full_hash):
    parts = full_hash.split("$")
    if len(parts) < 4 or parts[1] != "1":
        return False
    salt = parts[2]
    try:
        return md5_crypt(password, salt) == full_hash
    except Exception:
        return False
