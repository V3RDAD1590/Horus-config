"""Horus Config -- make one client-authorization key pair for a v3 onion service.

    python gen_client_auth.py <onion-name-without-.onion> <friend>

Writes  <friend>.auth          -> goes on the SERVER, in <HiddenServiceDir>/authorized_clients/
        <friend>.auth_private  -> goes to the FRIEND, in the folder his ClientOnionAuthDir names
Needs:  pip install cryptography
"""
import base64
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey


def b32(raw):
    return base64.b32encode(raw).decode("ascii").rstrip("=")


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    onion, friend = sys.argv[1].lower().removesuffix(".onion"), sys.argv[2]
    if len(onion) != 56:
        print("a v3 onion name has 56 signs (this one has %d)" % len(onion))
        return 1
    sk = X25519PrivateKey.generate()
    raw_sk = sk.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                              serialization.NoEncryption())
    raw_pk = sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    with open(friend + ".auth", "w", encoding="ascii") as fh:
        fh.write("descriptor:x25519:%s\n" % b32(raw_pk))
    with open(friend + ".auth_private", "w", encoding="ascii") as fh:
        fh.write("%s:descriptor:x25519:%s\n" % (onion, b32(raw_sk)))
    print("written: %s.auth (server) and %s.auth_private (friend; keep it secret)" % (friend, friend))
    return 0


if __name__ == "__main__":
    sys.exit(main())
