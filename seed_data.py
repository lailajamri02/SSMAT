"""
seed_data.py
============
Populates the SSMAT database with realistic sample data for testing.

Run AFTER the app has been launched at least once (which creates the DB
schema and the Manager account via the setup wizard).

Usage:
    python seed_data.py

What it creates:
  - 4 sample staff accounts
  - 12 sample shift schedules (3 per staff member)
  - 8 sample payroll records (2 per staff member)
  - Several sample audit log entries

All passwords are set to:  Staff@2024
(change them via the app after seeding)
"""

import sys
from pathlib import Path

# Make sure the project root is importable
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from core import database as db
from core import auth

def main():
    # ── Ensure DB exists ──────────────────────────────────────────────
    db.initialise_schema()
    print(f"Database: {db.DB_PATH}\n")

    manager_role = db.get_role_by_name("Manager")
    staff_role   = db.get_role_by_name("Staff")

    if not manager_role or not staff_role:
        print("ERROR: Roles not found. Run the app first to create the schema.")
        sys.exit(1)

    # ── Staff accounts ────────────────────────────────────────────────
    staff_pw = auth.hash_password("Staff@2024")

    staff_members = [
        dict(username="alice.tan",   full_name="Alice Tan",
             email="alice@company.com",   phone="012-3456789",
             department="Sales"),
        dict(username="bob.lim",     full_name="Bob Lim",
             email="bob@company.com",     phone="012-9876543",
             department="Operations"),
        dict(username="carol.wong",  full_name="Carol Wong",
             email="carol@company.com",   phone="013-1112233",
             department="HR"),
        dict(username="david.ng",    full_name="David Ng",
             email="david@company.com",   phone="014-5556677",
             department="IT"),
    ]

    created_ids = []
    for s in staff_members:
        existing = db.get_user_by_username(s["username"])
        if existing:
            print(f"  Skipping {s['username']} (already exists, id={existing['id']})")
            created_ids.append(existing["id"])
            continue
        uid = db.create_user(
            username=s["username"],
            password_hash=staff_pw,
            full_name=s["full_name"],
            role_id=staff_role["id"],
            email=s["email"],
            phone=s["phone"],
            department=s["department"],
        )
        created_ids.append(uid)
        print(f"  Created staff: {s['full_name']} ({s['username']}) → id={uid}")

    # Find a manager to use as created_by
    all_users = db.get_all_users()
    manager_user = next(
        (u for u in all_users if u["role_name"] == "Manager"), None
    )
    if not manager_user:
        print("\nWARNING: No Manager account found. Skipping schedules/payroll.")
        print("Run the app first and complete the setup wizard.")
        return

    mgr_id = manager_user["id"]
    print(f"\nUsing manager '{manager_user['username']}' (id={mgr_id}) as created_by\n")

    # ── Schedules ─────────────────────────────────────────────────────
    from datetime import date, timedelta

    schedule_templates = [
        # (date_offset_days, shift_start, shift_end, notes)
        (-7,  "09:00", "17:00", "Regular shift"),
        (0,   "09:00", "13:00", "Half day"),
        (7,   "14:00", "22:00", "Evening shift"),
    ]

    for uid in created_ids:
        for offset, start, end, notes in schedule_templates:
            sched_date = (date.today() + timedelta(days=offset)).isoformat()
            db.upsert_schedule(
                None, uid, sched_date, start, end, notes, mgr_id
            )
    print(f"Created {len(created_ids) * len(schedule_templates)} schedule entries")

    # ── Payroll ───────────────────────────────────────────────────────
    payroll_periods = [
        # (period, salary, allowances, deductions)
        ("2024-05", 4500.00, 500.00, 300.00),
        ("2024-06", 4500.00, 600.00, 300.00),
    ]

    for uid in created_ids:
        for period, salary, allow, deduct in payroll_periods:
            db.upsert_payroll(
                None, uid, period, salary, allow, deduct,
                "Regular monthly payroll", mgr_id
            )
    print(f"Created {len(created_ids) * len(payroll_periods)} payroll entries")

    # ── Sample log entries ────────────────────────────────────────────
    sample_logs = [
        ("LOGIN_OK",    "Sample login event for audit demonstration", mgr_id),
        ("SCHEDULE_EDIT", "Seed script created sample schedules",     mgr_id),
        ("PAYROLL_EDIT",  "Seed script created sample payroll",       mgr_id),
    ]
    for event, detail, uid in sample_logs:
        db.add_log(event, detail, user_id=uid)
    print(f"Created {len(sample_logs)} sample log entries")

    print("\n✅  Seed data complete!")
    print("\nSample staff credentials:")
    print("  Username: alice.tan   Password: Staff@2024")
    print("  Username: bob.lim    Password: Staff@2024")
    print("  Username: carol.wong Password: Staff@2024")
    print("  Username: david.ng   Password: Staff@2024")
    print("\n⚠️  Change these passwords after testing.")


if __name__ == "__main__":
    main()
