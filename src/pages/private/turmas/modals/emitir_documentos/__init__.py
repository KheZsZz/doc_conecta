from typing import Any

import streamlit as st

from src.utils.pdf_assets import empresa_e_particular

from .data import fetch_turma, fetch_curso, fetch_empresa
from .responsavel import ui_selecionar_responsavel
from .atestado import gerar_atestado
from .certificado_empresa import gerar_certificado_empresa
from .certificados_individuais import gerar_certificados_individuais
from .lista_presenca import gerar_lista_presenca
from .documentacao_completa import gerar_documentacao_completa
from .carteirinhas import gerar_carteirinhas


@st.dialog("Emitir Documentos", width="large")
def modal_emitir_documentacao(tid, titulo_turma, client_id, ct_id=None):
    st.write(f"**Turma:** {titulo_turma}")

    turma_data = fetch_turma(tid)
    curso_data = fetch_curso(turma_data.get("curso_id"))
    exige_atestado = curso_data.get("exige_atestado", True)
    particular = empresa_e_particular(fetch_empresa(client_id))

    st.markdown("Selecione o documento desejado para emissão:")
    st.markdown("---")

    if particular:
        opcoes = [
            "Documentação Completa (tudo em ZIP)",
            "Certificados Individuais (Alunos)",
            "Carteirinhas (Alunos)",
        ]
        st.info(
            "Empresa **Particular**: emite só certificado do aluno e carteirinha. "
            "Os dados da empresa não aparecem no certificado."
        )
    else:
        opcoes = [
            "Documentação Completa (tudo em ZIP)",
            "Certificado da Empresa",
            "Certificados Individuais (Alunos)",
            "Carteirinhas (Alunos)",
            "Lista de Presença",
        ]
        if exige_atestado:
            opcoes.insert(1, "Atestado de Brigada (Empresa)")
        else:
            st.info("Este curso está configurado para **NÃO emitir Atestado**.")

    tipo = st.selectbox("Tipo de Documento", opcoes)

    dados_resp: dict[str, Any] = {}
    precisa_resp = tipo in (
        "Documentação Completa (tudo em ZIP)",
        "Certificado da Empresa",
        "Certificados Individuais (Alunos)",
    )
    if precisa_resp:
        empresa_para_rt = fetch_empresa(client_id)
        dados_resp = ui_selecionar_responsavel(
            tid,
            tipo,
            curso_id=turma_data.get("curso_id"),
            responsavel_id_turma=turma_data.get("responsavel_id"),
            empresa=empresa_para_rt,
            turma=turma_data,
        )
        st.markdown("---")

    if tipo == "Documentação Completa (tudo em ZIP)":
        gerar_documentacao_completa(
            tid,
            titulo_turma,
            client_id,
            ct_id,
            turma_data,
            curso_data,
            dados_resp,
            exige_atestado=exige_atestado,
        )

    elif tipo == "Atestado de Brigada (Empresa)":
        gerar_atestado(tid, titulo_turma, client_id, ct_id, turma_data, curso_data)

    elif tipo == "Certificado da Empresa":
        gerar_certificado_empresa(
            tid, titulo_turma, client_id, ct_id, turma_data, curso_data, dados_resp
        )

    elif tipo == "Certificados Individuais (Alunos)":
        gerar_certificados_individuais(
            tid, titulo_turma, client_id, ct_id, turma_data, curso_data, dados_resp
        )

    elif tipo == "Carteirinhas (Alunos)":
        gerar_carteirinhas(tid, titulo_turma, client_id, ct_id, turma_data, curso_data)

    elif tipo == "Lista de Presença":
        gerar_lista_presenca(tid, titulo_turma)
