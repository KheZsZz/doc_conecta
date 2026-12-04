-- Conteúdo programático (verso do certificado) por curso + variantes
CREATE TABLE IF NOT EXISTS public.conteudos_programaticos (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  curso_id uuid NOT NULL REFERENCES public.cursos(id) ON DELETE CASCADE,
  carga_horaria text,
  modalidade text,
  nivel text,
  titulo text,
  html_conteudo text NOT NULL,
  ativo boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_conteudos_programaticos_curso
  ON public.conteudos_programaticos (curso_id);

COMMENT ON TABLE public.conteudos_programaticos IS
  'Verso do certificado: HTML por curso, opcionalmente filtrado por carga/modalidade/nivel';
COMMENT ON COLUMN public.conteudos_programaticos.carga_horaria IS
  'NULL = qualquer carga; senao compara o numero de horas (ex.: 8)';
COMMENT ON COLUMN public.conteudos_programaticos.modalidade IS
  'NULL = qualquer modalidade';
COMMENT ON COLUMN public.conteudos_programaticos.nivel IS
  'NULL = qualquer nivel';
