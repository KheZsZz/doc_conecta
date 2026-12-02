"""Campos opcionais do aluno nos documentos impressos, controlados pela empresa.

Nome completo e CPF saem sempre. RG, data de nascimento e e-mail só saem
quando a flag correspondente da empresa (clients) estiver ligada (padrão: desligada).

Colunas em `clients`:
  doc_mostrar_rg, doc_mostrar_data_nasc, doc_mostrar_email

Compat: se o dicionário passado ainda tiver as flags (ex.: turma_cert montado
a partir da empresa), continua funcionando.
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


def colunas_flags(fonte: dict | None) -> dict[str, bool]:
    """Extrai as flags de documentação de empresa (ou dict com as mesmas chaves).

    Usado ao montar turma_cert para a geração de PDF.
    """
    fonte = fonte or {}
    return {k: bool(fonte.get(k)) for k in FLAGS_DOC}


def flags_documento(fonte: dict | None) -> dict[str, bool]:
    fonte = fonte or {}
    return {
        "rg": bool(fonte.get(FLAG_RG)),
        "nasc": bool(fonte.get(FLAG_NASC)),
        "email": bool(fonte.get(FLAG_EMAIL)),
    }


def aplicar_flags(aluno: dict, fonte: dict | None) -> dict:
    """Cópia do aluno sem os campos opcionais desligados na fonte (empresa/turma_cert)."""
    f = flags_documento(fonte)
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
