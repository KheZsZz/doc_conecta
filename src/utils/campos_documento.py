"""Campos opcionais do aluno nos documentos impressos, controlados por turma.

Nome completo e CPF saem sempre. RG, data de nascimento e e-mail só saem
quando a flag correspondente da turma estiver ligada (padrão: desligada).
Colunas em `turmas`: doc_mostrar_rg, doc_mostrar_data_nasc, doc_mostrar_email.
"""
from __future__ import annotations

FLAG_RG = "doc_mostrar_rg"
FLAG_NASC = "doc_mostrar_data_nasc"
FLAG_EMAIL = "doc_mostrar_email"

FLAGS_DOC = {
    FLAG_RG: "RG",
    FLAG_NASC: "Data de nascimento",
    FLAG_EMAIL: "E-mail",
}


def colunas_flags(turma: dict | None) -> dict[str, bool]:
    """Colunas de flag da turma, para copiar em dicionários montados à mão (turma_cert)."""
    turma = turma or {}
    return {k: bool(turma.get(k)) for k in FLAGS_DOC}


def flags_documento(turma: dict | None) -> dict[str, bool]:
    turma = turma or {}
    return {
        "rg": bool(turma.get(FLAG_RG)),
        "nasc": bool(turma.get(FLAG_NASC)),
        "email": bool(turma.get(FLAG_EMAIL)),
    }


def aplicar_flags(aluno: dict, turma: dict | None) -> dict:
    """Cópia do aluno sem os campos opcionais desligados na turma."""
    f = flags_documento(turma)
    a = dict(aluno or {})
    if not f["rg"]:
        a["rg"] = ""
    if not f["nasc"]:
        for k in ("data_nasc", "data_nascimento", "birth_date"):
            if k in a:
                a[k] = ""
    if not f["email"]:
        a["email"] = ""
    return a
