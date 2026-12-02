-- Flags de documentação por empresa (padrão: desligado).
-- Centraliza opções que antes apareciam na emissão ou só na turma.
alter table public.clients
  add column if not exists doc_mostrar_unidade boolean not null default false,
  add column if not exists doc_mostrar_endereco_ct boolean not null default false;
