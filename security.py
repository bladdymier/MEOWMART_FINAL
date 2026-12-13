"""Password hashing. Also reads the scrypt hashes written by the old Flask version."""
import hashlib
import hmac
import os


class PasswordHasher:
    ITERATIONS = 200_000

    @classmethod
    def hash(cls, password):
        salt = os.urandom(16).hex()
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), cls.ITERATIONS).hex()
        return "pbkdf2:%d$%s$%s" % (cls.ITERATIONS, salt, digest)

    @classmethod
    def verify(cls, stored, password):
        try:
            method, salt, expected = stored.split("$")
            kind, *params = method.split(":")
            if kind == "pbkdf2":
                got = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(params[0])).hex()
            elif kind == "scrypt":
                n, r, p = (int(x) for x in params)
                got = hashlib.scrypt(password.encode(), salt=salt.encode(), n=n, r=r, p=p,
                                     maxmem=132 * n * r * p).hex()
            else:
                return False
        except (ValueError, TypeError):
            return False
        return hmac.compare_digest(got, expected)
