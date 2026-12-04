import streamlit as st
from src.config.database import supabase
from src.ui import cards
from src.ui.styles import page_header
from src.utils.conteudo_programatico import (
    excluir_conteudo,
    listar_por_curso,
    rotulo_variante,
    salvar_conteudo,
)


page_header("Cursos", "Cadastro e gestão dos treinamentos oferecidos.")

def _html_curso(nome, sigla, normativa, prazo, exige_atestado, dizeres_aluno, dizeres_empresa) -> str:
    e, v = cards.esc, cards.vazio
    sig = f'<span class="dfc-tag">{e(sigla)}</span>' if (sigla or "").strip() else ""
    return (
        '<div class="dfc">'
        + cards.linha("livro", f'<span class="dfc-nome">{e(nome) or "Sem nome"}</span>{sig}')
        + cards.linha("doc", f'<span class="dfc-sec">{e(normativa)}</span>' if normativa else v("Normativa não informada"))
        + cards.linha("relogio", f'<span class="dfc-sec">Validade: {e(prazo)} ano(s)</span>')
        + '<div class="dfc-chips">'
        + cards.chip("selo", "Emite atestado" if exige_atestado else "Sem atestado", "ok" if exige_atestado else "neutro")
        + cards.chip("doc", "Dizeres do aluno" if dizeres_aluno else "Dizeres do aluno pendentes", "ok" if dizeres_aluno else "no")
        + cards.chip("doc", "Dizeres da empresa" if dizeres_empresa else "Dizeres da empresa pendentes", "ok" if dizeres_empresa else "no")
        + "</div></div>"
    )


tab_listar, tab_cadastrar = st.tabs(["Cursos cadastrados", "Novo curso"])


@st.dialog("Editar Curso", width="medium")
def modal_editar_curso(
    curso_id,
    nome_atual,
    sigla_atual,
    normativa_atual,
    dizeres_aluno_atual,
    dizeres_empresa_atual,
    exige_atestado_atual,
    prazo_validade_atual=1,
):
    with st.form(f"form_edit_curso_{curso_id}"):
        novo_nome = st.text_input("Nome do Curso*", value=nome_atual)

        col1, col2 = st.columns(2)
        with col1:
            nova_sigla = st.text_input("Sigla", value=sigla_atual if sigla_atual else "")
        with col2:
            nova_normativa = st.text_input(
                "Normativa (Ex: Conforme IT 17)",
                value=normativa_atual if normativa_atual else "",
            )

        novos_dizeres_aluno = st.text_area(
            "Dizeres do Certificado do Aluno",
            value=dizeres_aluno_atual if dizeres_aluno_atual else "",
            help="Texto impresso no certificado individual do aluno.",
        )

        novos_dizeres_empresa = st.text_area(
            "Dizeres do Certificado da Empresa",
            value=dizeres_empresa_atual if dizeres_empresa_atual else "",
            help="Texto impresso no certificado corporativo da empresa.",
        )

        novo_exige_atestado = st.checkbox(
            "Emite Atestado de Empresa (Brigada)?",
            value=exige_atestado_atual,
            help="Desmarque se o curso (ex: CIPA) não emitir atestado.",
        )

        try:
            prazo_ini = int(prazo_validade_atual or 1)
        except (TypeError, ValueError):
            prazo_ini = 1
        prazo_ini = max(1, min(prazo_ini, 5))

        novo_prazo_validade = st.number_input(
            "Prazo de Validade do Curso (em anos)",
            min_value=1,
            max_value=5,
            value=prazo_ini,
            step=1,
            help="Prazo usado na data de validade das carteirinhas.",
        )

        salvar = st.form_submit_button(
            "Salvar alterações", icon=":material/save:", type="primary", width="stretch"
        )

        if salvar:
            if not novo_nome.strip():
                st.warning("O nome do curso é obrigatório.")
            else:
                try:
                    payload = {
                        "name": novo_nome.strip(),
                        "sigla": nova_sigla.strip().upper() if nova_sigla else None,
                        "normativa": nova_normativa.strip() if nova_normativa else None,
                        "dizeres_certificado_aluno": novos_dizeres_aluno.strip()
                        if novos_dizeres_aluno
                        else None,
                        "dizeres_certificado_empresa": novos_dizeres_empresa.strip()
                        if novos_dizeres_empresa
                        else None,
                        "exige_atestado": novo_exige_atestado,
                        "prazo_validade_anos": int(novo_prazo_validade)
                        if novo_prazo_validade
                        else 1,
                    }
                    supabase.table("cursos").update(payload).eq("id", curso_id).execute()
                    st.success("Curso atualizado com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao atualizar curso: {e}")


@st.dialog("Conteúdo programático", width="large")
def modal_conteudos_curso(curso_id: str, nome_curso: str):
    """Cadastro do verso do certificado (HTML) por carga / modalidade / nível."""
    st.caption(
        f"Curso: **{nome_curso}**. O sistema escolhe o HTML mais específico "
        "para a turma (carga, modalidade e nível). Campos vazios = qualquer valor."
    )

    itens = listar_por_curso(curso_id)
    if itens:
        st.markdown("##### Variantes cadastradas")
        for row in itens:
            rid = row.get("id")
            ativo = row.get("ativo", True)
            with st.container(border=True):
                c1, c2, c3 = st.columns([4, 1, 1])
                with c1:
                    st.markdown(f"**{rotulo_variante(row)}**")
                    st.caption("Ativo" if ativo else "Inativo")
                with c2:
                    if st.button(
                        "Editar",
                        key=f"cp_ed_{rid}",
                        use_container_width=True,
                    ):
                        st.session_state[f"cp_edit_{curso_id}"] = rid
                        st.rerun()
                with c3:
                    if st.button(
                        "Excluir",
                        key=f"del_cp_{rid}",
                        icon=":material/delete:",
                        use_container_width=True,
                    ):
                        ok, msg = excluir_conteudo(str(rid))
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
    else:
        st.info(
            "Nenhum conteúdo ainda. Cadastre abaixo (pode colar HTML ou enviar um arquivo .html)."
        )

    edit_id = st.session_state.get(f"cp_edit_{curso_id}")
    atual = next((x for x in itens if str(x.get("id")) == str(edit_id)), None) if edit_id else None

    st.markdown("---")
    st.markdown("##### " + ("Editar variante" if atual else "Nova variante"))

    with st.form(f"form_cp_{curso_id}_{edit_id or 'new'}"):
        titulo = st.text_input(
            "Título no verso (opcional)",
            value=(atual or {}).get("titulo") or "",
            placeholder="Ex.: Conteúdo — NR-35 8h Formação",
        )
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            carga = st.text_input(
                "Carga horária",
                value=(atual or {}).get("carga_horaria") or "",
                placeholder="Ex.: 8 Horas (vazio = qualquer)",
            )
        with col_b:
            modalidade = st.text_input(
                "Modalidade",
                value=(atual or {}).get("modalidade") or "",
                placeholder="Ex.: Presencial (vazio = qualquer)",
            )
        with col_c:
            nivel = st.text_input(
                "Nível",
                value=(atual or {}).get("nivel") or "",
                placeholder="Ex.: Formação (vazio = qualquer)",
            )

        html_file = st.file_uploader(
            "Ou envie um arquivo .html",
            type=["html", "htm"],
            key=f"cp_up_{curso_id}_{edit_id or 'new'}",
        )
        default_html = (atual or {}).get("html_conteudo") or (
            "<ul>\n  <li>Tópico 1</li>\n  <li>Tópico 2</li>\n  <li>Tópico 3</li>\n</ul>"
        )
        html_txt = st.text_area(
            "HTML do conteúdo programático*",
            value=default_html,
            height=220,
            help="Use listas (<ul><li>), parágrafos e títulos simples. Evite scripts.",
        )
        ativo = st.checkbox("Ativo", value=True if not atual else bool(atual.get("ativo", True)))

        b1, b2 = st.columns(2)
        with b1:
            salvar = st.form_submit_button(
                "Salvar conteúdo", type="primary", use_container_width=True
            )
        with b2:
            cancelar = st.form_submit_button("Cancelar edição", use_container_width=True)

        if cancelar and edit_id:
            st.session_state.pop(f"cp_edit_{curso_id}", None)
            st.rerun()

        if salvar:
            html_final = html_txt
            if html_file is not None:
                try:
                    html_final = html_file.read().decode("utf-8", errors="replace")
                except Exception:
                    html_final = html_txt
            ok, msg = salvar_conteudo(
                curso_id=curso_id,
                html_conteudo=html_final,
                carga_horaria=carga,
                modalidade=modalidade,
                nivel=nivel,
                titulo=titulo,
                ativo=ativo,
                conteudo_id=str(edit_id) if edit_id else None,
            )
            if ok:
                st.session_state.pop(f"cp_edit_{curso_id}", None)
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)


with tab_listar:
    st.subheader("Cursos e treinamentos disponíveis")

    busca = st.text_input(
        "Buscar por nome ou sigla",
        placeholder="Ex: CIPA, BRIGADA...",
        key="busca_curso",
    )

    try:
        response = supabase.table("cursos").select("*").order("name").execute()

        if response and isinstance(response.data, list) and len(response.data) > 0:
            lista = response.data
            if busca.strip():
                q = busca.strip().lower()
                lista = [
                    c
                    for c in lista
                    if q in str(c.get("name") or "").lower()
                    or q in str(c.get("sigla") or "").lower()
                ]

            if not lista:
                st.info("Nenhum curso encontrado com esse filtro.")
            else:
                st.caption(f"Exibindo **{len(lista)}** curso(s).")
                st.markdown(cards.css("curso"), unsafe_allow_html=True)
                for c in lista:
                    cid = c.get("id")
                    nome = c.get("name", "Sem Nome")
                    sigla = c.get("sigla", "")
                    normativa = c.get("normativa", "")
                    dizeres_aluno = c.get("dizeres_certificado_aluno", "")
                    dizeres_empresa = c.get("dizeres_certificado_empresa", "")
                    exige_atestado = c.get("exige_atestado", True)
                    prazo_validade_anos = c.get("prazo_validade_anos", 1)
                    ativo = c.get("ativo") is not False

                    with st.container(
                        border=True, key=f"curso_card_{'on' if ativo else 'off'}_{cid}"
                    ):
                        col_info, col_acoes = st.columns([5.5, 2.5], vertical_alignment="center")
                        with col_info:
                            st.markdown(
                                _html_curso(
                                    nome, sigla, normativa, prazo_validade_anos,
                                    exige_atestado, dizeres_aluno, dizeres_empresa,
                                ),
                                unsafe_allow_html=True,
                            )
                        with col_acoes:
                            if st.button(
                                "Editar",
                                key=f"edit_curso_{cid}",
                                icon=":material/edit:",
                                width="stretch",
                            ):
                                modal_editar_curso(
                                    cid, nome, sigla, normativa, dizeres_aluno,
                                    dizeres_empresa, exige_atestado, prazo_validade_anos,
                                )
                            if st.button(
                                "Conteúdo",
                                key=f"cp_curso_{cid}",
                                icon=":material/article:",
                                help="Conteúdo programático (verso do certificado)",
                                width="stretch",
                            ):
                                modal_conteudos_curso(str(cid), nome)
                            if st.button(
                                "Desativar" if ativo else "Reativar",
                                key=f"ativo_curso_{cid}",
                                icon=":material/toggle_on:" if ativo else ":material/toggle_off:",
                                help="Marcar o curso como desativado" if ativo else "Marcar o curso como ativo",
                                width="stretch",
                            ):
                                try:
                                    supabase.table("cursos").update(
                                        {"ativo": not ativo}
                                    ).eq("id", cid).execute()
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Erro ao atualizar o curso: {e}")
        else:
            st.info("Nenhum curso cadastrado no momento.")

    except Exception as e:
        st.error(f"Erro ao carregar cursos: {e}")

with tab_cadastrar:
    st.subheader("Cadastrar novo curso")

    with st.form("form_novo_curso", clear_on_submit=True):
        nome_curso = st.text_input("Nome do Curso*")

        col1, col2 = st.columns(2)
        with col1:
            sigla_curso = st.text_input("Sigla")
        with col2:
            normativa_curso = st.text_input("Normativa (Ex: Conforme IT 17)")

        dizeres_aluno_curso = st.text_area(
            "Dizeres do Certificado do Aluno",
            help="Texto base para o certificado individual.",
        )

        dizeres_empresa_curso = st.text_area(
            "Dizeres do Certificado da Empresa",
            help="Texto base para o certificado corporativo.",
        )

        exige_atestado_curso = st.checkbox(
            "Emite Atestado de Empresa (Brigada)?", value=True
        )

        prazo_validade_curso = st.number_input(
            "Prazo de Validade do Curso (em anos)",
            min_value=1,
            max_value=5,
            value=1,
            step=1,
            help="Prazo usado na data de validade das carteirinhas.",
        )

        submit_btn = st.form_submit_button("Criar curso", icon=":material/add_circle:", type="primary")

        if submit_btn:
            if not nome_curso.strip():
                st.warning("O nome do curso é obrigatório.")
            else:
                try:
                    novo_curso_payload = {
                        "name": nome_curso.strip(),
                        "sigla": sigla_curso.strip().upper() if sigla_curso else None,
                        "normativa": normativa_curso.strip() if normativa_curso else None,
                        "dizeres_certificado_aluno": dizeres_aluno_curso.strip()
                        if dizeres_aluno_curso
                        else None,
                        "dizeres_certificado_empresa": dizeres_empresa_curso.strip()
                        if dizeres_empresa_curso
                        else None,
                        "exige_atestado": exige_atestado_curso,
                        "prazo_validade_anos": int(prazo_validade_curso)
                        if prazo_validade_curso
                        else 1,
                    }
                    supabase.table("cursos").insert(novo_curso_payload).execute()
                    st.success(f"Curso '{nome_curso}' criado com sucesso!")
                    st.balloons()
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao criar curso: {e}")
