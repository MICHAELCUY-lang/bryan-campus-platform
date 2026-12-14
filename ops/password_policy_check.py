import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.security import check_password


def main() -> None:
    weak = check_password("password", 13, False)
    strong = check_password("LocalTest2026Strong", 13, False)
    without_symbol = check_password("SecurePassword2026", 13, False)
    if weak["ok"]:
        raise SystemExit("weak password unexpectedly passed")
    if not strong["ok"]:
        raise SystemExit("strong password unexpectedly failed")
    if not without_symbol["ok"]:
        raise SystemExit("variant does not require a symbol")
    print("password policy examples passed")


if __name__ == "__main__":
    main()
