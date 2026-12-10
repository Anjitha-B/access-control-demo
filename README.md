# access-control-demo

A tiny API with one serious bug: any signed-in user can read and delete another user's trips by changing an ID in the request. The database has row-level security (RLS) rules that should prevent this, but the backend connects with the master key, which skips them. This repo has the bug, the two-lock fix, and tests that fail when you take the locks away. It accompanies the post "My database had security rules. They did nothing." (link coming soon).

- **Lock 1, the backend:** work out who the user is from a verified token, not from an ID they send, and filter by that.
- **Lock 2, the database:** connect as the user, not with the master key, so the RLS rules run.

## Quick start

You need Docker (running), the [Supabase CLI](https://supabase.com/docs/guides/local-development) (tested with 3.6.0) and Python 3.11+. Everything runs on your own machine, so you don't need a Supabase account.

```sh
supabase start
cp .env.example .env
supabase status -o env
```

Copy the printed values into `.env`:

| In `.env` | From `supabase status -o env` |
|---|---|
| `SUPABASE_URL` | `API_URL` |
| `SUPABASE_ANON_KEY` | `ANON_KEY` |
| `SUPABASE_SERVICE_ROLE_KEY` | `SERVICE_ROLE_KEY` |
| `DATABASE_URL` | `DB_URL` |

Then install the packages and run the tests:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make test
```

All 6 tests should pass. Deprecation warnings from the libraries are harmless. When you're finished, run `supabase stop`.

## See the bug

```sh
git checkout vulnerable && make test
```

Two tests fail: Bob reads Alice's trip, then deletes it. He signs in as himself and simply claims to be Alice. Run `git checkout main` to go back.

## See the fix

```sh
git diff vulnerable main -- app/
```

## Do the tests prove anything?

To find out, switch each lock off and see which tests fail.

| Run | Command | Bob reads via API | Bob deletes via API | Bob reads DB directly |
|---|---|---|---|---|
| `vulnerable` branch | `make test` | **FAIL** (exposed) | **FAIL** (deleted) | pass |
| `main`, both locks | `make test` | pass | pass | pass |
| `main`, Lock 1 off | `make test-no-lock1` | pass (Lock 2 held) | pass (Lock 2 held) | pass |
| `main`, RLS off | `make test-no-rls` | pass (Lock 1 held) | pass (Lock 1 held) | **FAIL** |
| `main`, both off | `make test-no-locks` | **FAIL** | **FAIL** | **FAIL** |

- **Row 1 is the bug.** The RLS rules exist, and they even stop Bob when he goes straight to the database. The API still leaks, because the master key skips them.
- **Row 3 is the proof.** With the ownership filter removed from the backend, the database still holds.

"Lock 1 off" removes only the ownership filter. The token is still verified, because Lock 2 needs to know who the user is.

<details>
<summary>Real test output (error details and warnings trimmed)</summary>

`vulnerable` branch, `make test`

```
.FF...                                                                   [100%]
FAILED tests/test_access.py::test_bob_cannot_read_alices_trip - assert 200 ==...
FAILED tests/test_access.py::test_bob_cannot_delete_alices_trip - assert 200 ...
2 failed, 4 passed, 21 warnings in 1.12s
```

`main`, `make test`

```
......                                                                   [100%]
6 passed, 23 warnings in 1.17s
```

`main`, `make test-no-lock1`

```
......                                                                   [100%]
6 passed, 23 warnings in 1.08s
```

`main`, `make test-no-rls`

```
...F..                                                                   [100%]
FAILED tests/test_access.py::test_bob_cannot_read_alices_trip_directly_from_database
1 failed, 5 passed, 23 warnings in 1.18s
```

`main`, `make test-no-locks`

```
.FFF..                                                                   [100%]
FAILED tests/test_access.py::test_bob_cannot_read_alices_trip - assert 200 ==...
FAILED tests/test_access.py::test_bob_cannot_delete_alices_trip - assert 200 ...
FAILED tests/test_access.py::test_bob_cannot_read_alices_trip_directly_from_database
3 failed, 3 passed, 21 warnings in 1.13s
```

</details>

## This is a teaching demo

The `DISABLE_LOCK_1` switch exists only to prove the tests can fail. Never put a switch like that in a real app.

Local Supabase signs tokens with ES256, so `app/auth.py` checks them against its published public key. Older projects that sign with a shared HS256 secret would need a different check.

## License

MIT
