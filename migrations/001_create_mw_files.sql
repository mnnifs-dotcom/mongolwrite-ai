create table if not exists mw_files (
  path text primary key,
  content text not null,
  version bigint not null default 1,
  updated_at timestamptz not null default now()
);
