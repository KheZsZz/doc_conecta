import streamlit as st
from src.config.database import supabase
from src.ui import cards
from src.ui.styles import page_header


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

# ==========================================
# 1. MODAL / POPUP DE EDIÇÃO DO CURSO
# ==========================================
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
                        col_info, col_acoes = st.columns([6, 2], vertical_alignment="center")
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