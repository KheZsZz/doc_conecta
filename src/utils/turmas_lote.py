"""Leitura e importacao em lote de turmas a partir de planilha."""
from __future__ import annotations

import io
import re
import unicodedata
from datetime import datetime
from typing import Any

import pandas as pd

from src.config.database import supabase

COLUNAS_MODELO = [
    "CNPJ",
    "NOME EMPRESA",
    "ENDERECO",
    "RESPONSAVEL",
    "TELEFONE",
    "EMAIL",
    "UNIDADE",
    "SIGLA CURSO",
    "CURSO",
    "DATA TREINAMENTO",
    "CARGA HORARIA",
    "MODALIDADE",
    "NIVEL",
    "INSTRUTOR",
    "CT",
    "TITULO",
]


def _pick_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    mapa = {str(c).strip().lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in mapa:
            return mapa[cand.lower()]
    for key, orig in mapa.items():
        for cand in candidates:
            if cand.lower() in key or key in cand.lower():
                return orig
    return None


def normalizar_cnpj(val) -> str:
    return re.sub(r"\D", "", str(val or ""))


def _cel(row, col) -> str:
    if col is None:
        return ""
    v = row.get(col)
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    return str(v).strip()


def _parse_data(val) -> str | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if hasattr(val, "strftime"):
        try:
            return val.strftime("%Y-%m-%d")
        except Exception:
            pass
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "nat"):
        return None
    s = s.split(" ")[0].split("T")[0].strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except Exception:
            continue
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(s[:10], fmt).strftime("%Y-%m-%d")
        except Exception:
            continue
    try:
        n = float(str(val).strip())
        if 30000 < n < 60000:
            base = datetime(1899, 12, 30)
            return (base + pd.Timedelta(days=n)).strftime("%Y-%m-%d")
    except Exception:
        pass
    return None


def data_iso_para_br(iso: str) -> str:
    try:
        return datetime.strptime(str(iso)[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except Exception:
        return str(iso or "")


def _parse_carga(val) -> str:
    """Normaliza carga horária (evita bug 8.0 -> 80 ao tirar o ponto do float)."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return "8 Horas"
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        n = int(round(float(val)))
        if n <= 0:
            return "8 Horas"
        return f"{n} Horas" if n != 1 else "1 Hora"
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none"):
        return "8 Horas"
    s_num = s.replace(",", ".").split()[0]
    try:
        n = int(round(float(s_num)))
        if n <= 0:
            return "8 Horas"
        return f"{n} Horas" if n != 1 else "1 Hora"
    except Exception:
        pass
    dig = re.sub(r"\D", "", s)
    if dig:
        n = int(dig)
        return f"{n} Horas" if n != 1 else "1 Hora"
    return s


def _sem_acento(s: str) -> str:
    nk = unicodedata.normalize("NFKD", s or "")
    return "".join(ch for ch in nk if not unicodedata.combining(ch))


def _norm_key(s: str) -> str:
    s = _sem_acento(s or "")
    return re.sub(r"\s+", " ", s.strip().lower())


def _norm_unidade(s: str) -> str:
    return _norm_key(s or "")


def _chave_empresa(cnpj: str, unidade: str) -> str:
    return f"{normalizar_cnpj(cnpj)}|{_norm_unidade(unidade)}"


def ler_planilha_turmas(arquivo_bytes: bytes) -> tuple[list[dict[str, Any]], list[str]]:
    df = pd.read_excel(io.BytesIO(arquivo_bytes))
    df.columns = [str(c).strip() for c in df.columns]

    col_cnpj = _pick_col(df, ["CNPJ", "cnpj"])
    col_emp = _pick_col(
        df, ["NOME EMPRESA", "EMPRESA", "RAZAO SOCIAL", "RAZÃO SOCIAL", "CLIENTE"]
    )
    col_end = _pick_col(df, ["ENDERECO", "ENDEREÇO", "FULL_ADDRESS", "ADDRESS"])
    col_resp = _pick_col(df, ["RESPONSAVEL", "RESPONSÁVEL", "CONTATO NOME"])
    col_tel = _pick_col(df, ["TELEFONE", "PHONE", "CELULAR", "CONTATO"])
    col_email = _pick_col(df, ["EMAIL", "E-MAIL", "E_MAIL"])
    col_unid = _pick_col(df, ["UNIDADE", "SIGLA UNIDADE", "PLANTA"])
    col_sigla = _pick_col(df, ["SIGLA CURSO", "SIGLA", "ACRONYM"])
    col_curso = _pick_col(df, ["CURSO", "TREINAMENTO", "NOME CURSO"])
    col_data = _pick_col(
        df, ["DATA TREINAMENTO", "DATA", "DATA DO TREINAMENTO", "DATA_TREINAMENTO"]
    )
    col_carga = _pick_col(df, ["CARGA HORARIA", "CARGA", "CARGA_HORARIA", "HORAS"])
    col_mod = _pick_col(df, ["MODALIDADE", "MODALITY"])
    col_nivel = _pick_col(df, ["NIVEL", "NÍVEL", "LEVEL"])
    col_inst = _pick_col(
        df,
        [
            "INSTRUTOR",
            "INSTRUTOR TITULAR",
            "NOME INSTRUTOR",
            "NOME COMPLETO INSTRUTOR",
        ],
    )
    col_ct = _pick_col(df, ["CT", "CENTRO", "CT RESPONSAVEL", "LOCAL"])
    col_titulo = _pick_col(df, ["TITULO", "TÍTULO", "TITULO TURMA"])

    faltando = []
    if not col_cnpj:
        faltando.append("CNPJ")
    if not col_emp:
        faltando.append("NOME EMPRESA")
    if not col_data:
        faltando.append("DATA TREINAMENTO")
    if not col_sigla and not col_curso:
        faltando.append("SIGLA CURSO ou CURSO")
    if faltando:
        return [], [f"Colunas obrigatórias ausentes: {', '.join(faltando)}"]

    linhas: list[dict[str, Any]] = []
    erros: list[str] = []

    for idx, row in df.iterrows():
        nlinha = int(idx) + 2
        cnpj = normalizar_cnpj(_cel(row, col_cnpj))
        nome_emp = _cel(row, col_emp)
        data = _parse_data(row.get(col_data) if col_data else None)
        sigla = re.sub(r"[^A-Z0-9]", "", _cel(row, col_sigla).upper())
        curso_nome = _cel(row, col_curso)
        instrutor_nome = _cel(row, col_inst)
        unidade = _cel(row, col_unid)

        if not cnpj and not nome_emp and not data:
            continue

        if not cnpj or len(cnpj) < 11:
            erros.append(f"Linha {nlinha}: CNPJ inválido ({cnpj or 'vazio'}).")
            continue
        cnpj = cnpj.zfill(14) if len(cnpj) <= 14 else cnpj[:14]

        if not nome_emp:
            erros.append(f"Linha {nlinha}: nome da empresa obrigatório.")
            continue
        if not data:
            raw = _cel(row, col_data)
            erros.append(
                f"Linha {nlinha}: data inválida ({raw or 'vazia'}). "
                f"Use o padrão brasileiro DD/MM/AAAA (ex.: 15/10/2026)."
            )
            continue
        if not sigla and not curso_nome:
            erros.append(f"Linha {nlinha}: informe SIGLA CURSO ou CURSO.")
            continue

        if not unidade:
            erros.append(
                f"Linha {nlinha}: UNIDADE vazia — "
                f"recomendado preencher para distinguir plantas com o mesmo CNPJ."
            )

        linhas.append(
            {
                "linha": nlinha,
                "cnpj": cnpj,
                "nome_empresa": nome_emp,
                "endereco": _cel(row, col_end),
                "responsavel": _cel(row, col_resp),
                "telefone": re.sub(r"\D", "", _cel(row, col_tel)) or _cel(row, col_tel),
                "email": _cel(row, col_email),
                "unidade": unidade,
                "sigla_curso": sigla,
                "curso_nome": curso_nome,
                "data_treinamento": data,
                "data_treinamento_br": data_iso_para_br(data),
                "carga_horaria": _parse_carga(
                    row.get(col_carga) if col_carga else None
                ),
                "modalidade": _cel(row, col_mod) or "In Company",
                "nivel": _cel(row, col_nivel) or "Formação",
                "instrutor": instrutor_nome,
                "ct": _cel(row, col_ct),
                "titulo": _cel(row, col_titulo),
            }
        )

    return linhas, erros


def _cache_empresas() -> dict[str, dict]:
    """Chave: cnpj|unidade_normalizada -> cliente."""
    out: dict[str, dict] = {}
    try:
        res = supabase.table("clients").select("*").execute()
        for r in res.data or []:
            dig = normalizar_cnpj(r.get("cnpj"))
            if not dig:
                continue
            key = _chave_empresa(dig, r.get("sigla") or "")
            out[key] = r
    except Exception:
        pass
    return out


def _cache_cursos() -> tuple[dict[str, dict], dict[str, dict]]:
    by_sigla: dict[str, dict] = {}
    by_nome: dict[str, dict] = {}
    try:
        res = supabase.table("cursos").select("*").execute()
        for r in res.data or []:
            sig = re.sub(r"[^A-Z0-9]", "", str(r.get("sigla") or "").upper())
            if sig:
                by_sigla[sig] = r
            nome = _norm_key(r.get("name") or "")
            if nome:
                by_nome[nome] = r
    except Exception:
        pass
    return by_sigla, by_nome


def _cache_instrutores() -> dict[str, dict]:
    out: dict[str, dict] = {}
    try:
        res = supabase.table("instrutores").select("*").execute()
        for r in res.data or []:
            key = _norm_key(r.get("name") or "")
            if key:
                out[key] = r
    except Exception:
        pass
    return out


def _cache_cts() -> dict[str, dict]:
    out: dict[str, dict] = {}
    try:
        res = supabase.table("cts").select("*").execute()
        for r in res.data or []:
            key = _norm_key(r.get("name") or "")
            if key:
                out[key] = r
    except Exception:
        pass
    return out


def resolver_ou_criar_empresa(
    linha: dict,
    cache: dict[str, dict],
) -> tuple[dict | None, str | None, bool]:
    """
    Resolve empresa por CNPJ + UNIDADE.
    Mesmo CNPJ com unidades diferentes = registros distintos (via sigla).
    UNIDADE NUNCA entra no name / razão social.
    """
    cnpj = linha["cnpj"]
    unidade = (linha.get("unidade") or "").strip()
    key = _chave_empresa(cnpj, unidade)

    if key in cache:
        if cache[key].get("ativo") is False:
            return None, (
                f"empresa {cache[key].get('name') or cnpj} está desativada; "
                "reative-a para incluir novas turmas"
            ), False
        return cache[key], None, False

    nome = linha["nome_empresa"].strip()
    payload = {
        "name": nome,
        "cnpj": cnpj,
        "full_address": linha.get("endereco") or None,
        "responsavel": linha.get("responsavel") or None,
        "phone": linha.get("telefone") or None,
        "email": linha.get("email") or None,
        "sigla": unidade or None,
    }

    try:
        res = supabase.table("clients").insert(payload).execute()
        emp = res.data[0] if res and res.data else payload
        if emp.get("id"):
            cache[key] = emp
        return emp, None, True
    except Exception as e:
        msg = str(e)
        if "duplicate" in msg.lower() or "unique" in msg.lower() or "23505" in msg:
            try:
                q = supabase.table("clients").select("*").eq("cnpj", cnpj)
                if unidade:
                    q = q.eq("sigla", unidade)
                res = q.limit(5).execute()
                rows = res.data if res and res.data else []
                if rows:
                    emp = rows[0]
                    cache[key] = emp
                    return emp, None, False
                res = (
                    supabase.table("clients")
                    .select("*")
                    .eq("cnpj", cnpj)
                    .limit(5)
                    .execute()
                )
                rows = res.data if res and res.data else []
                if rows and (not unidade or (rows[0].get("sigla") or "") == unidade):
                    emp = rows[0]
                    cache[key] = emp
                    return emp, None, False
            except Exception:
                pass
            try:
                payload["name"] = f"{nome} ({cnpj[-6:]})"
                res = supabase.table("clients").insert(payload).execute()
                emp = res.data[0] if res and res.data else payload
                if emp.get("id"):
                    cache[key] = emp
                return emp, None, True
            except Exception as e2:
                return None, f"Falha ao criar empresa/unidade: {e2}", False
        return None, f"Falha ao criar empresa: {e}", False


def _resolver_curso_raw(
    linha: dict,
    by_sigla: dict[str, dict],
    by_nome: dict[str, dict],
) -> tuple[dict | None, str | None]:
    sig = re.sub(r"[^A-Z0-9]", "", str(linha.get("sigla_curso") or "").upper())
    if sig and sig in by_sigla:
        return by_sigla[sig], None
    nome = _norm_key(linha.get("curso_nome") or "")
    if nome and nome in by_nome:
        return by_nome[nome], None
    if nome:
        for k, v in by_nome.items():
            if nome in k or k in nome:
                return v, None
    ref = sig or linha.get("curso_nome") or "?"
    return None, f"Curso não encontrado: {ref}"


def _resolver_instrutor_raw(
    nome: str,
    cache: dict[str, dict],
    fallback: dict | None,
) -> tuple[dict | None, str | None]:
    nome = (nome or "").strip()
    if nome:
        key = _norm_key(nome)
        if key in cache:
            return cache[key], None
        candidatos = []
        for k, v in cache.items():
            if key == k:
                return v, None
            if key in k or k in key:
                candidatos.append((len(k), v))
        if len(candidatos) == 1:
            return candidatos[0][1], None
        if len(candidatos) > 1:
            candidatos.sort(key=lambda x: -x[0])
            return candidatos[0][1], None
        return (
            None,
            f"Instrutor não encontrado: '{nome}'. "
            f"Use o nome completo igual ao cadastro de instrutores.",
        )
    if fallback:
        return fallback, None
    return None, "Instrutor não informado e nenhum padrão disponível"


def resolver_ct(
    nome: str,
    cache: dict[str, dict],
    fallback: dict | None,
) -> tuple[dict | None, str | None]:
    def _inativo(ct: dict) -> str:
        return f"CT {ct.get('name') or nome} está desativado; reative-o para incluir novas turmas"

    if nome:
        key = _norm_key(nome)
        if key in cache:
            if cache[key].get("ativo") is False:
                return None, _inativo(cache[key])
            return cache[key], None
        for k, v in cache.items():
            if key in k or k in key:
                if v.get("ativo") is False:
                    return None, _inativo(v)
                return v, None
        return None, f"CT não encontrado: {nome}"
    if fallback:
        if fallback.get("ativo") is False:
            return None, _inativo(fallback)
        return fallback, None
    return None, "CT não informado e nenhum padrão disponível"


def resolver_curso(linha: dict, by_sigla: dict[str, dict], by_nome: dict[str, dict]):
    curso, err = _resolver_curso_raw(linha, by_sigla, by_nome)
    if curso and curso.get("ativo") is False:
        return None, f"Curso {curso.get('name')} está desativado; reative-o para incluir novas turmas"
    return curso, err


def resolver_instrutor(nome: str, cache: dict[str, dict], fallback: dict | None):
    inst, err = _resolver_instrutor_raw(nome, cache, fallback)
    if inst and inst.get("is_active") is False:
        return None, f"Instrutor {inst.get('name')} está inativo; reative-o para incluir novas turmas"
    return inst, err


def montar_titulo(linha: dict, curso: dict) -> str:
    if linha.get("titulo"):
        return linha["titulo"]
    sig = curso.get("sigla") or ""
    nome_c = curso.get("name") or "Treinamento"
    emp = linha.get("nome_empresa") or ""
    unid = linha.get("unidade") or ""
    data_br = linha.get("data_treinamento_br") or data_iso_para_br(
        linha.get("data_treinamento") or ""
    )
    partes = [sig or nome_c, emp]
    if unid:
        partes.append(unid)
    partes.append(data_br)
    return " - ".join(partes)[:200]


def _chave_turma_unica(client_id, data, curso_id, ct_id) -> str:
    return f"{client_id or ''}|{str(data or '')[:10]}|{curso_id or ''}|{ct_id or ''}"


def _cache_chaves_turmas_existentes() -> set[str]:
    """Carrega chaves client+data+curso+CT já existentes (paginado)."""
    chaves: set[str] = set()
    try:
        page = 1000
        start = 0
        while start < 20_000:
            res = (
                supabase.table("turmas")
                .select("client_id, data_treinamento, curso_id, ct_id")
                .order("data_treinamento", desc=True)
                .range(start, start + page - 1)
                .execute()
            )
            batch = res.data if res and isinstance(res.data, list) else []
            for trow in batch:
                chaves.add(
                    _chave_turma_unica(
                        trow.get("client_id"),
                        trow.get("data_treinamento"),
                        trow.get("curso_id"),
                        trow.get("ct_id"),
                    )
                )
            if len(batch) < page:
                break
            start += page
    except Exception:
        pass
    return chaves


def importar_turmas_lote(
    linhas: list[dict],
    *,
    instrutor_padrao_id: str | None = None,
    ct_padrao_id: str | None = None,
) -> dict[str, Any]:
    cache_emp = _cache_empresas()
    by_sigla, by_nome = _cache_cursos()
    cache_inst = _cache_instrutores()
    cache_ct = _cache_cts()

    fb_inst = None
    if instrutor_padrao_id:
        for v in cache_inst.values():
            if v.get("id") == instrutor_padrao_id:
                fb_inst = v
                break
    if not fb_inst and cache_inst:
        fb_inst = next(iter(cache_inst.values()))

    fb_ct = None
    cts_ativos = [v for v in cache_ct.values() if v.get("ativo") is not False]
    if ct_padrao_id:
        for v in cache_ct.values():
            if v.get("id") == ct_padrao_id:
                fb_ct = v
                break
    if not fb_ct and cts_ativos:
        for v in cts_ativos:
            if "conecta" in (v.get("name") or "").lower():
                fb_ct = v
                break
        if not fb_ct:
            fb_ct = cts_ativos[0]

    criadas = 0
    empresas_novas = 0
    ignoradas = 0
    erros: list[str] = []
    detalhes: list[dict] = []
    avisos: list[str] = []
    chaves_existentes = _cache_chaves_turmas_existentes()

    for linha in linhas:
        n = linha["linha"]
        emp, err_emp, nova = resolver_ou_criar_empresa(linha, cache_emp)
        if err_emp or not emp:
            erros.append(f"Linha {n}: {err_emp or 'empresa inválida'}")
            continue
        if nova:
            empresas_novas += 1

        curso, err_c = resolver_curso(linha, by_sigla, by_nome)
        if err_c or not curso:
            erros.append(f"Linha {n}: {err_c}")
            continue

        inst, err_i = resolver_instrutor(
            linha.get("instrutor") or "", cache_inst, fb_inst
        )
        if err_i or not inst:
            erros.append(f"Linha {n}: {err_i}")
            continue

        ct, err_ct = resolver_ct(linha.get("ct") or "", cache_ct, fb_ct)
        if err_ct or not ct:
            erros.append(f"Linha {n}: {err_ct}")
            continue

        titulo = montar_titulo(linha, curso)
        data_t = linha["data_treinamento"]
        chave = _chave_turma_unica(
            emp.get("id"), data_t, curso.get("id"), ct.get("id")
        )
        if chave in chaves_existentes:
            ignoradas += 1
            avisos.append(
                f"Linha {n}: turma já existe "
                f"(empresa={emp.get('name')}, data={linha.get('data_treinamento_br') or data_iso_para_br(data_t)}, "
                f"curso={curso.get('sigla') or curso.get('name')}, CT={ct.get('name')}) — ignorada."
            )
            continue

        payload = {
            "titulo": titulo,
            "data_treinamento": data_t,
            "curso_id": curso.get("id"),
            "instrutor_id": inst.get("id"),
            "client_id": emp.get("id"),
            "ct_id": ct.get("id"),
            "modalidade": linha.get("modalidade") or "In Company",
            "nivel": linha.get("nivel") or "Formação",
            "carga_horaria": linha.get("carga_horaria") or "8 Horas",
            "documento_emitido": False,
        }

        try:
            supabase.table("turmas").insert(payload).execute()
            criadas += 1
            chaves_existentes.add(chave)
            detalhes.append(
                {
                    "linha": n,
                    "titulo": titulo,
                    "empresa": emp.get("name"),
                    "unidade": linha.get("unidade") or emp.get("sigla") or "",
                    "empresa_nova": nova,
                    "curso": curso.get("sigla") or curso.get("name"),
                    "instrutor": inst.get("name"),
                    "data": linha.get("data_treinamento_br")
                    or data_iso_para_br(data_t),
                }
            )
        except Exception as e:
            erros.append(f"Linha {n}: erro ao criar turma: {e}")

    return {
        "criadas": criadas,
        "empresas_novas": empresas_novas,
        "ignoradas": ignoradas,
        "erros": erros,
        "avisos": avisos,
        "detalhes": detalhes,
    }


def gerar_modelo_planilha() -> bytes:
    df = pd.DataFrame(
        [
            {
                "CNPJ": "07.032.886/0001-02",
                "NOME EMPRESA": "LOGISTICA AMBIENTAL DE SAO PAULO S.A. - LOGA",
                "ENDERECO": "Av. do Estado, 300 - Bom Retiro, São Paulo/SP",
                "RESPONSAVEL": "Ygor Danilo de Souza Silva",
                "TELEFONE": "",
                "EMAIL": "YDSilva@loga.com.br",
                "UNIDADE": "LOGA",
                "SIGLA CURSO": "NR23",
                "CURSO": "",
                "DATA TREINAMENTO": "15/10/2026",
                "CARGA HORARIA": "8",
                "MODALIDADE": "In Company",
                "NIVEL": "Formação",
                "INSTRUTOR": "",
                "CT": "Conecta",
                "TITULO": "",
            },
            {
                "CNPJ": "07.032.886/0001-02",
                "NOME EMPRESA": "LOGISTICA AMBIENTAL DE SAO PAULO S.A. - LOGA",
                "ENDERECO": "Av. do Estado, 300 - Bom Retiro, São Paulo/SP",
                "RESPONSAVEL": "Ygor Danilo de Souza Silva",
                "TELEFONE": "",
                "EMAIL": "YDSilva@loga.com.br",
                "UNIDADE": "LOGA 2",
                "SIGLA CURSO": "NR35",
                "CURSO": "",
                "DATA TREINAMENTO": "16/10/2026",
                "CARGA HORARIA": "8",
                "MODALIDADE": "In Company",
                "NIVEL": "Formação",
                "INSTRUTOR": "",
                "CT": "Conecta",
                "TITULO": "",
            },
        ]
    )
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Turmas")
    return buf.getvalue()
