-- Conteúdo programático (PDF no verso do certificado)
-- Variantes por curso + carga + modalidade + nível.
-- Rode no SQL Editor do Supabase antes de testar a branch.

CREATE TABLE IF NOT EXISTS public.conteudos_programaticos (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  curso_id uuid NOT NULL REFERENCES public.cursos(id) ON DELETE CASCADE,
  -- NULL = aplica a qualquer valor daquele eixo
  carga_horaria text,
  modalidade text,
  nivel text,
  pdf_url text NOT NULL,
  pdf_path text,
  nome_arquivo text,
  ativo boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_conteudos_programaticos_curso
  ON public.conteudos_programaticos (curso_id);

CREATE INDEX IF NOT EXISTS idx_conteudos_programaticos_ativos
  ON public.conteudos_programaticos (curso_id, ativo)
  WHERE ativo = true;

COMMENT ON TABLE public.conteudos_programaticos IS
  'PDF de verso do certificado. Match: curso + carga + modalidade + nível (NULL = curinga).';

COMMENT ON COLUMN public.conteudos_programaticos.carga_horaria IS
  'Ex.: "8 Horas" ou "8". Comparação pelo número de horas. NULL = qualquer carga.';

COMMENT ON COLUMN public.conteudos_programaticos.modalidade IS
  'Ex.: Presencial, EAD. NULL = qualquer modalidade.';

COMMENT ON COLUMN public.conteudos_programaticos.nivel IS
  'Ex.: Formação, Reciclagem. NULL = qualquer nível.';

-- Storage (rode se o bucket ainda não existir):
-- insert into storage.buckets (id, name, public)
-- values ('conteudos-programaticos', 'conteudos-programaticos', true)
-- on conflict (id) do nothing;
--
-- Policies típicas (ajuste se o projeto já usa auth do Supabase de outro jeito):
-- CREATE POLICY "cp_public_read" ON storage.objects FOR SELECT
--   USING (bucket_id = 'conteudos-programaticos');
-- CREATE POLICY "cp_auth_write" ON storage.objects FOR INSERT
--   WITH CHECK (bucket_id = 'conteudos-programaticos');
-- CREATE POLICY "cp_auth_update" ON storage.objects FOR UPDATE
--   USING (bucket_id = 'conteudos-programaticos');
-- CREATE POLICY "cp_auth_delete" ON storage.objects FOR DELETE
--   USING (bucket_id = 'conteudos-programaticos');
