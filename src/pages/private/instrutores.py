import streamlit as st
import uuid
from src.config.database import supabase
from src.ui import cards

st.title("Gestão de Instrutores")
st.markdown(
    "Cadastre os instrutores e gerencie suas informações profissionais, status e assinaturas."
)


def fazer_upload_assinatura(arquivo_upload, cpf: str):
    if arquivo_upload is None:
        return None
    try:
        extensao = arquivo_upload.name.split(".")[-1]
        nome_arquivo = f"assinatura_{cpf}_{uuid.uuid4().hex}.{extensao}"
        file_bytes = arquivo_upload.getvalue()
        supabase.storage.from_("assinaturas").upload(
            file=file_bytes,
            path=nome_arquivo,
            file_options={"content-type": arquivo_upload.type},
        )
        return supabase.storage.from_("assinaturas").get_public_url(nome_arquivo)
    except Exception as e:
        st.error(f"Erro ao fazer upload da assinatura: {e}")
        return None


def _fmt_cpf(cpf: str) -> str:
    d = "".join(ch for ch in str(cpf or "") if ch.isdigit())
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}" if len(d) == 11 else str(cpf or "")


def _fmt_fone(v) -> str:
    d = "".join(ch for ch in str(v or "") if ch.isdigit())
    if len(d) == 11:
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}) {d[2:6]}-{d[6:]}"
    return str(v or "")


def _html_instrutor(nome, cpf, re_val, formacao, cbo, phone, email, tem_assinatura) -> str:
    e, v = cards.esc, cards.vazio
    cpf_html = f'<span class="dfc-mono">CPF {e(_fmt_cpf(cpf))}</span>' if cpf else v("CPF não informado")
    if cbo:
        cpf_html += f'<span class="dfc-sep">|</span><span class="dfc-mono">CBO {e(cbo)}</span>'
    contato = []
    if phone:
        contato.append(cards.linha("telefone", f'<span class="dfc-sec">{e(_fmt_fone(phone))}</span>'))
    if email:
        contato.append(cards.linha("email", f'<span class="dfc-sec">{e(email)}</span>'))
    return (
        '<div class="dfc">'
        + cards.linha("pessoa", f'<span class="dfc-nome">{e(nome) or "Sem nome"}</span>')
        + cards.linha("doc", cpf_html)
        + cards.linha("selo", f'<span class="dfc-sec">RE {e(re_val)}</span>' if re_val else v("RE não informado"))
        + cards.linha("escola", f'<span class="dfc-sec">{e(formacao)}</span>' if formacao else v("Formação não informada"))
        + "".join(contato)
        + '<div class="dfc-chips">'
        + (
            cards.chip("caneta", "Assinatura cadastrada", "ok")
            if tem_assinatura
            else cards.chip("caneta", "Assinatura pendente", "no")
        )
        + "</div></div>"
    )


tab_listar, tab_cadastrar = st.tabs(["Instrutores Cadastrados", "Novo Instrutor"])


@st.dialog("Editar", width="medium")
def modal_editar_instrutor(
    instrutor_id,
    nome_atual,
    cpf_atual,
    email_atual,
    phone_atual,
    cbo_atual,
    re_atual,
    formacao_atual,
    assinatura_atual,
    ativo_atual,
):
    with st.form(f"form_edit_instrutor_{instrutor_id}"):
        novo_nome = st.text_input("Nome Completo*", value=nome_atual)

        col1, col2 = st.columns(2)
        with col1:
            novo_cpf = st.text_input(
                "CPF (11 dígitos)*",
                value=cpf_atual if cpf_atual else "",
                max_chars=11,
            )
            novo_phone = st.text_input(
                "Telefone",
                value=phone_atual if phone_atual else "",
                max_chars=11,
            )
            novo_cbo = st.text_input("CBO", value=cbo_atual if cbo_atual else "")
        with col2:
            novo_email = st.text_input("E-mail", value=email_atual if email_atual else "")
            novo_re = st.text_input(
                "RE (Registro)",
                value=re_atual if re_atual else "",
                help="Registro profissional. Aparece junto da assinatura nos documentos.",
            )
            nova_formacao = st.text_input(
                "Formação / Especialização",
                value=formacao_atual if formacao_atual else "",
                help="Ex.: Engenheiro de Segurança do Trabalho, Técnico em Segurança do Trabalho, Especialista em Brigada.",
            )

        st.markdown("---")
        st.write("**Assinatura do Instrutor**")
        if assinatura_atual:
            st.image(assinatura_atual, width=180, caption="Assinatura atual")

        arquivo_assinatura = st.file_uploader(
            "Enviar nova imagem de assinatura (PNG/JPG)",
            type=["png", "jpg", "jpeg"],
            key=f"up_edit_{instrutor_id}",
        )

        novo_status = st.checkbox("Instrutor Ativo", value=ativo_atual)

        salvar = st.form_submit_button(
            "Salvar Alterações", icon=":material/save:", type="primary", use_container_width=True
        )

        if salvar:
            if not novo_nome.strip() or not novo_cpf.strip():
                st.warning("Nome e CPF são campos obrigatórios.")
            else:
                try:
                    caminho_assinatura_final = assinatura_atual
                    if arquivo_assinatura is not None:
                        url_nova = fazer_upload_assinatura(
                            arquivo_assinatura, novo_cpf.strip()
                        )
                        if url_nova:
                            caminho_assinatura_final = url_nova

                    payload = {
                        "name": novo_nome.strip(),
                        "cpf": novo_cpf.strip(),
                        "email": novo_email.strip() if novo_email else None,
                        "phone": novo_phone.strip() if novo_phone else None,
                        "cbo": novo_cbo.strip() if novo_cbo else None,
                        "re": novo_re.strip() if novo_re else None,
                        "formacao": nova_formacao.strip() if nova_formacao else None,
                        "assinatura": caminho_assinatura_final,
                        "is_active": novo_status,
                    }
                    supabase.table("instrutores").update(payload).eq(
                        "id", instrutor_id
                    ).execute()
                    st.success("Instrutor atualizado com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao atualizar instrutor: {e}")
                    if "formacao" in str(e).lower() or "re" in str(e).lower():
                        st.info(
                            "Execute no Supabase:\n"
                            "`ALTER TABLE instrutores ADD COLUMN IF NOT EXISTS formacao text;`"
                        )


with tab_listar:
    st.subheader("Equipe de Instrutores")

    busca = st.text_input(
        "Buscar por nome",
        placeholder="Digite o nome do instrutor...",
        key="busca_instrutor",
    )

    try:
        response = supabase.table("instrutores").select("*").order("name").execute()

        if response and isinstance(response.data, list) and len(response.data) > 0:
            lista = response.data
            if busca.strip():
                q = busca.strip().lower()
                lista = [
                    i
                    for i in lista
                    if q in str(i.get("name") or "").lower()
                    or q in str(i.get("cpf") or "").lower()
                    or q in str(i.get("re") or "").lower()
                    or q in str(i.get("formacao") or "").lower()
                ]

            if not lista:
                st.info("Nenhum instrutor encontrado com esse filtro.")
            else:
                st.caption(f"Exibindo **{len(lista)}** instrutor(es).")
                st.markdown(cards.css("instr"), unsafe_allow_html=True)
                for i in lista:
                    iid = i.get("id")
                    nome = i.get("name", "Sem Nome")
                    cpf = i.get("cpf", "") or ""
                    email = i.get("email", "")
                    phone = i.get("phone", "")
                    cbo = i.get("cbo", "")
                    re_val = i.get("re", "") or ""
                    formacao_val = i.get("formacao", "") or ""
                    assinatura = i.get("assinatura", "")
                    is_active = i.get("is_active") is not False

                    with st.container(
                        border=True,
                        key=f"instr_card_{'on' if is_active else 'off'}_{iid}",
                    ):
                        col_ass, col_info, col_acoes = st.columns(
                            [1.5, 4.3, 2], vertical_alignment="center"
                        )
                        with col_ass:
                            st.markdown(
                                cards.caixa_imagem(assinatura, "Sem assinatura"),
                                unsafe_allow_html=True,
                            )
                        with col_info:
                            st.markdown(
                                _html_instrutor(
                                    nome, cpf, re_val, formacao_val, cbo, phone, email,
                                    bool(assinatura),
                                ),
                                unsafe_allow_html=True,
                            )
                        with col_acoes:
                            if st.button(
                                "Editar",
                                key=f"edit_instr_{iid}",
                                icon=":material/edit:",
                                use_container_width=True,
                            ):
                                modal_editar_instrutor(
                                    iid, nome, cpf, email, phone, cbo, re_val,
                                    formacao_val, assinatura, is_active,
                                )
                            if st.button(
                                "Desativar" if is_active else "Reativar",
                                key=f"ativo_instr_{iid}",
                                icon=":material/toggle_on:" if is_active else ":material/toggle_off:",
                                help="Marcar o instrutor como inativo" if is_active else "Marcar o instrutor como ativo",
                                use_container_width=True,
                            ):
                                try:
                                    supabase.table("instrutores").update(
                                        {"is_active": not is_active}
                                    ).eq("id", iid).execute()
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Erro ao atualizar o instrutor: {e}")
        else:
            st.info("Nenhum instrutor cadastrado no momento.")

    except Exception as e:
        st.error(f"Erro ao carregar instrutores: {e}")


with tab_cadastrar:
    st.subheader("Cadastrar Novo Instrutor")

    with st.form("form_novo_instrutor", clear_on_submit=True):
        nome_instrutor = st.text_input("Nome Completo*")

        col1, col2 = st.columns(2)
        with col1:
            cpf_instrutor = st.text_input("CPF (11 dígitos)*", max_chars=11)
            phone_instrutor = st.text_input("Telefone", max_chars=11)
            cbo_instrutor = st.text_input("CBO")
        with col2:
            email_instrutor = st.text_input("E-mail")
            re_instrutor = st.text_input(
                "RE (Registro)",
                help="Registro profissional. Aparece junto da assinatura nos documentos.",
            )
            formacao_instrutor = st.text_input(
                "Formação / Especialização",
                help="Ex.: Engenheiro de Segurança do Trabalho, Técnico em Segurança do Trabalho.",
            )

        st.markdown("---")
        st.write("**Assinatura do Instrutor**")
        arquivo_assinatura_novo = st.file_uploader(
            "Enviar imagem de assinatura (PNG/JPG)",
            type=["png", "jpg", "jpeg"],
            key="up_novo_instr",
        )

        status_instrutor = st.checkbox("Tornar instrutor ativo imediatamente", value=True)

        submit_btn = st.form_submit_button("Criar Instrutor", icon=":material/person_add:", type="primary")

        if submit_btn:
            if not nome_instrutor.strip() or not cpf_instrutor.strip():
                st.warning("Nome e CPF são campos obrigatórios.")
            else:
                try:
                    url_assinatura_salva = None
                    if arquivo_assinatura_novo is not None:
                        url_assinatura_salva = fazer_upload_assinatura(
                            arquivo_assinatura_novo, cpf_instrutor.strip()
                        )

                    novo_payload = {
                        "name": nome_instrutor.strip(),
                        "cpf": cpf_instrutor.strip(),
                        "email": email_instrutor.strip() if email_instrutor else None,
                        "phone": phone_instrutor.strip() if phone_instrutor else None,
                        "cbo": cbo_instrutor.strip() if cbo_instrutor else None,
                        "re": re_instrutor.strip() if re_instrutor else None,
                        "formacao": formacao_instrutor.strip() if formacao_instrutor else None,
                        "assinatura": url_assinatura_salva,
                        "is_active": status_instrutor,
                    }
                    supabase.table("instrutores").insert(novo_payload).execute()
                    st.success(f"Instrutor '{nome_instrutor}' criado com sucesso!")
                    st.balloons()
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao criar instrutor: {e}")
                    if "formacao" in str(e).lower() or "re" in str(e).lower():
                        st.info(
                            "Execute no Supabase:\n"
                            "`ALTER TABLE instrutores ADD COLUMN IF NOT EXISTS formacao text;`"
                        )
