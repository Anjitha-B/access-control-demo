import jwt

from tests.conftest import as_user, forge_token, user_client


def test_alice_can_read_her_own_trip(client, alice, alice_trip):
    # Sanity check. Without it, an app that returns 404 for everything would "pass".
    r = client.get(f"/trips/{alice_trip['id']}", **as_user(alice))
    assert r.status_code == 200


def test_bob_cannot_read_alices_trip(client, alice, bob, alice_trip):
    # Bob sends his own token but claims to be Alice.
    r = client.get(f"/trips/{alice_trip['id']}",
                   headers={"Authorization": f"Bearer {bob['token']}"},
                   params={"user_id": alice["id"]})
    assert r.status_code == 404


def test_bob_cannot_delete_alices_trip(client, alice, bob, alice_trip):
    r = client.delete(f"/trips/{alice_trip['id']}",
                      headers={"Authorization": f"Bearer {bob['token']}"},
                      params={"user_id": alice["id"]})
    assert r.status_code == 404
    still_there = client.get(f"/trips/{alice_trip['id']}", **as_user(alice))
    assert still_there.status_code == 200


def test_bob_cannot_list_alices_trips(client, alice, bob, alice_trip):
    r = client.get("/trips",
                   headers={"Authorization": f"Bearer {bob['token']}"},
                   params={"user_id": alice["id"]})
    assert r.status_code == 200
    assert [t for t in r.json() if t["user_id"] == alice["id"]] == []


def test_bob_cannot_create_a_trip_as_alice(client, alice, bob):
    r = client.post("/trips", json={"title": "Bob's trip"},
                    headers={"Authorization": f"Bearer {bob['token']}"},
                    params={"user_id": alice["id"]})
    assert r.status_code == 201
    assert r.json()["user_id"] == bob["id"]


def test_bob_cannot_read_alices_trip_directly_from_database(bob, alice_trip):
    # Skips the backend entirely, like a browser holding the public key could.
    # Only Lock 2 (RLS) protects this path.
    rows = (user_client(bob["token"]).table("trips").select("*")
            .eq("id", alice_trip["id"]).execute().data)
    assert rows == []


def test_missing_token_is_rejected(client, alice_trip):
    # 422 is only for the vulnerable branch, which has no auth at all.
    r = client.get(f"/trips/{alice_trip['id']}")
    assert r.status_code in (401, 422)


def test_forged_token_is_rejected(client, alice, alice_trip):
    # Claims to be Alice, but is signed with a key we generated ourselves.
    kid = jwt.get_unverified_header(alice["token"])["kid"]
    token = forge_token(sub=alice["id"], kid=kid)
    r = client.get(f"/trips/{alice_trip['id']}",
                   headers={"Authorization": f"Bearer {token}"})
    assert r.status_code in (401, 422)
