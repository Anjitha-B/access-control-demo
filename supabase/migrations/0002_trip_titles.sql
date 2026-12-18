-- security_invoker: the view runs with the caller's rights, so the trips RLS rules apply.
create view public.trip_titles with (security_invoker = true) as
  select id, user_id, title from public.trips;

grant select on public.trip_titles to authenticated;
