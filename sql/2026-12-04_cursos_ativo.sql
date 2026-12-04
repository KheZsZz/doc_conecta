-- Cursos: status ativo/desativado (faixa lateral e bloqueio de novas turmas)
alter table public.cursos add column if not exists ativo boolean not null default true;
