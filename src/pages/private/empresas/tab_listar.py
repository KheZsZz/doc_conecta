"""Aba Listar empresas."""
from __future__ import annotations

import html

import streamlit as st

from src.config.database import supabase
from src.pages.private.empresas.helpers import mapa_grupos
from src.pages.private.empresas.modal_editar import modal_editar_empresa


_ICO = {
    "empresa": "M12 7V3H2v18h20V7H12zM6 19H4v-2h2v2zm0-4H4v-2h2v2zm0-4H4V9h2v2zm0-4H4V5h2v2zm4 12H8v-2h2v2zm0-4H8v-2h2v2zm0-4H8V9h2v2zm0-4H8V5h2v2zm10 12h-8v-2h2v-2h-2v-2h2v-2h-2V9h8v10zm-2-8h-2v2h2v-2zm0 4h-2v2h2v-2z",
    "grupo": "M12 12.75c1.63 0 3.07.39 4.24.9 1.08.48 1.76 1.56 1.76 2.73V18H6v-1.61c0-1.18.68-2.26 1.76-2.73 1.17-.52 2.61-.91 4.24-.91zM4 13c1.1 0 2-.9 2-2 0-1.1-.9-2-2-2s-2 .9-2 2c0 1.1.9 2 2 2zm1.13 1.1c-.37-.06-.74-.1-1.13-.1-.99 0-1.93.21-2.78.58C.48 14.9 0 15.62 0 16.43V18h4.5v-1.61c0-.83.23-1.61.63-2.29zM20 13c1.1 0 2-.9 2-2 0-1.1-.9-2-2-2s-2 .9-2 2c0 1.1.9 2 2 2zm4 3.43c0-.81-.48-1.53-1.22-1.85-.85-.37-1.79-.58-2.78-.58-.39 0-.76.04-1.13.1.4.68.63 1.46.63 2.29V18H24v-1.57zM12 6c1.66 0 3 1.34 3 3 0 1.66-1.34 3-3 3s-3-1.34-3-3c0-1.66 1.34-3 3-3z",
    "cnpj": "M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z",
    "endereco": "M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z",
}

_CSS_EMPRESA = """
<style>
  .ec { display:flex; flex-direction:column; gap:.42rem; padding:.2rem 0; }
  .ec-l { display:flex; align-items:flex-start; gap:.6rem; line-height:1.35; min-width:0; }
  .ec-l svg { flex:0 0 auto; margin-top:.12rem; opacity:.65; }
  .ec-nome { font-weight:700; font-size:1.05rem; }
  .ec-un { font-weight:500; opacity:.65; font-size:.9rem; margin-left:.35rem; }
  .ec-cnpj { font-variant-numeric:tabular-nums; opacity:.9; }
  .ec-end { opacity:.75; font-size:.9rem; }
  .ec-vazio { opacity:.4; font-style:italic; }
  .ec-grupo { opacity:.85; font-weight:600; }
  .ec-sep { opacity:.5; margin:0 .3rem; }
  /* faixa de 8px na borda direita: verde = ativa, vermelha = desativada */
  [class*="st-key-emp_card_"] { padding-right:8px !important; }
  [class*="st-key-emp_card_on_"] { box-shadow: inset -8px 0 0 #1e7e34; }
  [class*="st-key-emp_card_off_"] { box-shadow: inset -8px 0 0 #c0392b; }
  [class*="st-key-emp_card_off_"] .ec-nome, [class*="st-key-emp_card_off_"] .ec-cnpj,
  [class*="st-key-emp_card_off_"] .ec-end, [class*="st-key-emp_card_off_"] .ec-grupo { opacity:.6; }
  /* botões afastados da faixa lateral */
  [class*="st-key-emp_card_"] [data-testid="stColumn"]:last-child { padding:.3rem calc(8px + .9rem) .3rem .6rem; }
  /* sombra + animação (padrão das demais telas), sem corte pelo card */
  [class*="st-key-emp_card_"] .stButton > button {
    transition: transform .15s ease, box-shadow .2s ease, filter .15s ease, background-color .15s ease !important;
    box-shadow: 0 1px 3px rgba(0,0,0,.12);
  }
  [class*="st-key-emp_card_"] .stButton > button:hover {
    transform: translateY(-1px); box-shadow: 0 4px 12px rgba(26,95,158,.28); filter: brightness(1.04);
  }
  [class*="st-key-emp_card_"] .stButton > button:active { transform: translateY(0); box-shadow: 0 1px 2px rgba(0,0,0,.15); }
  [class*="st-key-emp_card_"] [class*="st-key-del_"] button { box-shadow: 0 2px 8px rgba(192,57,43,.30); }
  [class*="st-key-emp_card_"] [class*="st-key-del_"] button:hover { box-shadow: 0 6px 16px rgba(192,57,43,.45) !important; filter: brightness(.94); }
</style>
"""


def _fmt_cnpj(v) -> str:
    d = "".join(ch for ch in str(v or "") if ch.isdigit())
    if len(d) == 14:
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    return str(v or "").strip()


def _linha(tipo: str, conteudo_html: str) -> str:
    svg = (
        f'<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">'
        f'<path d="{_ICO[tipo]}"/></svg>'
    )
    return f'<div class="ec-l">{svg}<div>{conteudo_html}</div></div>'


def _html_empresa(nome, unidade, cnpj, endereco, grupo=None) -> str:
    esc = lambda v: html.escape(str(v or "").strip())  # noqa: E731
    cnpj_f = _fmt_cnpj(cnpj)
    un = (unidade or "").strip()
    if cnpj_f:
        cnpj_html = f'<span class="ec-cnpj">{esc(cnpj_f)}</span>'
        if un:
            cnpj_html += f'<span class="ec-sep">-</span><span class="ec-un0">{esc(un)}</span>'
    elif un:
        cnpj_html = f'<span class="ec-vazio">CNPJ não informado</span><span class="ec-sep">-</span>{esc(un)}'
    else:
        cnpj_html = '<span class="ec-vazio">CNPJ não informado</span>'
    return _CSS_EMPRESA + (
        '<div class="ec">'
        + _linha("empresa", f'<span class="ec-nome">{esc(nome) or "Sem nome"}</span>')
        + _linha(
            "grupo",
            f'<span class="ec-grupo">{esc(grupo)}</span>' if (grupo or "").strip()
            else '<span class="ec-vazio">Sem grupo empresarial</span>',
        )
        + _linha("cnpj", cnpj_html)
        + _linha(
            "endereco",
            f'<span class="ec-end">{esc(endereco)}</span>' if (endereco or "").strip()
            else '<span class="ec-vazio">Endereço não informado</span>',
        )
        + "</div>"
    )


def _definir_ativo(eid: str, ativo: bool) -> tuple[bool, str]:
    try:
        supabase.table("clients").update({"ativo": ativo}).eq("id", eid).execute()
        return True, ""
    except Exception as e:
        if "ativo" in str(e).lower():
            return False, (
                "A coluna `ativo` ainda não existe. Rode sql/2026-12-03_clients_ativo.sql no Supabase."
            )
        return False, f"Erro ao atualizar a empresa: {e}"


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

                    ativa = emp.get("ativo") is not False  # sem a coluna / nulo = ativa
                    with st.container(
                        border=True, key=f"emp_card_{'on' if ativa else 'off'}_{eid}"
                    ):
                        col_info, col_acoes = st.columns(
                            [5, 1], vertical_alignment="center"
                        )

                        with col_info:
                            st.markdown(
                                _html_empresa(nome, unidade, cnpj, endereco, gnome),
                                unsafe_allow_html=True,
                            )

                        with col_acoes:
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
                                "Desativar" if ativa else "Reativar",
                                key=f"ativo_emp_{eid}",
                                icon=(
                                    ":material/toggle_on:" if ativa else ":material/toggle_off:"
                                ),
                                help=(
                                    "Marcar a empresa como desativada"
                                    if ativa
                                    else "Marcar a empresa como ativa"
                                ),
                                use_container_width=True,
                            ):
                                ok, msg = _definir_ativo(str(eid), not ativa)
                                if ok:
                                    st.rerun()
                                else:
                                    st.error(msg)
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
