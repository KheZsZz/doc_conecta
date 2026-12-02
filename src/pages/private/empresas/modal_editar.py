"""Modal de edição de empresa (inclui flags de documentação)."""
from __future__ import annotations

import streamlit as st

from src.config.database import supabase
from src.pages.private.empresas.helpers import (
    label_grupo_atual,
    opcoes_grupo,
)


@st.dialog("Editar Empresa", width="medium")
def modal_editar_empresa(
    empresa_id,
    nome_atual,
    unidade_atual,
    cnpj_atual,
    endereco_atual,
    responsavel_atual,
    phone_atual,
    email_atual,
    grupo_id_atual,
    grupos: list[dict],
    flags_doc: dict | None = None,
):
    labels, mapa = opcoes_grupo(grupos)
    idx_grupo = 0
    atual_label = label_grupo_atual(grupo_id_atual, grupos)
    if atual_label in labels:
        idx_grupo = labels.index(atual_label)

    with st.form(f"form_edit_empresa_{empresa_id}"):
        novo_nome = st.text_input("Razão Social*", value=nome_atual)

        grupo_label = st.selectbox(
            "Grupo empresarial",
            options=labels,
            index=idx_grupo,
            help="Une várias unidades/CNPJs do mesmo cliente.",
        )

        col1, col2 = st.columns(2)
        with col1:
            nova_unidade = st.text_input(
                "Unidade",
                value=unidade_atual if unidade_atual else "",
                help="Identificação livre da unidade (ex.: Indaiatuba, Planta 2).",
            )
            novo_cnpj = st.text_input(
                "CNPJ (Até 14 dígitos)",
                value=cnpj_atual if cnpj_atual else "",
                max_chars=14,
            )
            novo_telefone = st.text_input(
                "Telefone", value=phone_atual if phone_atual else ""
            )
        with col2:
            novo_responsavel = st.text_input(
                "Responsável", value=responsavel_atual if responsavel_atual else ""
            )
            novo_email = st.text_input(
                "E-mail", value=email_atual if email_atual else ""
            )

        novo_endereco = st.text_input(
            "Endereço Completo",
            value=endereco_atual if endereco_atual else "",
        )

        flags_doc = flags_doc or {}
        st.markdown("**Documentação**")
        st.caption(
            "Essas opções valem para todos os documentos emitidos desta empresa. "
            "Padrão: desligado."
        )
        cf1, cf2 = st.columns(2)
        with cf1:
            nova_flag_unidade = st.checkbox(
                "Mostrar unidade na documentação",
                value=bool(flags_doc.get("doc_mostrar_unidade")),
                help=(
                    "Quando ativo, os documentos saem como "
                    "Razão Social (Unidade). Padrão: desligado."
                ),
            )
            nova_flag_end_ct = st.checkbox(
                "Exibir endereço do CT abaixo da modalidade",
                value=bool(flags_doc.get("doc_mostrar_endereco_ct")),
                help=(
                    "Quando ativo, o endereço do Centro de Treinamento "
                    "aparece abaixo da modalidade nos certificados."
                ),
            )
            nova_flag_art = st.checkbox(
                "Possui ART",
                value=bool(flags_doc.get("possui_art")),
                help=(
                    "Quando ativo, o responsável técnico da documentação "
                    "é forçado para Andreia Freitas."
                ),
            )
        with cf2:
            nova_flag_rg = st.checkbox(
                "Mostrar RG na documentação",
                value=bool(flags_doc.get("doc_mostrar_rg")),
            )
            nova_flag_nasc = st.checkbox(
                "Mostrar data de nascimento na documentação",
                value=bool(flags_doc.get("doc_mostrar_data_nasc")),
            )
            nova_flag_email = st.checkbox(
                "Mostrar e-mail na documentação",
                value=bool(flags_doc.get("doc_mostrar_email")),
            )

        salvar = st.form_submit_button(
            "Salvar", type="primary", use_container_width=True
        )

        if salvar:
            if not novo_nome.strip():
                st.warning("⚠️ A Razão Social é obrigatória.")
            else:
                try:
                    payload = {
                        "name": novo_nome.strip(),
                        "sigla": nova_unidade.strip() if nova_unidade else None,
                        "cnpj": novo_cnpj.strip() if novo_cnpj else None,
                        "full_address": novo_endereco.strip()
                        if novo_endereco
                        else None,
                        "responsavel": novo_responsavel.strip()
                        if novo_responsavel
                        else None,
                        "phone": novo_telefone.strip() if novo_telefone else None,
                        "email": novo_email.strip() if novo_email else None,
                        "grupo_id": mapa.get(grupo_label),
                        "doc_mostrar_unidade": bool(nova_flag_unidade),
                        "doc_mostrar_endereco_ct": bool(nova_flag_end_ct),
                        "doc_mostrar_rg": bool(nova_flag_rg),
                        "doc_mostrar_data_nasc": bool(nova_flag_nasc),
                        "doc_mostrar_email": bool(nova_flag_email),
                        "possui_art": bool(nova_flag_art),
                    }
                    try:
                        supabase.table("clients").update(payload).eq(
                            "id", empresa_id
                        ).execute()
                    except Exception as e_upd:
                        msg = str(e_upd).lower()
                        if any(
                            k in msg
                            for k in (
                                "doc_mostrar",
                                "possui_art",
                            )
                        ):
                            for k in (
                                "doc_mostrar_unidade",
                                "doc_mostrar_endereco_ct",
                                "doc_mostrar_rg",
                                "doc_mostrar_data_nasc",
                                "doc_mostrar_email",
                                "possui_art",
                            ):
                                payload.pop(k, None)
                            supabase.table("clients").update(payload).eq(
                                "id", empresa_id
                            ).execute()
                            st.warning(
                                "Empresa atualizada sem as flags de documentação. "
                                "Rode o SQL `sql/2026-12-02_clients_flags_documentacao.sql` "
                                "no Supabase."
                            )
                        else:
                            raise
                    else:
                        st.success("✅ Empresa atualizada com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Erro ao atualizar empresa: {e}")
                    if "grupo_id" in str(e).lower():
                        st.info(
                            "Execute o SQL de grupos empresariais no Supabase "
                            "(coluna `grupo_id` em `clients`)."
                        )
