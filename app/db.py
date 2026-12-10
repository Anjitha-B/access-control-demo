import os

from supabase import create_client

URL = os.environ["SUPABASE_URL"]


def user_client(token: str):
    # Normal (anon) key + the user's token, so RLS applies.
    client = create_client(URL, os.environ["SUPABASE_ANON_KEY"])
    client.postgrest.auth(token)
    return client
