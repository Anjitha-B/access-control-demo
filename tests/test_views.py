from tests.conftest import user_client


def test_alice_can_see_her_own_trip_in_the_view(alice, alice_trip):
    # Sanity check. Without it, a view that returns nothing would "pass".
    rows = (user_client(alice["token"]).table("trip_titles").select("*")
            .eq("id", alice_trip["id"]).execute().data)
    assert [r["id"] for r in rows] == [alice_trip["id"]]


def test_bob_cannot_see_alices_trips_through_the_view(alice, bob, alice_trip):
    # A view runs with its owner's rights unless security_invoker is on.
    rows = user_client(bob["token"]).table("trip_titles").select("*").execute().data
    assert [r for r in rows if r["user_id"] == alice["id"]] == []
