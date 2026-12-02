"""Listagem e geracao de pacote de documentos por grupo/periodo ou todas as empresas."""
from __future__ import annotations

import io
import zipfile
from datetime import date, datetime
from typing import Any

import pandas as pd

from src.utils.campos_documento import colunas_flags
from src.config.database import supabase
from src.pages.private.turmas.helpers import formatar_data_extenso
from src.pages.private.turmas.modals.emitir_documentos.alunos import (
    alunos_para_atestado,
    alunos_para_certificado,
    alunos_para_lista_presenca,
)
from src.pages.private.turmas.modals.emitir_documentos.data import (
    fetch_ct,
    fetch_curso,
    fetch_empresa,
    fetch_instrutor,
    fetch_matriculas,
    fetch_responsaveis,
    marcar_documento_emitido,
    resolver_cidade,
)
from src.utils.atestado import gerar_atestado_pdf_de_arquivo
from src.utils.carteirinha import gerar_carteirinhas_pdf
from src.utils.certificado import gerar_certificados_pdf_zip
from src.utils.certificado_empresa import gerar_certificado_empresa_pdf


def _slug(texto: str) -> str:
    s = (texto or "item").strip().replace(" ", "_")
    return "".join(c for c in s if c.isalnum() or c in ("_", "-"))[:80] or "item"


def listar_grupos() -> list[dict]:
    try:
        res = (
            supabase.table("grupos_empresariais")
            .select("*")
            .order("nome")
            .execute()
        )
        return res.data if res and isinstance(res.data, list) else []
    except Exception:
        return []


def empresas_do_grupo(grupo_id: str) -> list[dict]:
    try:
        res = (
            supabase.table("clients")
            .select("id, name, cnpj, sigla, full_address")
            .eq("grupo_id", grupo_id)
            .order("name")
            .execute()
        )
        return res.data if res and isinstance(res.data, list) else []
    except Exception:
        return []


def listar_todas_empresas() -> list[dict]:
    try:
        res = (
            supabase.table("clients")
            .select("id, name, cnpj, sigla, full_address, grupo_id")
            .order("name")
            .execute()
        )
        return res.data if res and isinstance(res.data, list) else []
    except Exception:
        return []


def empresas_por_ids(ids: list[str]) -> dict[str, dict]:
    if not ids:
        return {}
    try:
        res = (
            supabase.table("clients")
            .select("id, name, cnpj, sigla, full_address, grupo_id")
            .in_("id", ids)
            .execute()
        )
        rows = res.data if res and isinstance(res.data, list) else []
        return {r["id"]: r for r in rows if r.get("id")}
    except Exception:
        return {}


def turmas_do_periodo(
    client_ids: list[str] | None,
    data_inicio: date | str,
    data_fim: date | str,
) -> list[dict]:
    """Turmas no período. Se client_ids for None ou vazio, busca de todas as empresas."""
    di = (
        data_inicio.isoformat()
        if hasattr(data_inicio, "isoformat")
        else str(data_inicio)[:10]
    )
    df = data_fim.isoformat() if hasattr(data_fim, "isoformat") else str(data_fim)[:10]

    try:
        q = (
            supabase.table("turmas")
            .select("*")
            .gte("data_treinamento", di)
            .lte("data_treinamento", df)
            .order("data_treinamento")
        )
        if client_ids:
            q = q.in_("client_id", client_ids)
        res = q.execute()
        return res.data if res and isinstance(res.data, list) else []
    except Exception:
        return []


def responsavel_padrao() -> dict:
    """Usa fetch_responsaveis (ja completa RE a partir do instrutor se precisar)."""
    resps = fetch_responsaveis()
    ativos = [r for r in resps if r.get("is_active", True)]
    if not ativos:
        return {
            "nome": "Cristiano Reis",
            "cpf": "214.135.358-01",
            "re": "0075191",
            "formacao": "",
            "assinatura_url": None,
        }
    escolhido = next((r for r in ativos if r.get("is_default")), ativos[0])
    return {
        "nome": escolhido.get("nome") or "",
        "cpf": escolhido.get("cpf") or "",
        "re": (escolhido.get("re") or "").strip(),
        "formacao": (escolhido.get("formacao") or "").strip(),
        "assinatura_url": escolhido.get("assinatura_url"),
    }


def _fmt_data_br(val) -> str:
    if not val:
        return ""
    s = str(val)[:10]
    try:
        return datetime.strptime(s, "%Y-%m-%d").strftime("%d/%m/%Y")
    except Exception:
        return s


def gerar_pacote_grupo(
    *,
    grupo_nome: str,
    turmas: list[dict],
    empresas_por_id: dict[str, dict],
    dados_resp: dict | None = None,
    incluir_atestado: bool = True,
    incluir_cert_empresa: bool = True,
    incluir_cert_alunos: bool = True,
    incluir_carteirinhas: bool = True,
    incluir_lista: bool = True,
) -> tuple[bytes, dict[str, Any]]:
    dados_resp = dados_resp or responsavel_padrao()
    zip_buf = io.BytesIO()
    gerados: list[str] = []
    erros: list[str] = []
    resumo_turmas: list[dict] = []
    turmas_marcadas: list[str] = []
    turmas_falha_marca: list[str] = []

    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for turma in turmas:
            tid = turma.get("id")
            titulo = turma.get("titulo") or "Turma"
            data_t = str(turma.get("data_treinamento") or "")[:10]
            pasta = f"{_slug(grupo_nome)}/{data_t}_{_slug(titulo)}"

            client_id = turma.get("client_id")
            empresa = empresas_por_id.get(client_id) or fetch_empresa(client_id)
            curso = fetch_curso(turma.get("curso_id"))
            instrutor = fetch_instrutor(turma.get("instrutor_id"))
            ct = fetch_ct(turma.get("ct_id"))
            matriculas = fetch_matriculas(tid)

            nivel = (turma.get("nivel") or "").strip() or "Formação"
            modalidade = (turma.get("modalidade") or "").strip() or "Presencial"
            carga = (turma.get("carga_horaria") or "").strip() or "8 Horas"
            normativa = turma.get("normativa") or curso.get("normativa") or ""
            curso_nome = curso.get("name") or "Treinamento"
            exige_atestado = bool(curso.get("exige_atestado", True))

            if not matriculas:
                erros.append(f"{titulo}: sem alunos matriculados")
                resumo_turmas.append(
                    {
                        "turma": titulo,
                        "data": _fmt_data_br(data_t),
                        "empresa": (empresa or {}).get("name") or "",
                        "docs": 0,
                        "status": "sem alunos",
                        "marcado": False,
                    }
                )
                continue

            cidade = resolver_cidade(turma.get("ct_id"), turma)
            cidade_data = formatar_data_extenso(data_t, cidade=cidade)

            alunos_cert = alunos_para_certificado(matriculas, carga, incluir_nasc=True)
            alunos_atest = alunos_para_atestado(matriculas, carga, nivel)
            alunos_lista = alunos_para_lista_presenca(matriculas)

            turma_cert = {
                **colunas_flags(turma),
                "modalidade": modalidade,
                "nivel": nivel,
                "carga_horaria": carga,
                "resp_tecnico": dados_resp.get("nome", ""),
                "cpf_resp_tecnico": dados_resp.get("cpf", ""),
                "re_resp_tecnico": dados_resp.get("re", ""),
                "formacao_resp_tecnico": dados_resp.get("formacao", ""),
                "assinatura_resp_url": dados_resp.get("assinatura_url"),
                "curso_nome": curso_nome,
                "curso_sigla": (curso.get("sigla") or "").strip().upper(),
                "dizeres_certificado_empresa": curso.get(
                    "dizeres_certificado_empresa", ""
                ),
                "dizeres_certificado_aluno": curso.get(
                    "dizeres_certificado_aluno", ""
                ),
            }

            docs_ok = 0

            if incluir_atestado and exige_atestado:
                try:
                    pdf = gerar_atestado_pdf_de_arquivo(
                        alunos=alunos_atest,
                        turma=turma,
                        empresa=empresa,
                        curso=curso or None,
                        instrutor=instrutor,
                        ct=ct or None,
                        cidade_data_formatada=cidade_data,
                    )
                    zf.writestr(f"{pasta}/01_atestado.pdf", pdf)
                    gerados.append(f"{titulo}/atestado")
                    docs_ok += 1
                except Exception as e:
                    erros.append(f"{titulo} atestado: {e}")

            if incluir_cert_empresa:
                try:
                    pdf = gerar_certificado_empresa_pdf(
                        turma=turma_cert,
                        instrutor=instrutor,
                        empresa=empresa,
                        ct=ct or None,
                        alunos=alunos_cert,
                        normativa=normativa,
                        cidade_data=cidade_data,
                    )
                    zf.writestr(f"{pasta}/02_certificado_empresa.pdf", pdf)
                    gerados.append(f"{titulo}/cert_empresa")
                    docs_ok += 1
                except Exception as e:
                    erros.append(f"{titulo} cert. empresa: {e}")

            if incluir_cert_alunos:
                try:
                    zip_alunos = gerar_certificados_pdf_zip(
                        alunos_matriculas=alunos_cert,
                        turma=turma_cert,
                        instrutor=instrutor,
                        empresa=empresa,
                        ct=ct or None,
                        normativa=normativa,
                        cidade_data=cidade_data,
                    )
                    zf.writestr(
                        f"{pasta}/03_certificados_individuais.zip", zip_alunos
                    )
                    gerados.append(f"{titulo}/cert_alunos")
                    docs_ok += 1
                except Exception as e:
                    erros.append(f"{titulo} cert. alunos: {e}")

            if incluir_carteirinhas:
                try:
                    pdf, _alunos_re = gerar_carteirinhas_pdf(
                        alunos=alunos_cert,
                        curso=curso or None,
                        turma=turma,
                        carga_horaria=carga,
                        data_conclusao=data_t,
                        instrutor=instrutor,
                        ct=ct or None,
                    )
                    zf.writestr(f"{pasta}/04_carteirinhas.pdf", pdf)
                    gerados.append(f"{titulo}/carteirinhas")
                    docs_ok += 1
                except Exception as e:
                    erros.append(f"{titulo} carteirinhas: {e}")

            if incluir_lista:
                try:
                    df = pd.DataFrame(alunos_lista)
                    xlsx_buf = io.BytesIO()
                    with pd.ExcelWriter(xlsx_buf, engine="openpyxl") as writer:
                        df.to_excel(
                            writer, index=False, sheet_name="Lista de Presença"
                        )
                    zf.writestr(
                        f"{pasta}/05_lista_presenca.xlsx", xlsx_buf.getvalue()
                    )
                    gerados.append(f"{titulo}/lista")
                    docs_ok += 1
                except Exception as e:
                    erros.append(f"{titulo} lista: {e}")

            # Marca turma como documentação emitida se gerou ao menos 1 doc
            marcado = False
            if docs_ok > 0 and tid:
                ok_marca, msg_marca = marcar_documento_emitido(tid)
                if ok_marca:
                    marcado = True
                    turmas_marcadas.append(titulo)
                else:
                    turmas_falha_marca.append(f"{titulo}: {msg_marca}")
                    erros.append(f"{titulo} status: {msg_marca}")

            resumo_turmas.append(
                {
                    "turma": titulo,
                    "data": _fmt_data_br(data_t),
                    "empresa": (empresa or {}).get("name") or "",
                    "docs": docs_ok,
                    "status": "ok" if docs_ok else "falhou",
                    "marcado": marcado,
                }
            )

    zip_buf.seek(0)
    meta = {
        "gerados": gerados,
        "erros": erros,
        "resumo": resumo_turmas,
        "total_docs": len(gerados),
        "total_turmas": len(turmas),
        "turmas_marcadas": turmas_marcadas,
        "turmas_falha_marca": turmas_falha_marca,
    }
    return zip_buf.getvalue(), meta
