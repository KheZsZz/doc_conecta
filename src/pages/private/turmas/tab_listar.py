import html
import re
from datetime import datetime

import streamlit as st

import streamlit.components.v1 as components

from src.utils.campos_documento import flags_documento

from src.config.database import supabase
from src.auth.permissions import ct_id_atual, is_consulta
from src.pages.private.turmas.helpers import so_digitos
from src.pages.private.turmas.modals import (
    modal_adicionar_aluno,
    modal_editar_matriculas,
    modal_editar_turma,
    modal_emitir_documentacao,
)


def _fmt_data_br(data_str) -> str:
    if not data_str:
        return "—"
    s = str(data_str)[:10]
    try:
        return datetime.strptime(s, "%Y-%m-%d").strftime("%d/%m/%Y")
    except Exception:
        return s


ABERTA_KEY = "turmas_card_aberto"

_SVG_PESSOA = (
    '<svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor" aria-hidden="true">'
    '<path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm0 2c-3.3 0-8 1.7-8 5v1h16v-1c0-3.3-4.7-5-8-5Z"/></svg>'
)
_SVG_GRUPO = (
    '<svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor" aria-hidden="true">'
    '<path d="M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Zm7.5 0a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM9 13c-2.7 0-7 '
    '1.3-7 4v2h14v-2c0-2.7-4.3-4-7-4Zm7.5 0c-.4 0-.8 0-1.3.1 1.1.8 1.8 1.9 1.8 3.4V19h5v-2c0-2.6-3.6-4-5.5-4Z"/></svg>'
)

_CSS_CARDS = """
<style>
  .tc { display:grid; grid-template-columns: 1fr auto; row-gap:.28rem; column-gap:1rem;
        font-size:.92rem; line-height:1.3; padding:.15rem 0 .45rem; }
  .tc-data { font-weight:700; font-size:.95rem; display:flex; align-items:center; gap:.5rem; }
  .tc-ct, .tc-carga, .tc-qtd { text-align:right; white-space:nowrap; }
  .tc-ct { font-size:.78rem; font-weight:600; text-transform:uppercase; letter-spacing:.04em; opacity:.7; }
  .tc-empresa { font-weight:600; font-size:1.02rem; }
  .tc-cnpj { display:flex; align-items:center; gap:.35rem; justify-content:flex-end; white-space:nowrap;
             opacity:.75; font-size:.86rem; font-variant-numeric:tabular-nums; }
  /* faixa de 8px colada na borda direita: verde = emitido, vermelho = não emitido */
  [class*="st-key-card_ok_"] { box-shadow: inset -8px 0 0 #1e7e34; }
  [class*="st-key-card_pend_"] { box-shadow: inset -8px 0 0 #c0392b; }
  [class*="st-key-card_"] { padding:0 !important; overflow:hidden; }
  .tc-curso, .tc-carga { opacity:.85; }
  .tc-inst, .tc-qtd { display:flex; align-items:center; gap:.35rem; opacity:.75; font-size:.86rem; }
  .tc-qtd { justify-content:flex-end; }
  .tc-status { font-size:.68rem; font-weight:700; text-transform:uppercase; letter-spacing:.05em;
               padding:.1rem .5rem; border-radius:999px; }
  .tc-status.pend { background:rgba(192,57,43,.14); color:#c0392b; }
  .tc-status.ok { background:rgba(30,126,52,.13); color:#1e7e34; }
  .tc-det { display:grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
            gap:.55rem 1.2rem; margin:.4rem 0 .9rem; font-size:.88rem; }
  .tc-det div span { display:block; font-size:.7rem; font-weight:600; text-transform:uppercase;
                     letter-spacing:.05em; opacity:.6; }
  .tc-det code { font-size:.78rem; word-break:break-all; }
  /* botão = barra lateral esquerda, na altura total do card */
  [class*="st-key-card_"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [class*="st-key-toggle_"]) { gap:0 !important; align-items:stretch !important; flex-wrap:nowrap !important; }
  [class*="st-key-card_"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [class*="st-key-toggle_"]) > [data-testid="stColumn"]:has([class*="st-key-toggle_"]) {
      flex:0 0 5.2rem !important; min-width:5.2rem !important; width:5.2rem !important; align-self:stretch !important; }
  [class*="st-key-card_"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [class*="st-key-toggle_"]) > [data-testid="stColumn"]:last-child {
      flex:1 1 auto !important; min-width:0 !important; padding:.8rem calc(8px + 1rem) 1.1rem .9rem; }
  [class*="st-key-card_"] [data-testid="stColumn"]:has([class*="st-key-toggle_"]) div, [class*="st-key-card_"] [data-testid="stColumn"]:has([class*="st-key-toggle_"]) button,
  [class*="st-key-card_"] [data-testid="stColumn"]:has([class*="st-key-toggle_"]) span:not([data-testid="stIconMaterial"]) { height:100% !important; width:100% !important; }
  [class*="st-key-toggle_"] button { width:100% !important; min-width:100% !important; min-height:100% !important; justify-content:center;
      padding:0; border-radius:0 !important; border:0 !important; border-right:1px solid rgba(26,95,158,.25) !important;
      background:rgba(26,95,158,.08) !important; }
  [class*="st-key-toggle_"] button:hover { background:rgba(26,95,158,.18) !important; }
  [class*="st-key-toggle_"] button span[data-testid="stIconMaterial"] { font-size:2.2rem; color:#1a5f9e; }
  @media (max-width: 640px) {
    [class*="st-key-card_"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [class*="st-key-toggle_"]) > [data-testid="stColumn"]:has([class*="st-key-toggle_"]) {
        flex:0 0 3.4rem !important; min-width:3.4rem !important; width:3.4rem !important; }
    .tc { grid-template-columns: 1fr; }
    .tc-ct, .tc-carga, .tc-qtd, .tc-cnpj { text-align:left; justify-content:flex-start; }
  }
</style>
"""


def _esc(v) -> str:
    return html.escape(str(v if v not in (None, "") else "—"))


def _toggle_card(tid: str) -> None:
    abertos: set = st.session_state.setdefault(ABERTA_KEY, set())
    if tid in abertos:
        abertos.discard(tid)
    else:
        abertos.add(tid)


def _flags_txt(t: dict) -> str:
    f = flags_documento(t)
    ativos = [n for k, n in (("rg", "RG"), ("nasc", "Nascimento"), ("email", "E-mail")) if f[k]]
    return ", ".join(ativos) if ativos else "Somente nome e CPF"


def _qtd_matriculas(t: dict) -> int:
    m = t.get("matriculas")
    if isinstance(m, list) and m and isinstance(m[0], dict):
        return int(m[0].get("count") or 0)
    return 0


def _fmt_cnpj(v) -> str:
    d = "".join(ch for ch in str(v or "") if ch.isdigit())
    if len(d) == 14:
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    return str(v or "").strip()


_SVG_PREDIO = (
    '<svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor" aria-hidden="true">'
    '<path d="M4 21V5a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v4h5a1 1 0 0 1 1 1v11h-6v-4h-4v4H4Zm3-14v2h2V7H7Zm0 4v2h2v-2H7Zm0 4v2h2v-2H7Zm8-2v2h2v-2h-2Zm0 4v2h2v-2h-2Z"/></svg>'
)
_SVG_COPIAR = (
    '<svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor" aria-hidden="true">'
    '<path d="M16 1H5a2 2 0 0 0-2 2v13h2V3h11V1Zm3 4H9a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2Zm0 16H9V7h10v14Z"/></svg>'
)
def _componente_id(tid: str) -> None:
    """ID da turma com ícone de copiar (iframe: o markdown do Streamlit remove JS)."""
    tid_js = html.escape(str(tid), quote=True)
    components.html(
        f"""
<style>
  html,body {{ margin:0; background:transparent; }}
  #r {{ display:flex; align-items:center; gap:6px; font:11px ui-monospace,Menlo,monospace; opacity:.62; height:22px; }}
  button {{ all:unset; cursor:pointer; display:inline-flex; padding:3px; border-radius:5px; }}
  button:hover {{ background:rgba(128,128,128,.25); }}
  button.ok {{ color:#1e7e34; opacity:1; }}
</style>
<div id="r"><span>{tid_js}</span>
<button id="b" title="Copiar ID">{_SVG_COPIAR}</button></div>
<script>
  try {{ document.body.style.color = getComputedStyle(parent.document.body).color; }} catch(e) {{}}
  const b = document.getElementById('b'), t = "{tid_js}";
  function ok() {{ b.classList.add('ok'); b.title='Copiado!'; setTimeout(()=>{{b.classList.remove('ok'); b.title='Copiar ID';}},1200); }}
  b.onclick = () => {{
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t).then(ok, fb); else fb();
  }};
  function fb() {{ const a=document.createElement('textarea'); a.value=t; document.body.appendChild(a); a.select();
    try {{ document.execCommand('copy'); ok(); }} catch(e) {{}} document.body.removeChild(a); }}
</script>
""",
        height=24,
    )


def _html_card(data_br, status_doc, ct_nome, empresa, curso, carga, instrutor, qtd,
               tid="", cnpj="") -> str:
    status = (
        '<span class="tc-status ok">Emitido</span>'
        if status_doc
        else '<span class="tc-status pend">Pendente</span>'
    )
    pessoas = f"{qtd} pessoa" + ("" if qtd == 1 else "s")
    cnpj_fmt = _fmt_cnpj(cnpj)
    cnpj_html = (
        f'<div class="tc-cnpj">{_SVG_PREDIO}{_esc(cnpj_fmt)}</div>' if cnpj_fmt else "<div></div>"
    )
    return f"""
<div class="tc">
  <div class="tc-data">{_esc(data_br)} {status}</div>
  <div class="tc-ct">{_esc(ct_nome)}</div>
  <div class="tc-empresa">{_esc(empresa)}</div>
  {cnpj_html}
  <div class="tc-curso">{_esc(curso)}</div>
  <div class="tc-carga">{_esc(carga)}</div>
  <div class="tc-inst">{_SVG_PESSOA}{_esc(instrutor)}</div>
  <div class="tc-qtd">{_SVG_GRUPO}{_esc(pessoas)}</div>
</div>
"""


TURMAS_POR_PAGINA = 100  # teto: 100 turmas por página
MAX_EMPRESAS_BUSCA = 200  # limite de empresas no filtro por nome/CNPJ (tamanho da URL)
PAG_KEY = "turmas_pagina_atual"
SIG_KEY = "turmas_filtros_sig"

_SELECT_TURMAS = (
    "id, titulo, modalidade, nivel, carga_horaria, data_treinamento, "
    "documento_emitido, created_at, instrutor_id, client_id, ct_id, "
    "cursos(name), instrutores(id, name), clients(id, name, cnpj, sigla), cts(id, name), "
    "matriculas(count)"
)
_UUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)


def _expr_busca(termo: str) -> tuple[str | None, bool]:
    """Monta o filtro `or` do PostgREST (título, empresa/sigla/CNPJ ou id exato).

    Retorna (expressão | None, truncado). `truncado` indica que mais empresas
    casaram do que o limite MAX_EMPRESAS_BUSCA.
    """
    termo = (termo or "").strip()
    if not termo:
        return None, False

    # vírgula, parênteses e curingas quebrariam a sintaxe do filtro
    t = re.sub(r"[,()%*\\]", " ", termo)
    t = re.sub(r"\s+", " ", t).strip()
    if not t:
        return None, False

    partes = [f"titulo.ilike.%{t}%"]
    if _UUID_RE.fullmatch(termo):
        partes.append(f"id.eq.{termo}")

    filtros_cli = [f"name.ilike.%{t}%", f"sigla.ilike.%{t}%", f"cnpj.ilike.%{t}%"]
    if re.fullmatch(r"[\d.\-/\s]+", t):
        dig = so_digitos(t)
        if dig:
            filtros_cli.append(f"cnpj.ilike.%{dig}%")

    truncado = False
    try:
        res = (
            supabase.table("clients")
            .select("id")
            .or_(",".join(filtros_cli))
            .limit(MAX_EMPRESAS_BUSCA + 1)
            .execute()
        )
        ids = [str(r["id"]) for r in (res.data or []) if r.get("id")]
        if len(ids) > MAX_EMPRESAS_BUSCA:
            ids = ids[:MAX_EMPRESAS_BUSCA]
            truncado = True
        if ids:
            partes.append(f"client_id.in.({','.join(ids)})")
    except Exception:
        pass

    return ",".join(partes), truncado


def _aplicar_filtros(q, f: dict):
    if f.get("ct_id"):
        q = q.eq("ct_id", f["ct_id"])
    if f.get("status") == "Pendentes":
        q = q.eq("documento_emitido", False)
    elif f.get("status") == "Emitidos":
        q = q.eq("documento_emitido", True)
    if f.get("instrutor_id"):
        q = q.eq("instrutor_id", f["instrutor_id"])
    if f.get("data_de"):
        q = q.gte("data_treinamento", f["data_de"].isoformat())
    if f.get("data_ate"):
        q = q.lte("data_treinamento", f["data_ate"].isoformat())
    if f.get("expr_busca"):
        q = q.or_(f["expr_busca"])
    return q


def _contar_turmas(f: dict) -> int:
    q = supabase.table("turmas").select("id", count="exact")
    res = _aplicar_filtros(q, f).limit(1).execute()
    return int(res.count or 0)


def _buscar_pagina(f: dict, pagina: int) -> list[dict]:
    ini = (pagina - 1) * TURMAS_POR_PAGINA
    fim = ini + TURMAS_POR_PAGINA - 1
    ultimo_erro: Exception | None = None
    # pendentes primeiro; depois mais recentes; `id` como desempate (páginas estáveis)
    for col_ord in ("created_at", "data_treinamento"):
        try:
            q = supabase.table("turmas").select(_SELECT_TURMAS)
            q = _aplicar_filtros(q, f)
            res = (
                q.order("documento_emitido")
                .order(col_ord, desc=True)
                .order("id")
                .range(ini, fim)
                .execute()
            )
            return list(res.data or [])
        except Exception as e:
            ultimo_erro = e
    raise ultimo_erro  # type: ignore[misc]


def _ir_pagina(p: int) -> None:
    st.session_state[PAG_KEY] = p


def _render_paginacao(pagina: int, total_paginas: int, sufixo: str) -> None:
    if total_paginas <= 1:
        return
    c1, c2, c3, c4, c5 = st.columns([1, 1, 3, 1, 1])
    c1.button(
        "",
        icon=":material/first_page:",
        key=f"pag_primeira_{sufixo}",
        disabled=pagina <= 1,
        on_click=_ir_pagina,
        args=(1,),
        use_container_width=True,
        help="Primeira página",
    )
    c2.button(
        "",
        icon=":material/chevron_left:",
        key=f"pag_ant_{sufixo}",
        disabled=pagina <= 1,
        on_click=_ir_pagina,
        args=(pagina - 1,),
        use_container_width=True,
        help="Página anterior",
    )
    c3.markdown(
        f"<div style='text-align:center;padding-top:0.4rem'>"
        f"Página <b>{pagina}</b> de <b>{total_paginas}</b></div>",
        unsafe_allow_html=True,
    )
    c4.button(
        "",
        icon=":material/chevron_right:",
        key=f"pag_prox_{sufixo}",
        disabled=pagina >= total_paginas,
        on_click=_ir_pagina,
        args=(pagina + 1,),
        use_container_width=True,
        help="Próxima página",
    )
    c5.button(
        "",
        icon=":material/last_page:",
        key=f"pag_ultima_{sufixo}",
        disabled=pagina >= total_paginas,
        on_click=_ir_pagina,
        args=(total_paginas,),
        use_container_width=True,
        help="Última página",
    )


def _excluir_turma(tid: str) -> tuple[bool, str]:
    """Remove matrículas da turma e depois a turma."""
    try:
        supabase.table("matriculas").delete().eq("turma_id", tid).execute()
        supabase.table("turmas").delete().eq("id", tid).execute()
        return True, "Turma excluída com sucesso."
    except Exception as e:
        return False, str(e)


@st.dialog("Excluir turma", width="small")
def modal_excluir_turma(tid: str, titulo: str, qtd_alunos: int):
    st.warning(
        f"Tem certeza que deseja excluir a turma **{titulo}**?\n\n"
        f"Isso remove também as **{qtd_alunos}** matrícula(s) vinculadas. "
        "Esta ação não pode ser desfeita."
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Cancelar", use_container_width=True, key=f"cancel_del_{tid}"):
            st.rerun()
    with c2:
        if st.button(
            "Excluir definitivamente",
            type="primary",
            use_container_width=True,
            key=f"confirm_del_{tid}",
        ):
            ok, msg = _excluir_turma(tid)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(f"Erro ao excluir: {msg}")


def render_tab_listar():
    st.subheader("Painel de Turmas e Emissão de Documentos")

    _ct_user = ct_id_atual() if is_consulta() else None
    if _ct_user:
        st.caption("Exibindo apenas turmas do **seu CT**.")

    # CTs para filtro (usuário sem CT vinculado vê todos)
    opcoes_ct = ["Todos"]
    mapa_ct: dict[str, str] = {}
    try:
        res_cts = supabase.table("cts").select("id, name").order("name").execute()
        if res_cts and res_cts.data:
            for c in res_cts.data:
                nome = (c.get("name") or "Sem nome").strip()
                if not nome:
                    continue
                opcoes_ct.append(nome)
                mapa_ct[nome] = c.get("id")
    except Exception:
        pass

    col1, col2, col_ct = st.columns(3)
    with col1:
        busca_turma = st.text_input(
            "Buscar (título, empresa ou CNPJ)",
            placeholder="Título, nome da empresa ou CNPJ...",
        )
    with col2:
        filtro_status = st.selectbox(
            "Status dos Documentos", ["Todos", "Pendentes", "Emitidos"]
        )
    with col_ct:
        if _ct_user:
            # Usuário de CT: filtro travado no próprio CT
            nome_ct_user = next(
                (n for n, i in mapa_ct.items() if i == _ct_user), "Seu CT"
            )
            st.selectbox(
                "CT",
                [nome_ct_user],
                index=0,
                key="filtro_ct_turmas",
                disabled=True,
            )
            filtro_ct = nome_ct_user
        else:
            filtro_ct = st.selectbox("CT", opcoes_ct, key="filtro_ct_turmas")

    col_d1, col_d2, col_inst = st.columns(3)
    with col_d1:
        data_de = st.date_input(
            "Data treinamento (de)",
            value=None,
            format="DD/MM/YYYY",
            key="filtro_data_de",
        )
    with col_d2:
        data_ate = st.date_input(
            "Data treinamento (até)",
            value=None,
            format="DD/MM/YYYY",
            key="filtro_data_ate",
        )
    with col_inst:
        opcoes_instrutor = ["Todos"]
        mapa_instrutor: dict[str, str] = {}
        try:
            res_inst = (
                supabase.table("instrutores")
                .select("id, name")
                .order("name")
                .execute()
            )
            if res_inst and res_inst.data:
                for i in res_inst.data:
                    nome = i.get("name") or "Sem nome"
                    opcoes_instrutor.append(nome)
                    mapa_instrutor[nome] = i.get("id")
        except Exception:
            pass
        filtro_instrutor = st.selectbox("Instrutor", opcoes_instrutor)

    try:
        filtros = {
            "ct_id": _ct_user
            or (mapa_ct.get(filtro_ct) if filtro_ct != "Todos" else None),
            "status": filtro_status,
            "instrutor_id": (
                mapa_instrutor.get(filtro_instrutor)
                if filtro_instrutor != "Todos"
                else None
            ),
            "data_de": data_de,
            "data_ate": data_ate,
            "busca": busca_turma.strip(),
        }

        # Mudou qualquer filtro -> volta para a página 1
        assinatura = tuple(str(v) for v in filtros.values())
        if st.session_state.get(SIG_KEY) != assinatura:
            st.session_state[SIG_KEY] = assinatura
            st.session_state[PAG_KEY] = 1

        expr_busca, busca_truncada = _expr_busca(filtros["busca"])
        filtros["expr_busca"] = expr_busca

        total = _contar_turmas(filtros)
        if total == 0:
            st.info(
                "Nenhuma turma encontrada com os filtros aplicados."
                if any(
                    filtros[k]
                    for k in ("busca", "data_de", "data_ate", "instrutor_id")
                )
                or filtro_status != "Todos"
                or filtro_ct != "Todos"
                else "Nenhuma turma encontrada."
            )
            return

        total_paginas = max(1, -(-total // TURMAS_POR_PAGINA))
        pagina = min(max(int(st.session_state.get(PAG_KEY, 1)), 1), total_paginas)
        st.session_state[PAG_KEY] = pagina

        turmas_exibir = _buscar_pagina(filtros, pagina)
        if not turmas_exibir:
            st.info("Nenhuma turma encontrada com os filtros aplicados.")
            return

        ini = (pagina - 1) * TURMAS_POR_PAGINA
        st.caption(
            f"{total} turma(s) · mostrando {ini + 1}–{ini + len(turmas_exibir)} · "
            "pendentes de documento no topo; mais recentes primeiro."
        )
        if busca_truncada:
            st.warning(
                f"A busca casa com muitas empresas; só as primeiras {MAX_EMPRESAS_BUSCA} "
                "entram no filtro por empresa. Refine o termo para ver todas."
            )

        _render_paginacao(pagina, total_paginas, "topo")

        st.markdown(_CSS_CARDS, unsafe_allow_html=True)
        abertos: set = st.session_state.setdefault(ABERTA_KEY, set())

        for t in turmas_exibir:
            tid = t.get("id")
            data_trein = str(t.get("data_treinamento", ""))[:10]
            data_br = _fmt_data_br(data_trein)
            status_doc = bool(t.get("documento_emitido", False))
            curso_nome = (t.get("cursos") or {}).get("name") or "Curso não informado"
            empresa_nome = (t.get("clients") or {}).get("name") or "Sem empresa vinculada"
            empresa_id = (t.get("clients") or {}).get("id") or t.get("client_id")
            _cnpj = ((t.get("clients") or {}).get("cnpj") or "").strip()
            ct_id = (t.get("cts") or {}).get("id") or t.get("ct_id")
            ct_nome = (t.get("cts") or {}).get("name") or "—"
            instrutor_nome = (t.get("instrutores") or {}).get("name") or "Sem instrutor"
            titulo = t.get("titulo") or "Sem título"
            carga = t.get("carga_horaria") or "—"
            qtd = _qtd_matriculas(t)
            aberto = tid in abertos

            with st.container(border=True, key=f"card_{'ok' if status_doc else 'pend'}_{tid}"):
                c_btn, c_card = st.columns([0.06, 0.94], gap="small")
                with c_btn:
                    st.button(
                        "",
                        key=f"toggle_{tid}",
                        icon=":material/expand_less:" if aberto else ":material/expand_more:",
                        type="tertiary",
                        help="Fechar detalhes" if aberto else "Abrir detalhes",
                        on_click=_toggle_card,
                        args=(tid,),
                    )
                with c_card:
                    _componente_id(tid)
                    st.markdown(
                        _html_card(
                            data_br, status_doc, ct_nome, empresa_nome,
                            curso_nome, carga, instrutor_nome, qtd,
                            tid=tid, cnpj=_cnpj,
                        ),
                        unsafe_allow_html=True,
                    )
                    if aberto:
                        st.divider()
                        st.markdown(
                            f"""
        <div class="tc-det">
          <div><span>Título</span>{_esc(titulo)}</div>
          <div><span>Modalidade</span>{_esc(t.get('modalidade'))}</div>
          <div><span>Nível</span>{_esc(t.get('nivel'))}</div>
          <div><span>Documentos</span>{'Emitidos' if status_doc else 'Pendentes'}</div>
          <div><span>RG / Nascimento / E-mail nos documentos</span>{_esc(_flags_txt(t))}</div>
        </div>
        """,
                            unsafe_allow_html=True,
                        )

                        c1, c2, c3, c4, c5 = st.columns(5)
                        with c1:
                            if st.button(
                                "Documentos",
                                key=f"docs_{tid}",
                                icon=":material/description:",
                                type="primary",
                                use_container_width=True,
                            ):
                                modal_emitir_documentacao(tid, titulo, empresa_id, ct_id)
                        with c2:
                            if st.button(
                                "Editar",
                                key=f"edit_{tid}",
                                icon=":material/edit:",
                                use_container_width=True,
                            ):
                                modal_editar_turma(tid)
                        with c3:
                            if st.button(
                                "Aluno",
                                key=f"add_{tid}",
                                icon=":material/person_add:",
                                use_container_width=True,
                            ):
                                modal_adicionar_aluno(
                                    tid, titulo, empresa_id, data_trein, t.get("carga_horaria")
                                )
                        with c4:
                            if st.button(
                                "Matrículas",
                                key=f"mat_{tid}",
                                icon=":material/group:",
                                use_container_width=True,
                            ):
                                modal_editar_matriculas(tid, titulo)
                        with c5:
                            if st.button(
                                "Excluir",
                                key=f"del_{tid}",
                                icon=":material/delete:",
                                use_container_width=True,
                            ):
                                modal_excluir_turma(tid, titulo, qtd)

        _render_paginacao(pagina, total_paginas, "base")

    except Exception as e:
        st.error(f"Erro ao listar turmas: {e}")
