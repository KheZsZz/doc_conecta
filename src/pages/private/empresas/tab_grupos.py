"""Aba de grupos empresariais."""
from __future__ import annotations

import streamlit as st

from src.config.database import supabase


@st.dialog("Excluir grupo empresarial", width="small")
def modal_excluir_grupo(gid: str, nome: str, n_empresas: int):
    st.warning(
        f"Tem certeza que deseja excluir o grupo **{nome}**?\n\n"
        f"{n_empresas} empresa(s) serão desvinculadas deste grupo "
        "(as empresas não são apagadas). Esta ação não pode ser desfeita."
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Cancelar", use_container_width=True, key=f"cancel_del_grp_{gid}"):
            st.rerun()
    with c2:
        if st.button(
            "Excluir definitivamente",
            type="primary",
            use_container_width=True,
            key=f"confirm_del_grp_{gid}",
        ):
            try:
                supabase.table("clients").update({"grupo_id": None}).eq(
                    "grupo_id", gid
                ).execute()
                supabase.table("grupos_empresariais").delete().eq("id", gid).execute()
                st.success("Grupo removido.")
                st.rerun()
            except Exception as e:
                st.error(f"Erro ao excluir: {e}")


def render_tab_grupos(grupos: list[dict]) -> None:
    st.subheader("Grupos empresariais")
    st.caption(
        "Um grupo reúne várias empresas (CNPJs) do mesmo cliente — "
        "útil para pacotes de documentação do mês/ano."
    )

    with st.form("form_novo_grupo", clear_on_submit=True):
        col_g1, col_g2 = st.columns([3, 1])
        with col_g1:
            nome_grupo = st.text_input(
                "Nome do grupo*",
                placeholder="Ex.: KION / Dematic, Braskem, Grupo Pinheiros",
            )
        with col_g2:
            st.markdown(
                "<div style='height: 28px;'></div>", unsafe_allow_html=True
            )
            criar_grupo = st.form_submit_button(
                "Criar grupo", type="primary", use_container_width=True
            )

        if criar_grupo:
            if not nome_grupo.strip():
                st.warning("Informe o nome do grupo.")
            else:
                try:
                    supabase.table("grupos_empresariais").insert(
                        {"nome": nome_grupo.strip()}
                    ).execute()
                    st.success(f"✅ Grupo **{nome_grupo.strip()}** criado.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao criar grupo: {e}")
                    st.code(
                        """
CREATE TABLE IF NOT EXISTS public.grupos_empresariais (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  nome text NOT NULL,
  created_at timestamptz DEFAULT now()
);

ALTER TABLE public.clients
  ADD COLUMN IF NOT EXISTS grupo_id uuid
  REFERENCES public.grupos_empresariais(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_clients_grupo_id ON public.clients(grupo_id);
                        """,
                        language="sql",
                    )

    st.markdown("---")

    if not grupos:
        st.info("Nenhum grupo cadastrado ainda.")
    else:
        contagem: dict[str, int] = {}
        try:
            res_cli = supabase.table("clients").select("id, grupo_id").execute()
            for c in res_cli.data or []:
                gid = c.get("grupo_id")
                if gid:
                    contagem[gid] = contagem.get(gid, 0) + 1
        except Exception:
            pass

        for g in grupos:
            gid = g.get("id")
            nome = g.get("nome") or "Sem nome"
            n_emp = contagem.get(gid, 0)

            with st.container(border=True):
                c1, c2, c3 = st.columns([4, 1, 1])
                with c1:
                    st.markdown(f"**{nome}**")
                    st.caption(f"{n_emp} empresa(s) vinculada(s)")
                with c2:
                    if st.button(
                        "Editar",
                        key=f"edit_grp_{gid}",
                        help="Renomear",
                        use_container_width=True,
                    ):
                        st.session_state[f"rename_grp_{gid}"] = True
                with c3:
                    if st.button(
                        "Excluir",
                        key=f"del_grp_{gid}",
                        icon=":material/delete:",
                        help="Excluir grupo",
                        use_container_width=True,
                    ):
                        modal_excluir_grupo(str(gid), nome, n_emp)

                if st.session_state.get(f"rename_grp_{gid}"):
                    with st.form(f"form_rename_{gid}"):
                        novo = st.text_input("Novo nome", value=nome)
                        if st.form_submit_button("Salvar nome"):
                            try:
                                supabase.table("grupos_empresariais").update(
                                    {"nome": novo.strip()}
                                ).eq("id", gid).execute()
                                st.session_state[f"rename_grp_{gid}"] = False
                                st.rerun()
                            except Exception as e:
                                st.error(f"Erro: {e}")
