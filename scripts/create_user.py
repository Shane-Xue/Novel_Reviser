import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server.auth import generate_user_record, parse_expiry_spec, with_expiration
from server.local_state import ensure_json_file_from_template


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python scripts/create_user.py <username> <password> [role] [expiry]")
        print("Expiry examples: 12h, 2d, 30m, 2026-04-24T12:00:00Z, none")
        raise SystemExit(1)

    username = sys.argv[1]
    password = sys.argv[2]
    role = sys.argv[3] if len(sys.argv) > 3 else "member"
    expiry_spec = sys.argv[4] if len(sys.argv) > 4 else None
    expires_at = parse_expiry_spec(expiry_spec)

    users_file = ROOT / "auth" / "users.json"
    users_template_file = ROOT / "auth" / "users_template.json"
    ensure_json_file_from_template(users_file, users_template_file)
    payload = json.loads(users_file.read_text(encoding="utf-8"))
    users = [user for user in payload["users"] if user["username"] != username]
    users.append(with_expiration(generate_user_record(username, password, role), expires_at))
    payload["users"] = users
    users_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if expires_at is None:
        print(f"Added or updated user: {username} (no expiry)")
    else:
        print(f"Added or updated user: {username} (expires at {expires_at.isoformat()})")


if __name__ == "__main__":
    main()
