-- Flag por empresa: incluir nome da unidade na documentação impressa.
-- Padrão: desligado. Quando ligado e houver unidade (sigla):
--   "Razão Social (Unidade)"
-- Coluna em public.clients.
alter table public.clients
  add column if not exists doc_mostrar_unidade boolean not null default false;
