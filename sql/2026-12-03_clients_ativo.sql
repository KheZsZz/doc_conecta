-- Status da empresa: ativa (padrão) ou desativada. Exibido como faixa verde/vermelha no card.
alter table public.clients
  add column if not exists ativo boolean not null default true;
