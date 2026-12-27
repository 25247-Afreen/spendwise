import pytest

from app import app

GOOD = {"spent_on": "2026-12-01", "category": "Food", "amount": "120", "note": "Lunch"}


@pytest.fixture
def client(tmp_path):
    app.config["DATABASE"] = str(tmp_path / "test.db")  # never touches real data
    return app.test_client()


def test_add_edit_delete(client):
    client.post("/add", data=GOOD)
    assert b"Lunch" in client.get("/?month=2026-12").data
    client.post("/edit/1", data={**GOOD, "amount": "150"})
    assert "₹150.00".encode() in client.get("/?month=2026-12").data
    client.post("/delete/1")
    assert b"Lunch" not in client.get("/?month=2026-12").data


@pytest.mark.parametrize("amount", ["-5", "0", "abc", "nan"])
def test_bad_amount_is_rejected(client, amount):
    response = client.post("/add", data={**GOOD, "amount": amount})
    assert response.status_code == 200
    assert b'class="error"' in response.data
