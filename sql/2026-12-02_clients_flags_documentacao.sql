-- Flags de documentação por empresa (padrão: desligado).
-- Centraliza opções que antes ficavam na turma ou só na emissão.
-- Nome completo e CPF do aluno sempre saem nos documentos.
alter table public.clients
  add column if not exists doc_mostrar_unidade      boolean not null default false,
  add column if not exists doc_mostrar_endereco_ct  boolean not null default false,
  add column if not exists doc_mostrar_rg           boolean not null default false,
  add column if not exists doc_mostrar_data_nasc    boolean not null default false,
  add column if not exists doc_mostrar_email        boolean not null default false,
  add column if not exists possui_art               boolean not null default false;

comment on column public.clients.doc_mostrar_unidade is
  'Quando true e houver unidade (sigla), documentos usam "Razão Social (Unidade)".';
comment on column public.clients.doc_mostrar_endereco_ct is
  'Quando true, endereço do CT aparece abaixo da modalidade nos certificados.';
comment on column public.clients.doc_mostrar_rg is
  'Quando true, RG do aluno aparece na documentação impressa.';
comment on column public.clients.doc_mostrar_data_nasc is
  'Quando true, data de nascimento do aluno aparece na documentação impressa.';
comment on column public.clients.doc_mostrar_email is
  'Quando true, e-mail do aluno aparece na documentação impressa.';
comment on column public.clients.possui_art is
  'Quando true, o responsável técnico da documentação é forçado para Andreia Freitas (ART).';
