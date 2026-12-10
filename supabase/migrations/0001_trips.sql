create table public.trips (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null default auth.uid()
             references auth.users (id) on delete cascade,
  title      text not null check (char_length(title) between 1 and 200),
  created_at timestamptz not null default now()
);

alter table public.trips enable row level security;

create policy "read own trips"   on public.trips for select
  using ((select auth.uid()) = user_id);
create policy "insert own trips" on public.trips for insert
  with check ((select auth.uid()) = user_id);
create policy "update own trips" on public.trips for update
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
create policy "delete own trips" on public.trips for delete
  using ((select auth.uid()) = user_id);
