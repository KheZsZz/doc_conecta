"""Aba cadastrar nova empresa (com flags de documentação)."""
from __future__ import annotations

import streamlit as st

from src.config.database import supabase
from src.pages.private.empresas.helpers import opcoes_grupo


def render_tab_cadastrar(grupos: list[dict]) -> None:
    st.subheader("Cadastrar Nova Empresa")

    labels, mapa = opcoes_grupo(grupos)

    with st.form("form_nova_empresa", clear_on_submit=True):
        nome_empresa = st.text_input("Razão Social*")

        grupo_label = st.selectbox(
            "Grupo empresarial",
            options=labels,
            help="Opcional. Une este CNPJ a outras unidades do mesmo cliente.",
        )

        col1, col2 = st.columns(2)
        with col1:
            unidade_empresa = st.text_input(
                "Unidade",
                help="Identificação livre da unidade (ex.: Indaiatuba, Planta 2).",
            )
            cnpj_empresa = st.text_input("CNPJ (Até 14 dígitos)", max_chars=14)
            phone_empresa = st.text_input("Telefone")
        with col2:
            responsavel_empresa = st.text_input("Responsável")
            email_empresa = st.text_input("E-mail")

        endereco_empresa = st.text_input("Endereço Completo")

        st.markdown("**Documentação**")
        st.caption(
            "Essas opções valem para todos os documentos emitidos desta empresa. "
            "Padrão: desligado."
        )
        cf1, cf2 = st.columns(2)
        with cf1:
            flag_mostrar_unidade = st.checkbox(
                "Mostrar unidade na documentação",
                value=False,
                help=(
                    "Quando ativo, os documentos saem como "
                    "Razão Social (Unidade)."
                ),
            )
            flag_mostrar_end_ct = st.checkbox(
                "Exibir endereço do CT abaixo da modalidade",
                value=False,
            )
            flag_possui_art = st.checkbox(
                "Possui ART",
                value=False,
                help="Força o RT da documentação para Andreia Freitas.",
            )
        with cf2:
            flag_mostrar_rg = st.checkbox(
                "Mostrar RG na documentação", value=False
            )
            flag_mostrar_nasc = st.checkbox(
                "Mostrar data de nascimento na documentação", value=False
            )
            flag_mostrar_email = st.checkbox(
                "Mostrar e-mail na documentação", value=False
            )

        submit_btn = st.form_submit_button("Criar Empresa", type="primary")

        if submit_btn:
            if not nome_empresa.strip():
                st.warning("⚠️ A Razão Social é obrigatória.")
            else:
                try:
                    novo_payload = {
                        "name": nome_empresa.strip(),
                        "sigla": unidade_empresa.strip()
                        if unidade_empresa
                        else None,
                        "cnpj": cnpj_empresa.strip() if cnpj_empresa else None,
                        "full_address": endereco_empresa.strip()
                        if endereco_empresa
                        else None,
                        "responsavel": responsavel_empresa.strip()
                        if responsavel_empresa
                        else None,
                        "phone": phone_empresa.strip() if phone_empresa else None,
                        "email": email_empresa.strip() if email_empresa else None,
                        "grupo_id": mapa.get(grupo_label),
                        "doc_mostrar_unidade": bool(flag_mostrar_unidade),
                        "doc_mostrar_endereco_ct": bool(flag_mostrar_end_ct),
                        "doc_mostrar_rg": bool(flag_mostrar_rg),
                        "doc_mostrar_data_nasc": bool(flag_mostrar_nasc),
                        "doc_mostrar_email": bool(flag_mostrar_email),
                        "possui_art": bool(flag_possui_art),
                    }
                    try:
                        supabase.table("clients").insert(novo_payload).execute()
                    except Exception as e_ins:
                        msg = str(e_ins).lower()
                        if any(
                            k in msg
                            for k in ("doc_mostrar", "possui_art")
                        ):
                            for k in (
                                "doc_mostrar_unidade",
                                "doc_mostrar_endereco_ct",
                                "doc_mostrar_rg",
                                "doc_mostrar_data_nasc",
                                "doc_mostrar_email",
                                "possui_art",
                            ):
                                novo_payload.pop(k, None)
                            supabase.table("clients").insert(
                                novo_payload
                            ).execute()
                            st.warning(
                                "Empresa criada sem flags de documentação. "
                                "Rode o SQL `sql/2026-12-02_clients_flags_documentacao.sql`."
                            )
                        else:
                            raise
                    else:
                        st.success(
                            f"✅ Empresa '{nome_empresa}' cadastrada com sucesso!"
                        )
                        st.balloons()
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Erro ao cadastrar empresa: {e}")
                    if "grupo_id" in str(e).lower():
                        st.info(
                            "Execute o SQL de grupos empresariais no Supabase."
                        )
