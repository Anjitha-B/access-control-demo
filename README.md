# access-control-demo

A tiny API with one serious bug: any signed-in user can read, delete, list and create trips as another user by changing an ID in the request. The database has row-level security (RLS) rules that should prevent this, but the backend connects with the master key, which skips them. This repo has the bug, the two-lock fix, and tests that fail when you take the locks away. It accompanies the post ["My database had security rules. They never ran once."](https://figuredoutanjitha.substack.com/p/my-database-had-security-rules-they)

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

All 10 tests should pass. Deprecation warnings from the libraries are harmless. When you're finished, run `supabase stop`.

## See the bug

```sh
git checkout vulnerable && make test
```

Four tests fail: Bob reads, deletes and lists Alice's trips, and creates one in her name. He signs in as himself and simply claims to be Alice. Run `git checkout main` to go back.

## See the fix

```sh
git diff vulnerable main -- app/
```

## Do the tests prove anything?

To find out, switch each lock off and see which tests fail.

| Run | Command | Bob reads via API | Bob deletes via API | Bob lists via API | Bob creates as Alice via API | Bob reads DB directly |
|---|---|---|---|---|---|---|
| `vulnerable` branch | `make test` | **FAIL** (exposed) | **FAIL** (deleted) | **FAIL** (exposed) | **FAIL** (created) | pass |
| `main`, both locks | `make test` | pass | pass | pass | pass | pass |
| `main`, Lock 1 off | `make test-no-lock1` | pass (Lock 2 held) | pass (Lock 2 held) | pass (Lock 2 held) | pass | pass |
| `main`, RLS off | `make test-no-rls` | pass (Lock 1 held) | pass (Lock 1 held) | pass (Lock 1 held) | pass | **FAIL** |
| `main`, both off | `make test-no-locks` | **FAIL** | **FAIL** | **FAIL** | pass | **FAIL** |

- **Row 1 is the bug.** The RLS rules exist, and they even stop Bob when he goes straight to the database. The API still leaks, because the master key skips them.
- **Row 3 is the proof.** With the ownership filter removed from the backend, the database still holds.

"Lock 1 off" removes only the ownership filter. The token is still verified, because Lock 2 needs to know who the user is. That is also why creating a trip as Alice passes in every `main` run: a new trip has no filter to remove, and its owner always comes from Bob's verified token.

<details>
<summary>Real test output (error details and warnings trimmed)</summary>

`vulnerable` branch, `make test`

```
.FFFF...                                                                 [100%]
FAILED tests/test_access.py::test_bob_cannot_read_alices_trip - assert 200 ==...
FAILED tests/test_access.py::test_bob_cannot_delete_alices_trip - assert 200 ...
FAILED tests/test_access.py::test_bob_cannot_list_alices_trips - assert [{'id...
FAILED tests/test_access.py::test_bob_cannot_create_a_trip_as_alice - Asserti...
4 failed, 4 passed, 27 warnings in 1.36s
```

`main`, `make test`

```
........                                                                 [100%]
8 passed, 29 warnings in 1.23s
```

`main`, `make test-no-lock1`

```
........                                                                 [100%]
8 passed, 29 warnings in 1.20s
```

`main`, `make test-no-rls`

```
.....F..                                                                 [100%]
FAILED tests/test_access.py::test_bob_cannot_read_alices_trip_directly_from_database
1 failed, 7 passed, 29 warnings in 1.32s
```

`main`, `make test-no-locks`

```
.FFF.F..                                                                 [100%]
FAILED tests/test_access.py::test_bob_cannot_read_alices_trip - assert 200 ==...
FAILED tests/test_access.py::test_bob_cannot_delete_alices_trip - assert 200 ...
FAILED tests/test_access.py::test_bob_cannot_list_alices_trips - assert [{'id...
FAILED tests/test_access.py::test_bob_cannot_read_alices_trip_directly_from_database
4 failed, 4 passed, 27 warnings in 1.26s
```

</details>

## Views can skip RLS

A Postgres view runs with its owner's rights by default, and the owner of the table is not held back by its RLS rules. So a plain view over `trips` would let Bob read every trip, even with both locks on. The view `trip_titles` in `supabase/migrations/0002_trip_titles.sql` is created `with (security_invoker = true)`, so it runs with the caller's rights and the RLS rules apply.

`make test-view-definer` recreates the view without `security_invoker` for one run, then puts the secure version back.

If you ran `supabase start` before this view was added, run `supabase migration up` once to create it.

Normal run, `make test`:

```
..........                                                               [100%]
10 passed, 37 warnings in 1.58s
```

Without `security_invoker`, `make test-view-definer`:

```
.........F                                                               [100%]
FAILED tests/test_views.py::test_bob_cannot_see_alices_trips_through_the_view
1 failed, 9 passed, 37 warnings in 1.68s
```

Bob's view test also fails in `make test-no-rls` and `make test-no-locks`, because with RLS off nothing protects the view either.

Thanks to a Reddit commenter for pointing this out.

## This is a teaching demo

The `DISABLE_LOCK_1` switch exists only to prove the tests can fail. Never put a switch like that in a real app.

Local Supabase signs tokens with ES256, so `app/auth.py` checks them against its published public key. Older projects that sign with a shared HS256 secret would need a different check.

## License

MIT
