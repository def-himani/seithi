-- Run in Supabase SQL Editor (once). Adjust trigger syntax if your PG version requires it.

create extension if not exists vector;

create table if not exists sources (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  url text,
  type text check (type in ('rss', 'api', 'user')),
  logo_url text,
  created_at timestamptz default now()
);

create table if not exists categories (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  slug text not null unique,
  icon text
);

insert into categories (name, slug, icon) values
  ('Latest News', 'latest', 'newspaper'),
  ('Trending', 'trending', 'flame')
on conflict (slug) do nothing;

create table if not exists genres (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  slug text not null unique
);

insert into genres (name, slug) values
  ('Technology', 'technology'),
  ('Sports', 'sports'),
  ('Finance', 'finance'),
  ('Politics', 'politics'),
  ('Health', 'health'),
  ('Science', 'science'),
  ('Entertainment', 'entertainment'),
  ('World', 'world')
on conflict (slug) do nothing;

create table if not exists articles (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  content text,
  summary text,
  url text not null unique,
  image_url text,
  source_id uuid references sources(id),
  category_id uuid references categories(id),
  genre_id uuid references genres(id),
  author text,
  published_at timestamptz,
  fetched_at timestamptz default now(),
  content_hash text unique,
  language text default 'en',
  sentiment text check (sentiment in ('positive', 'negative', 'neutral')),
  entities jsonb default '[]',
  hashtags jsonb default '[]',
  view_count integer default 0,
  embedding vector(768)
);

create index if not exists articles_embedding_ivf
  on articles using ivfflat (embedding vector_cosine_ops) with (lists = 100);

create index if not exists articles_cat_pub on articles (category_id, published_at desc);
create index if not exists articles_genre_pub on articles (genre_id, published_at desc);
create index if not exists articles_published on articles (published_at desc);

create table if not exists user_articles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade,
  title text not null,
  content text not null,
  image_url text,
  published boolean default false,
  share_token text unique default gen_random_uuid()::text,
  view_count integer default 0,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create table if not exists collections (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade,
  name text not null,
  is_default boolean default false,
  created_at timestamptz default now()
);

create table if not exists collection_articles (
  id uuid primary key default gen_random_uuid(),
  collection_id uuid references collections(id) on delete cascade,
  article_id uuid references articles(id) on delete cascade,
  user_article_id uuid references user_articles(id) on delete cascade,
  saved_at timestamptz default now()
);

create unique index if not exists uniq_collection_article
  on collection_articles (collection_id, article_id)
  where article_id is not null;

create unique index if not exists uniq_collection_user_article
  on collection_articles (collection_id, user_article_id)
  where user_article_id is not null;

create table if not exists comments (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade,
  article_id uuid references articles(id) on delete cascade,
  user_article_id uuid references user_articles(id) on delete cascade,
  content text not null,
  created_at timestamptz default now()
);

alter table collections enable row level security;
alter table collection_articles enable row level security;
alter table comments enable row level security;
alter table user_articles enable row level security;
alter table articles enable row level security;

drop policy if exists "Users manage own collections" on collections;
create policy "Users manage own collections" on collections for all using (auth.uid() = user_id);

drop policy if exists "Users manage own collection articles" on collection_articles;
create policy "Users manage own collection articles" on collection_articles for all using (
  auth.uid() = (select user_id from collections where id = collection_id)
);

drop policy if exists "Comments readable by all" on comments;
create policy "Comments readable by all" on comments for select using (true);

drop policy if exists "Users manage own comments" on comments;
create policy "Users manage own comments" on comments for insert with check (auth.uid() = user_id);

drop policy if exists "Users manage own articles" on user_articles;
create policy "Users manage own articles" on user_articles for all using (auth.uid() = user_id);

drop policy if exists "Published user articles readable" on user_articles;
create policy "Published user articles readable" on user_articles for select using (published = true);

drop policy if exists "Articles publicly readable" on articles;
create policy "Articles publicly readable" on articles for select using (true);

create or replace function public.create_default_collection()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.collections (user_id, name, is_default)
  values (new.id, 'Saved', true);
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.create_default_collection();
