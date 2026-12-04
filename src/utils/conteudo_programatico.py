"""Conteúdo programático (verso do certificado) — CRUD e resolução por turma."""
from __future__ import annotations

import re
from typing import Any

from src.config.database import supabase

_SCRIPT_RE = re.compile(
    r"<(script|iframe|object|embed|form)(\s[^>]*)?>.*?</\1\s*>",
    re.I | re.S,
)
_ONATTR_RE = re.compile(r"""\son\w+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)""", re.I)


def sanitizar_html(html: str | None) -> str:
    """Remove scripts e handlers óbvios; mantém HTML de conteúdo."""
    t = (html or "").strip()
    if not t:
        return ""
    t = _SCRIPT_RE.sub("", t)
    t = _ONATTR_RE.sub("", t)
    return t.strip()


def _norm(val: str | None) -> str:
    return re.sub(r"\s+", " ", (val or "").strip().lower())


def carga_numero(val: str | None) -> str:
    m = re.search(r"\d+", str(val or ""))
    return m.group(0) if m else ""


def listar_por_curso(curso_id: str | None, *, so_ativos: bool = False) -> list[dict]:
    if not curso_id:
        return []
    try:
        q = (
            supabase.table("conteudos_programaticos")
            .select("*")
            .eq("curso_id", curso_id)
            .order("carga_horaria")
        )
        if so_ativos:
            q = q.eq("ativo", True)
        res = q.execute()
        return res.data if res and isinstance(res.data, list) else []
    except Exception:
        return []


def salvar_conteudo(
    *,
    curso_id: str,
    html_conteudo: str,
    carga_horaria: str | None = None,
    modalidade: str | None = None,
    nivel: str | None = None,
    titulo: str | None = None,
    ativo: bool = True,
    conteudo_id: str | None = None,
) -> tuple[bool, str]:
    html = sanitizar_html(html_conteudo)
    if not html:
        return False, "Informe o HTML do conteúdo programático."
    if not curso_id:
        return False, "Curso inválido."

    payload: dict[str, Any] = {
        "curso_id": curso_id,
        "html_conteudo": html,
        "carga_horaria": (carga_horaria or "").strip() or None,
        "modalidade": (modalidade or "").strip() or None,
        "nivel": (nivel or "").strip() or None,
        "titulo": (titulo or "").strip() or None,
        "ativo": bool(ativo),
    }
    try:
        if conteudo_id:
            supabase.table("conteudos_programaticos").update(payload).eq(
                "id", conteudo_id
            ).execute()
            return True, "Conteúdo atualizado."
        supabase.table("conteudos_programaticos").insert(payload).execute()
        return True, "Conteúdo cadastrado."
    except Exception as e:
        msg = str(e)
        if "conteudos_programaticos" in msg.lower() and (
            "does not exist" in msg.lower() or "schema cache" in msg.lower()
        ):
            return (
                False,
                "Tabela conteudos_programaticos não existe. "
                "Execute o SQL sql/2026-12-04_conteudos_programaticos.sql no Supabase.",
            )
        return False, f"Erro ao salvar: {e}"


def excluir_conteudo(conteudo_id: str) -> tuple[bool, str]:
    if not conteudo_id:
        return False, "ID inválido."
    try:
        supabase.table("conteudos_programaticos").delete().eq(
            "id", conteudo_id
        ).execute()
        return True, "Conteúdo removido."
    except Exception as e:
        return False, f"Erro ao excluir: {e}"


def resolver_conteudo_programatico(
    curso_id: str | None,
    carga_horaria: str | None = None,
    modalidade: str | None = None,
    nivel: str | None = None,
) -> dict | None:
    """Escolhe o HTML mais específico para a turma.

    Campos NULL no cadastro = curingas.
    Prioridade: mais campos preenchidos que batem com a turma.
    """
    rows = listar_por_curso(curso_id, so_ativos=True)
    if not rows:
        return None

    alvo_carga = carga_numero(carga_horaria)
    alvo_mod = _norm(modalidade)
    alvo_nivel = _norm(nivel)

    melhor: dict | None = None
    melhor_score = -1.0

    for r in rows:
        score = 0.0
        rc = (r.get("carga_horaria") or "").strip()
        rm = (r.get("modalidade") or "").strip()
        rn = (r.get("nivel") or "").strip()

        if rc:
            if not alvo_carga or carga_numero(rc) != alvo_carga:
                continue
            score += 4
        if rm:
            if not alvo_mod or _norm(rm) != alvo_mod:
                continue
            score += 2
        if rn:
            if not alvo_nivel or _norm(rn) != alvo_nivel:
                continue
            score += 2

        score += 0.01 if r.get("titulo") else 0
        if score > melhor_score:
            melhor_score = score
            melhor = r

    return melhor


def rotulo_variante(row: dict) -> str:
    partes = []
    if row.get("carga_horaria"):
        partes.append(str(row["carga_horaria"]))
    else:
        partes.append("Qualquer carga")
    if row.get("modalidade"):
        partes.append(str(row["modalidade"]))
    if row.get("nivel"):
        partes.append(str(row["nivel"]))
    base = " · ".join(partes)
    if row.get("titulo"):
        return f"{row['titulo']} ({base})"
    return base
