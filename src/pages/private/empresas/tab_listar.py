"""Aba Listar empresas."""
from __future__ import annotations

import streamlit as st

from src.config.database import supabase
from src.pages.private.empresas.helpers import mapa_grupos
from src.pages.private.empresas.modal_editar import modal_editar_empresa


def _contar_turmas(client_id: str) -> int:
    try:
        res = (
            supabase.table("turmas")
            .select("id", count="exact")
            .eq("client_id", client_id)
            .limit(1)
            .execute()
        )
        return int(res.count or 0)
    except Exception:
        return 0


def _excluir_empresa(eid: str) -> tuple[bool, str]:
    """Remove empresa se não houver turmas vinculadas."""
    try:
        n = _contar_turmas(eid)
        if n > 0:
            return (
                False,
                f"Não é possível excluir: há {n} turma(s) vinculada(s) a esta empresa.",
            )
        supabase.table("clients").delete().eq("id", eid).execute()
        return True, "Empresa excluída com sucesso."
    except Exception as e:
        return False, str(e)


@st.dialog("Excluir empresa", width="small")
def modal_excluir_empresa(eid: str, nome: str, n_turmas: int):
    if n_turmas > 0:
        st.error(
            f"Não é possível excluir **{nome}**: há **{n_turmas}** turma(s) "
            "vinculada(s). Transfira ou exclua as turmas antes."
        )
        if st.button("Fechar", use_container_width=True, key=f"close_del_{eid}"):
            st.rerun()
        return

    st.warning(
        f"Tem certeza que deseja excluir a empresa **{nome}**?\n\n"
        "Esta ação não pode ser desfeita."
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Cancelar", use_container_width=True, key=f"cancel_del_emp_{eid}"):
            st.rerun()
    with c2:
        if st.button(
            "Excluir definitivamente",
            type="primary",
            use_container_width=True,
            key=f"confirm_del_emp_{eid}",
        ):
            ok, msg = _excluir_empresa(eid)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(f"Erro ao excluir: {msg}")


def render_tab_listar(grupos: list[dict]) -> None:
    st.subheader("Empresas e Clientes")
    nomes_grupos = mapa_grupos(grupos)

    col_b1, col_b2 = st.columns([3, 1])
    with col_b1:
        busca = st.text_input(
            "Buscar",
            placeholder="Ex: KION, Indaiatuba, 42365296...",
            key="busca_empresa",
        )
    with col_b2:
        filtro_grupo_labels = ["Todos os grupos"] + [
            g.get("nome") or "" for g in grupos
        ]
        filtro_grupo = st.selectbox(
            "Grupo",
            options=filtro_grupo_labels,
            key="filtro_grupo_lista",
        )

    try:
        response = supabase.table("clients").select("*").order("name").execute()

        if response and isinstance(response.data, list) and len(response.data) > 0:
            lista = response.data

            if filtro_grupo != "Todos os grupos":
                gid = next(
                    (g["id"] for g in grupos if g.get("nome") == filtro_grupo),
                    None,
                )
                lista = [e for e in lista if e.get("grupo_id") == gid]

            if busca.strip():
                q = busca.strip().lower()
                q_digits = "".join(ch for ch in q if ch.isdigit())
                filtradas = []
                for emp in lista:
                    nome = str(emp.get("name") or "").lower()
                    unidade = str(emp.get("sigla") or "").lower()
                    cnpj = str(emp.get("cnpj") or "")
                    cnpj_digits = "".join(ch for ch in cnpj if ch.isdigit())
                    gnome = str(
                        nomes_grupos.get(emp.get("grupo_id")) or ""
                    ).lower()
                    if (
                        q in nome
                        or q in unidade
                        or q in cnpj.lower()
                        or q in gnome
                        or (q_digits and q_digits in cnpj_digits)
                    ):
                        filtradas.append(emp)
                lista = filtradas

            if not lista:
                st.info("Nenhuma empresa encontrada com esse filtro.")
            else:
                st.caption(f"Exibindo **{len(lista)}** empresa(s).")
                for emp in lista:
                    eid = emp.get("id")
                    nome = emp.get("name", "Sem Nome")
                    unidade = emp.get("sigla", "") or ""
                    cnpj = emp.get("cnpj", "")
                    endereco = emp.get("full_address", "")
                    responsavel = emp.get("responsavel", "")
                    phone = emp.get("phone", "")
                    email = emp.get("email", "")
                    grupo_id = emp.get("grupo_id")
                    gnome = nomes_grupos.get(grupo_id) if grupo_id else None

                    unidade_display = f" · {unidade}" if unidade else ""

                    with st.container(border=True):
                        col_info, col_acoes = st.columns([5, 1])

                        with col_info:
                            st.markdown(f"**{nome}**{unidade_display}")

                            detalhes = []
                            if gnome:
                                detalhes.append(f"**Grupo:** {gnome}")
                            if cnpj:
                                detalhes.append(f"**CNPJ:** {cnpj}")
                            if unidade:
                                detalhes.append(f"**Unidade:** {unidade}")
                            if responsavel:
                                detalhes.append(f"**Resp.:** {responsavel}")
                            if phone:
                                detalhes.append(f"**Tel:** {phone}")
                            if email:
                                detalhes.append(f"**E-mail:** {email}")

                            flags_on = []
                            if emp.get("doc_mostrar_unidade"):
                                flags_on.append("unidade")
                            if emp.get("doc_mostrar_endereco_ct"):
                                flags_on.append("end. CT")
                            if emp.get("doc_mostrar_rg"):
                                flags_on.append("RG")
                            if emp.get("doc_mostrar_data_nasc"):
                                flags_on.append("nasc.")
                            if emp.get("doc_mostrar_email"):
                                flags_on.append("e-mail")
                            if flags_on:
                                detalhes.append(
                                    f"**Doc:** {', '.join(flags_on)}"
                                )

                            if detalhes:
                                st.caption(" | ".join(detalhes))

                            if endereco:
                                st.caption(f"📍 {endereco}")

                        with col_acoes:
                            st.markdown(
                                "<div style='height: 10px;'></div>",
                                unsafe_allow_html=True,
                            )
                            if st.button(
                                "Editar",
                                key=f"edit_emp_{eid}",
                                help="Editar empresa",
                                use_container_width=True,
                            ):
                                modal_editar_empresa(
                                    eid,
                                    nome,
                                    unidade,
                                    cnpj,
                                    endereco,
                                    responsavel,
                                    phone,
                                    email,
                                    grupo_id,
                                    grupos,
                                    flags_doc={
                                        "doc_mostrar_unidade": bool(
                                            emp.get("doc_mostrar_unidade")
                                        ),
                                        "doc_mostrar_endereco_ct": bool(
                                            emp.get("doc_mostrar_endereco_ct")
                                        ),
                                        "doc_mostrar_rg": bool(
                                            emp.get("doc_mostrar_rg")
                                        ),
                                        "doc_mostrar_data_nasc": bool(
                                            emp.get("doc_mostrar_data_nasc")
                                        ),
                                        "doc_mostrar_email": bool(
                                            emp.get("doc_mostrar_email")
                                        ),
                                    },
                                )
                            if st.button(
                                "Excluir",
                                key=f"del_emp_{eid}",
                                icon=":material/delete:",
                                help="Excluir empresa",
                                use_container_width=True,
                            ):
                                n_turmas = _contar_turmas(str(eid))
                                modal_excluir_empresa(
                                    str(eid), nome or "Empresa", n_turmas
                                )
        else:
            st.info("ℹ️ Nenhuma empresa cadastrada no momento.")

    except Exception as e:
        st.error(f"Erro ao carregar empresas: {e}")
