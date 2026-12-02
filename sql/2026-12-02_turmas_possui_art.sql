-- Flag de ART por turma: força RT Andreia Freitas na documentação.
alter table public.turmas
  add column if not exists possui_art boolean not null default false;

comment on column public.turmas.possui_art is
  'Quando true, o responsável técnico da documentação é Andreia Freitas.';
