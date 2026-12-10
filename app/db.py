import os

from supabase import create_client

URL = os.environ["SUPABASE_URL"]


def service_client():
    # Master key. Bypasses RLS.
    return create_client(URL, os.environ["SUPABASE_SERVICE_ROLE_KEY"])
