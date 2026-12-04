-- CTs: status ativo/desativado (faixa lateral verde/vermelha na listagem)
alter table public.cts add column if not exists ativo boolean not null default true;
