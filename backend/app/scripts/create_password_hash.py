from __future__ import annotations

import getpass

from app.core.security import hash_password


def main() -> None:
    first = getpass.getpass("Nova senha: ")
    second = getpass.getpass("Repita a senha: ")
    if first != second:
        raise SystemExit("As senhas não conferem.")
    if len(first) < 10:
        raise SystemExit("Use pelo menos 10 caracteres.")
    print("\nAPP_PASSWORD_HASH=" + hash_password(first))


if __name__ == "__main__":
    main()
