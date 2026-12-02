-- Campos opcionais do aluno nos documentos impressos, por turma (padrão: desligado).
-- Nome completo e CPF saem sempre.
alter table public.turmas
  add column if not exists doc_mostrar_rg         boolean not null default false,
  add column if not exists doc_mostrar_data_nasc  boolean not null default false,
  add column if not exists doc_mostrar_email      boolean not null default false;
