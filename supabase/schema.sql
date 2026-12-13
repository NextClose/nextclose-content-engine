-- Phase 2 : registre des packages de contenu (projet Supabase à choisir, gratuit).
create table if not exists public.content_packages (
  id uuid primary key default gen_random_uuid(),
  batch_id text unique not null,
  source_type text,
  context_tag text,
  raw_text text,
  thesis text,
  angle text,
  package jsonb not null,
  critic_score numeric,
  status text not null default 'DRAFT' check (status in ('DRAFT', 'APPROVED', 'HUMAN_REVIEW', 'PUBLISHED', 'REJECTED')),
  published_linkedin_at timestamptz,
  published_instagram_at timestamptz,
  metrics jsonb not null default '{}',
  created_at timestamptz not null default now()
);
alter table public.content_packages enable row level security;
-- Aucun accès public : seul le service_role (serveur) lit et écrit.
