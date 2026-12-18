import os
import time
import uuid

import jwt
import psycopg
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()  # must run before the app is imported

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

URL = os.environ["SUPABASE_URL"]


class Token(str):
    # Keeps tokens out of pytest's failure output.
    def __repr__(self):
        return "[hidden]"


def user_client(token):
    # Public key + a user's token: what any browser could do without our backend.
    c = create_client(URL, os.environ["SUPABASE_ANON_KEY"])
    c.postgrest.auth(token)
    return c


def as_user(u):
    # Proof (token) and claim (user_id) together, so requests fit both branches.
    return {"headers": {"Authorization": f"Bearer {u['token']}"},
            "params": {"user_id": u["id"]}}


def forge_token(sub, kid):
    # Looks like a real token, right down to the key ID, but signed with our own key.
    claims = {"sub": sub, "aud": "authenticated", "exp": int(time.time()) + 3600}
    return jwt.encode(claims, ec.generate_private_key(ec.SECP256R1()),
                      algorithm="ES256", headers={"kid": kid})


def make_user(name):
    # The service role key is used here for test setup only.
    admin = create_client(URL, os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    email, password = f"{name}-{uuid.uuid4()}@example.com", str(uuid.uuid4())
    user = admin.auth.admin.create_user(
        {"email": email, "password": password, "email_confirm": True}).user
    try:
        session = create_client(URL, os.environ["SUPABASE_ANON_KEY"]).auth \
            .sign_in_with_password({"email": email, "password": password}).session
        yield {"id": user.id, "token": Token(session.access_token)}
    finally:
        admin.auth.admin.delete_user(user.id)  # their trips are deleted too


@pytest.fixture(scope="session")
def alice():
    yield from make_user("alice")


@pytest.fixture(scope="session")
def bob():
    yield from make_user("bob")


@pytest.fixture
def alice_trip(alice):
    return (user_client(alice["token"]).table("trips")
            .insert({"title": "Alice's trip"}).execute().data[0])


@pytest.fixture
def client():
    return TestClient(app)


def set_view_security_invoker(on):
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute(f"create or replace view public.trip_titles "
                     f"with (security_invoker = {str(on).lower()}) as "
                     f"select id, user_id, title from public.trips")


def set_rls(state):
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute(f"alter table public.trips {state} row level security")


@pytest.fixture(scope="session", autouse=True)
def rls_toggle():
    if os.getenv("RLS") != "off":
        yield
        return
    set_rls("disable")
    try:
        yield
    finally:
        set_rls("enable")


@pytest.fixture(scope="session", autouse=True)
def view_toggle():
    if os.getenv("VIEW") != "definer":
        yield
        return
    set_view_security_invoker(False)
    try:
        yield
    finally:
        set_view_security_invoker(True)
