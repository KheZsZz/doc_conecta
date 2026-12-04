"""Conteúdo programático (PDF no verso do certificado)."""
from __future__ import annotations

import io
import re
import uuid
from functools import lru_cache
from urllib.request import Request, urlopen

from pypdf import PdfReader, PdfWriter

from src.config.database import supabase
from src.utils.pdf_assets import comprimir_pdf

BUCKET = "conteudos-programaticos"

MODALIDADES = [
    "Presencial (Centro de Treinamento)",
    "Presencial (In Company)",
    "EAD",
    "Híbrido",
]

NIVEIS = [
    "Formação",
    "Básico",
    "Intermediário",
    "Avançado",
    "Reciclagem",
    "Palestra",
]


def norm_carga(valor) -> str:
    m = re.search(r"\d+", str(valor or ""))
    return m.group(0) if m else ""


def norm_modalidade(valor) -> str:
    s = (valor or "").strip().lower()
    if not s:
        return ""
    if s.startswith("presencial"):
        if "company" in s or "in company" in s:
            return "presencial_in_company"
        return "presencial"
    if "ead" in s or "distância" in s or "distancia" in s or "online" in s:
        return "ead"
    if "híbrid" in s or "hibrid" in s:
        return "hibrido"
    return s


def norm_nivel(valor) -> str:
    return (valor or "").strip().lower()


def listar_por_curso(curso_id: str, so_ativos: bool = True) -> list[dict]:
    if not curso_id:
        return []
    try:
        q = (
            supabase.table("conteudos_programaticos")
            .select("*")
            .eq("curso_id", curso_id)
            .order("created_at", desc=True)
        )
        if so_ativos:
            q = q.eq("ativo", True)
        res = q.execute()
        return res.data if res and isinstance(res.data, list) else []
    except Exception:
        return []


def _score_match(row: dict, carga: str, modalidade: str, nivel: str) -> int | None:
    """Quanto maior, melhor. None = incompatível."""
    rc = norm_carga(row.get("carga_horaria"))
    rm = norm_modalidade(row.get("modalidade"))
    rn = norm_nivel(row.get("nivel"))

    score = 0
    if rc:
        if not carga or rc != carga:
            return None
        score += 4
    if rm:
        if not modalidade or rm != modalidade:
            return None
        score += 2
    if rn:
        if not nivel or rn != nivel:
            return None
        score += 1
    return score


def resolver_conteudo(
    curso_id: str | None,
    carga_horaria=None,
    modalidade=None,
    nivel=None,
) -> dict | None:
    """Escolhe o PDF mais específico para a turma."""
    if not curso_id:
        return None
    rows = listar_por_curso(str(curso_id), so_ativos=True)
    if not rows:
        return None

    carga = norm_carga(carga_horaria)
    mod = norm_modalidade(modalidade)
    niv = norm_nivel(nivel)

    melhor = None
    melhor_score = -1
    for row in rows:
        if not row.get("pdf_url"):
            continue
        sc = _score_match(row, carga, mod, niv)
        if sc is None:
            continue
        if sc > melhor_score:
            melhor_score = sc
            melhor = row
    return melhor


def resolver_para_turma(turma: dict, curso: dict | None = None) -> dict | None:
    curso_id = (turma or {}).get("curso_id") or (curso or {}).get("id")
    return resolver_conteudo(
        curso_id,
        carga_horaria=(turma or {}).get("carga_horaria"),
        modalidade=(turma or {}).get("modalidade"),
        nivel=(turma or {}).get("nivel"),
    )


@lru_cache(maxsize=32)
def baixar_pdf_url(url: str) -> bytes:
    if not url:
        return b""
    req = Request(str(url), headers={"User-Agent": "doc-conecta/1.0"})
    with urlopen(req, timeout=30) as resp:
        data = resp.read()
    if not data.startswith(b"%PDF"):
        raise ValueError("Arquivo baixado não é um PDF válido.")
    return data


def anexar_verso(pdf_frente: bytes, pdf_verso: bytes) -> bytes:
    """Frente (gerada) + páginas do PDF de verso."""
    if not pdf_verso:
        return pdf_frente
    writer = PdfWriter()
    for page in PdfReader(io.BytesIO(pdf_frente)).pages:
        writer.add_page(page)
    for page in PdfReader(io.BytesIO(pdf_verso)).pages:
        writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return comprimir_pdf(out.getvalue())


def aplicar_verso_se_houver(
    pdf_frente: bytes,
    turma: dict | None = None,
    curso: dict | None = None,
    verso_bytes: bytes | None = None,
) -> bytes:
    """Aplica verso. Se verso_bytes for passado, não baixa de novo (lote)."""
    try:
        if verso_bytes is None:
            row = resolver_para_turma(turma or {}, curso)
            if not row:
                return pdf_frente
            verso_bytes = baixar_pdf_url(str(row.get("pdf_url") or ""))
        if not verso_bytes:
            return pdf_frente
        return anexar_verso(pdf_frente, verso_bytes)
    except Exception:
        # Não derruba a emissão se o verso falhar
        return pdf_frente


def upload_pdf(arquivo, curso_id: str) -> tuple[str | None, str | None]:
    """Retorna (url_publica, path_storage) ou (None, None)."""
    if arquivo is None or not curso_id:
        return None, None
    try:
        nome_orig = getattr(arquivo, "name", "verso.pdf") or "verso.pdf"
        ext = nome_orig.rsplit(".", 1)[-1].lower() if "." in nome_orig else "pdf"
        if ext != "pdf":
            raise ValueError("Envie um arquivo .pdf")
        raw = arquivo.getvalue() if hasattr(arquivo, "getvalue") else arquivo.read()
        if not raw or not raw.startswith(b"%PDF"):
            raise ValueError("Arquivo PDF inválido.")
        path = f"{curso_id}/{uuid.uuid4().hex}.pdf"
        bucket = supabase.storage.from_(BUCKET)
        bucket.upload(
            path,
            raw,
            file_options={"content-type": "application/pdf", "upsert": "true"},
        )
        url = bucket.get_public_url(path)
        return url, path
    except Exception as e:
        raise RuntimeError(f"Falha no upload do PDF: {e}") from e


def inserir_conteudo(
    *,
    curso_id: str,
    pdf_url: str,
    pdf_path: str | None = None,
    nome_arquivo: str | None = None,
    carga_horaria: str | None = None,
    modalidade: str | None = None,
    nivel: str | None = None,
) -> dict:
    payload = {
        "curso_id": curso_id,
        "pdf_url": pdf_url,
        "pdf_path": pdf_path,
        "nome_arquivo": nome_arquivo,
        "carga_horaria": (carga_horaria or "").strip() or None,
        "modalidade": (modalidade or "").strip() or None,
        "nivel": (nivel or "").strip() or None,
        "ativo": True,
    }
    res = supabase.table("conteudos_programaticos").insert(payload).execute()
    return (res.data or [{}])[0]


def desativar_conteudo(conteudo_id: str) -> None:
    supabase.table("conteudos_programaticos").update({"ativo": False}).eq(
        "id", conteudo_id
    ).execute()


def rotulo_variante(row: dict) -> str:
    partes = []
    if row.get("carga_horaria"):
        partes.append(str(row["carga_horaria"]))
    else:
        partes.append("Qualquer carga")
    if row.get("modalidade"):
        partes.append(str(row["modalidade"]))
    else:
        partes.append("Qualquer modalidade")
    if row.get("nivel"):
        partes.append(str(row["nivel"]))
    else:
        partes.append("Qualquer nível")
    return " · ".join(partes)
