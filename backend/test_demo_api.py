
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

from app.core.security import (
    create_access_token,
)

from app.core.demo_security import (
    decode_demo_token,
)


client = TestClient(app)

passed = 0


def check(name, condition):

    global passed

    if not condition:

        raise AssertionError(
            f"FAILED: {name}"
        )

    passed += 1

    print(f"[PASS] {name}")


def run_tests():

    print("\n" + "=" * 65)
    print("SMARTLENDEN - DEMO API TESTING")
    print("=" * 65)

    # 1. Backend health

    response = client.get("/api/health")

    check(
        "Backend health",
        response.status_code == 200,
    )

    # 2. Load demo profiles

    response = client.get(
        "/api/demo/profiles"
    )

    check(
        "Demo profiles endpoint",
        response.status_code == 200,
    )

    profiles = response.json()

    # 3. Profile count

    check(
        "150 dataset profiles available",
        len(profiles) == 150,
    )

    # 4. Transaction reconciliation

    total_transactions = sum(
        profile["transaction_count"]
        for profile in profiles
    )

    check(
        "8687 dataset transactions available",
        total_transactions == 8687,
    )

    first_profile = profiles[0]
    second_profile = profiles[1]

    # 5. Start demo session

    response = client.post(
        "/api/demo/start",
        json={
            "profile_id": first_profile["id"]
        },
    )

    check(
        "Demo session created",
        response.status_code == 200,
    )

    session = response.json()
    token = session["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # 6. Account type

    check(
        "Demo account type",
        session["account_type"] == "demo",
    )

    # 7. Token ownership

    payload = decode_demo_token(token)

    check(
        "Demo token profile identity",
        str(payload["profile_id"])
        == first_profile["id"],
    )

    # 8. Protected demo profile

    response = client.get(
        "/api/demo/me",
        headers=headers,
    )

    check(
        "Protected demo profile",
        response.status_code == 200
        and response.json()["id"]
        == first_profile["id"],
    )

    # 9. Financial summary

    response = client.get(
        "/api/demo/summary",
        headers=headers,
    )

    check(
        "Demo financial summary",
        response.status_code == 200,
    )

    summary = response.json()

    # 10. Financial calculation

    income = Decimal(
        summary["total_income"]
    )

    expense = Decimal(
        summary["total_expense"]
    )

    cash_flow = Decimal(
        summary["net_cash_flow"]
    )

    check(
        "Financial calculation accuracy",
        income - expense == cash_flow,
    )

    # 11. Profile transaction count

    check(
        "Profile transaction reconciliation",
        summary["transaction_count"]
        == first_profile["transaction_count"],
    )

    # 12. Unauthorized demo access

    response = client.get(
        "/api/demo/summary"
    )

    check(
        "Unauthorized demo access blocked",
        response.status_code == 401,
    )

    # 13. Invalid demo token

    response = client.get(
        "/api/demo/me",
        headers={
            "Authorization": "Bearer invalid-token"
        },
    )

    check(
        "Invalid demo token rejected",
        response.status_code == 401,
    )

    # 14. Invalid profile ID

    response = client.post(
        "/api/demo/start",
        json={
            "profile_id": str(uuid4())
        },
    )

    check(
        "Unknown demo profile rejected",
        response.status_code == 404,
    )

    # 15. Demo token cannot access personal API

    response = client.get(
        "/api/auth/me",
        headers=headers,
    )

    check(
        "Demo token blocked from personal API",
        response.status_code == 401,
    )

    # 16. Personal token cannot access demo API

    personal_token = create_access_token(
        uuid4()
    )

    response = client.get(
        "/api/demo/me",
        headers={
            "Authorization": (
                f"Bearer {personal_token}"
            )
        },
    )

    check(
        "Personal token type blocked from demo API",
        response.status_code == 401,
    )

    # 17. Switch demo profile

    response = client.post(
        "/api/demo/switch",
        headers=headers,
        json={
            "profile_id": second_profile["id"]
        },
    )

    check(
        "Demo profile switching",
        response.status_code == 200,
    )

    new_token = response.json()[
        "access_token"
    ]

    # 18. Verify switched profile

    response = client.get(
        "/api/demo/me",
        headers={
            "Authorization": f"Bearer {new_token}"
        },
    )

    check(
        "Switched profile identity verified",
        response.status_code == 200
        and response.json()["id"]
        == second_profile["id"],
    )

    # 19. Separate session identities

    new_payload = decode_demo_token(
        new_token
    )

    check(
        "Separate demo session identifiers",
        new_payload["session_id"]
        != payload["session_id"],
    )

    print("\n" + "=" * 65)
    print(f"Total tests passed: {passed}")
    print("ALL DEMO API TESTS PASSED")
    print("=" * 65)


if __name__ == "__main__":

    run_tests()
