import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.security import check_password


def main() -> None:
    weak = check_password("password")
    strong = check_password("Local-Test-2026!Strong")
    if weak["ok"]:
        raise SystemExit("weak password unexpectedly passed")
    if not strong["ok"]:
        raise SystemExit("strong password unexpectedly failed")
    print("password policy examples passed")


if __name__ == "__main__":
    main()
