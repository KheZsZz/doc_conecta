import os
import re
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from datetime import datetime as _dt

import streamlit as st

from src.auth.permissions import exigir_permissao, ct_id_atual
from src.pages.private.turmas.helpers import label_empresa, so_digitos
from src.utils.pacote_grupo import (
    empresas_do_grupo,
    empresas_por_ids,
    gerar_docs_turma,
    listar_cts_completo,
    listar_grupos,
    listar_todas_empresas,
    marcar_turmas_emitidas,
    carregar_resolvedor_rt,
    turmas_do_periodo,
)
from src.utils.imprimir_documentacao import _prefetch_maps
from src.ui.styles import page_header

exigir_permissao("pacote_grupo")

TURMAS_POR_LOTE = 3
MAX_WORKERS = 3
JOB = "pkg_job"

page_header(
    "Pacote por período",
    "Gera documentação em lote por intervalo de datas — grupo, todas as empresas ou um CNPJ.",
)

# ---------------------------------------------------------------------------
# Job em andamento / concluído (compartilhado entre as abas)
# ---------------------------------------------------------------------------

job = st.session_state.get(JOB)


def _processar_lote(job: dict) -> None:
    ini = job["idx"]
    lote = job["turmas"][ini : ini + TURMAS_POR_LOTE]
    opts = job["opts"]

    try:
        cursos, instrutores, empresas_lote, mats = _prefetch_maps(lote)
    except Exception:
        cursos, instrutores, empresas_lote, mats = {}, {}, {}, {}

    def _um(turma):
        try:
            tid = str(turma.get("id") or "")
            mats_t = mats.get(tid) or []
            if not all(
                isinstance(m.get("alunos"), dict) and m["alunos"].get("name")
                for m in mats_t
            ):
                mats_t = []
            pre = {
                "curso": cursos.get(str(turma.get("curso_id") or "")),
                "instrutor": instrutores.get(str(turma.get("instrutor_id") or "")),
                "empresa": empresas_lote.get(str(turma.get("client_id") or "")),
                "matriculas": mats_t,
            }
            if job["cts"]:
                pre["ct"] = job["cts"].get(str(turma.get("ct_id") or ""), {})
            return gerar_docs_turma(
                grupo_nome=job["grupo_nome"],
                turma=turma,
                empresas_por_id=job["empresas_por_id"],
                dados_resp=job.get("dados_resp"),
                resolver_rt=job.get("resolver_rt"),
                pre=pre,
                marcar=False,
                **opts,
            )
        except Exception as e:
            titulo = turma.get("titulo") or "Turma"
            return [], {
                "titulo": titulo,
                "gerados": [],
                "erros": [f"{titulo}: {e}"],
                "marcado": False,
                "erro_marca": None,
                "resumo": {
                    "turma": titulo,
                    "data": str(turma.get("data_treinamento") or "")[:10],
                    "empresa": "",
                    "docs": 0,
                    "status": "falhou",
                    "marcado": False,
                },
            }

    workers = min(MAX_WORKERS, len(lote))
    if workers <= 1:
        resultados = [_um(t) for t in lote]
    else:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            resultados = list(ex.map(_um, lote))

    with zipfile.ZipFile(job["zip_path"], "a", zipfile.ZIP_DEFLATED) as zf:
        for arquivos, info in resultados:
            for caminho, dados in arquivos:
                zf.writestr(caminho, dados)
            job["gerados"].extend(info["gerados"])
            job["erros"].extend(info["erros"])
            job["resumo"].append(info["resumo"])
            if info.get("docs_ok") and info.get("tid"):
                job["tids_ok"].append(str(info["tid"]))

    job["idx"] = ini + len(lote)
    if job["idx"] >= len(job["turmas"]):
        job["done"] = True


def _ao_baixar() -> None:
    j = st.session_state.get(JOB)
    if not j or j.get("marcado_ok") is not None:
        return
    ok, falhas = marcar_turmas_emitidas(j["tids_ok"])
    j["marcado_ok"] = ok
    j["falha_marca"] = falhas


def _limpar_job() -> None:
    j = st.session_state.pop(JOB, None)
    if j:
        try:
            os.remove(j["zip_path"])
        except OSError:
            pass


@st.fragment(run_every=1)
def _painel_progresso() -> None:
    j = st.session_state.get(JOB)
    if not j or j["done"]:
        st.rerun()
        return

    total = len(j["turmas"])
    st.subheader("Gerando pacote…")
    barra = st.progress(
        min(j["idx"] / total, 1.0) if total else 1.0,
        text=f"{j['idx']} de {total} turma(s) processada(s)",
    )
    st.caption(
        "Mantenha esta aba aberta. O processamento é feito em etapas curtas "
        "para não estourar o tempo limite."
    )
    if st.button("Cancelar e baixar o que já foi gerado", key="pkg_cancel"):
        j["done"] = True
        j["cancelado"] = True
        st.rerun()
        return

    _processar_lote(j)
    barra.progress(
        min(j["idx"] / total, 1.0) if total else 1.0,
        text=f"{j['idx']} de {total} turma(s) processada(s)",
    )
    if j["done"]:
        st.rerun()


if job and not job["done"]:
    _painel_progresso()
    st.stop()

if job and job["done"]:
    st.subheader("Pacote pronto" if not job.get("cancelado") else "Pacote parcial")
    st.success(
        f"**{len(job['gerados'])}** documento(s) em **{job['idx']}** de "
        f"**{len(job['turmas'])}** turma(s)."
    )
    if job.get("marcado_ok"):
        st.success(
            f"**{len(job['marcado_ok'])}** turma(s) marcada(s) como documentação emitida."
        )
    elif job["tids_ok"]:
        st.info(
            f"As **{len(job['tids_ok'])}** turma(s) com documentos serão marcadas como "
            "emitidas quando você clicar em baixar."
        )
    for f in job.get("falha_marca") or []:
        st.warning(f"Status não atualizado — {f}")
    if job["resumo"]:
        st.dataframe(job["resumo"], use_container_width=True, hide_index=True)
    if job["erros"]:
        with st.expander("Avisos / falhas", expanded=False):
            for e in job["erros"]:
                st.write(f"- {e}")
    if job["gerados"] and os.path.exists(job["zip_path"]):
        with open(job["zip_path"], "rb") as fh:
            zip_bytes = fh.read()
        st.download_button(
            "Baixar pacote (ZIP)",
            data=zip_bytes,
            file_name=job["nome_zip"],
            mime="application/zip",
            width="stretch",
            key="dl_pacote_job",
            on_click=_ao_baixar,
        )
    else:
        st.error("Nenhum documento foi gerado.")
    if st.button("Limpar resultado", key="pkg_clear"):
        _limpar_job()
        st.rerun()
    st.markdown("---")


# ---------------------------------------------------------------------------
# Helpers de UI compartilhados
# ---------------------------------------------------------------------------

def _ui_periodo(prefix: str):
    """Atalhos + datas + status + CT. Retorna (data_inicio, data_fim, filtro_status, ct_id, cts_map)."""
    st.markdown('<div class="df-section-title">Período</div>', unsafe_allow_html=True)
    hoje = date.today()

    inicio_semana = hoje - timedelta(days=hoje.weekday())
    fim_semana = inicio_semana + timedelta(days=6)
    inicio_mes = date(hoje.year, hoje.month, 1)
    if hoje.month == 12:
        fim_mes = date(hoje.year, 12, 31)
    else:
        fim_mes = date(hoje.year, hoje.month + 1, 1) - timedelta(days=1)

    k_di = f"{prefix}_di"
    k_df = f"{prefix}_df"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("Hoje", width="stretch", key=f"{prefix}_btn_hoje"):
            st.session_state[k_di] = hoje
            st.session_state[k_df] = hoje
            st.rerun()
    with c2:
        if st.button("Esta semana", width="stretch", key=f"{prefix}_btn_sem"):
            st.session_state[k_di] = inicio_semana
            st.session_state[k_df] = fim_semana
            st.rerun()
    with c3:
        if st.button("Este mês", width="stretch", key=f"{prefix}_btn_mes"):
            st.session_state[k_di] = inicio_mes
            st.session_state[k_df] = fim_mes
            st.rerun()
    with c4:
        if st.button("Este ano", width="stretch", key=f"{prefix}_btn_ano"):
            st.session_state[k_di] = date(hoje.year, 1, 1)
            st.session_state[k_df] = hoje
            st.rerun()

    def_di = st.session_state.get(k_di, hoje)
    def_df = st.session_state.get(k_df, hoje)

    col_a, col_b = st.columns(2)
    with col_a:
        data_inicio = st.date_input(
            "Data início*",
            value=def_di,
            format="DD/MM/YYYY",
            key=f"{prefix}_di_input",
        )
    with col_b:
        data_fim = st.date_input(
            "Data fim*",
            value=def_df,
            format="DD/MM/YYYY",
            key=f"{prefix}_df_input",
        )

    st.session_state[k_di] = data_inicio
    st.session_state[k_df] = data_fim

    if data_inicio > data_fim:
        st.error("A data início não pode ser maior que a data fim.")
        st.stop()

    filtro_status = st.selectbox(
        "Status das turmas",
        options=["Todas", "Somente pendentes (não emitidas)", "Somente já emitidas"],
        index=1,
        key=f"{prefix}_status",
        help="Ao gerar o pacote, as turmas com documento gerado passam a **emitidas**.",
    )

    _cts_map = listar_cts_completo()
    _ct_usuario = ct_id_atual()
    if _ct_usuario:
        _ct_row = _cts_map.get(str(_ct_usuario)) or {}
        _ct_label = (
            _ct_row.get("name") or _ct_row.get("full_name") or "CT vinculado"
        ).strip()
        st.info(f"Pacote restrito ao CT **{_ct_label}** (vinculado ao seu usuário).")
        ct_id_filtro: str | None = str(_ct_usuario)
    else:
        _opcoes_ct = [("Todos", None)]
        for _cid, _crow in sorted(
            _cts_map.items(),
            key=lambda kv: (kv[1].get("name") or kv[1].get("full_name") or "").lower(),
        ):
            _nome = (_crow.get("name") or _crow.get("full_name") or str(_cid)).strip()
            _opcoes_ct.append((_nome, str(_cid)))
        _labels = [x[0] for x in _opcoes_ct]
        _escolha = st.selectbox(
            "CT / Centro de Treinamento",
            options=_labels,
            index=0,
            key=f"{prefix}_ct",
            help="Filtra as turmas do período por um CT específico.",
        )
        ct_id_filtro = dict(_opcoes_ct).get(_escolha)

    return data_inicio, data_fim, filtro_status, ct_id_filtro, _cts_map


def _ui_documentos(prefix: str) -> dict:
    st.markdown(
        '<div class="df-section-title">Documentos a incluir</div>',
        unsafe_allow_html=True,
    )
    ocol1, ocol2, ocol3 = st.columns(3)
    with ocol1:
        opt_atestado = st.checkbox(
            "Atestado (se o curso exigir)", value=True, key=f"{prefix}_atest"
        )
        opt_cert_emp = st.checkbox(
            "Certificado da empresa", value=True, key=f"{prefix}_cert_emp"
        )
    with ocol2:
        opt_cert_alunos = st.checkbox(
            "Certificados individuais", value=True, key=f"{prefix}_cert_al"
        )
        opt_carteirinhas = st.checkbox(
            "Carteirinhas", value=True, key=f"{prefix}_cart"
        )
    formato_cert = "zip"
    if opt_cert_alunos:
        _fmt = st.radio(
            "Formato dos certificados individuais",
            options=["Um PDF por aluno (ZIP)", "PDF único (1 página por aluno)"],
            index=0,
            horizontal=True,
            key=f"{prefix}_fmt_cert",
        )
        formato_cert = "pdf_unico" if _fmt.startswith("PDF único") else "zip"
    with ocol3:
        opt_lista = st.checkbox("Lista de presença", value=True, key=f"{prefix}_lista")

    return {
        "incluir_atestado": opt_atestado,
        "incluir_cert_empresa": opt_cert_emp,
        "incluir_cert_alunos": opt_cert_alunos,
        "incluir_carteirinhas": opt_carteirinhas,
        "incluir_lista": opt_lista,
        "cert_alunos_formato": formato_cert,
    }


def _novo_zip_path() -> str:
    fd, path = tempfile.mkstemp(suffix=".zip", prefix="pacote_")
    os.close(fd)
    os.remove(path)
    return path


def _slug_rotulo(texto: str) -> str:
    s = re.sub(r"[^\w\-]+", "_", (texto or "").strip(), flags=re.UNICODE)
    return re.sub(r"_+", "_", s).strip("_")[:80] or "pacote"


def _ui_preview_e_gerar(
    *,
    prefix: str,
    client_ids: list[str] | None,
    empresas: list[dict],
    grupo_nome: str,
    rotulo_zip: str,
    data_inicio: date,
    data_fim: date,
    filtro_status: str,
    ct_id_filtro: str | None,
    cts_map: dict,
    opts: dict,
) -> None:
    turmas = turmas_do_periodo(client_ids, data_inicio, data_fim, ct_id=ct_id_filtro)

    if filtro_status == "Somente pendentes (não emitidas)":
        turmas = [t for t in turmas if not t.get("documento_emitido")]
    elif filtro_status == "Somente já emitidas":
        turmas = [t for t in turmas if t.get("documento_emitido")]

    ids_clientes = list({t.get("client_id") for t in turmas if t.get("client_id")})
    if empresas:
        empresas_por_id = {e["id"]: e for e in empresas if e.get("id")}
        faltando = [i for i in ids_clientes if i not in empresas_por_id]
        if faltando:
            empresas_por_id.update(empresas_por_ids(faltando))
    else:
        empresas_por_id = empresas_por_ids(ids_clientes)

    st.subheader(
        f"Turmas no período: **{len(turmas)}** "
        f"({data_inicio.strftime('%d/%m/%Y')} → {data_fim.strftime('%d/%m/%Y')})"
    )

    if not turmas:
        st.info("Nenhuma turma encontrada para o filtro selecionado.")
        return

    preview = []
    for t in turmas:
        emp = empresas_por_id.get(t.get("client_id")) or {}
        ct_row = cts_map.get(str(t.get("ct_id") or "")) or {}
        ct_nome = (ct_row.get("name") or ct_row.get("full_name") or "").strip()
        data_raw = str(t.get("data_treinamento") or "")[:10]
        try:
            data_fmt = _dt.strptime(data_raw, "%Y-%m-%d").strftime("%d/%m/%Y")
        except Exception:
            data_fmt = data_raw
        preview.append(
            {
                "Data": data_fmt,
                "Turma": t.get("titulo") or "",
                "Empresa": emp.get("name") or "",
                "Unidade": emp.get("sigla") or "",
                "CNPJ": emp.get("cnpj") or "",
                "CT": ct_nome,
                "Emitido": "Sim" if t.get("documento_emitido") else "Não",
            }
        )

    st.dataframe(preview, use_container_width=True, hide_index=True)

    if st.button(
        "Gerar pacote de documentação",
        type="primary",
        width="stretch",
        key=f"{prefix}_gerar",
    ):
        rotulo = _slug_rotulo(rotulo_zip)
        if ct_id_filtro:
            _ctn = (cts_map.get(str(ct_id_filtro)) or {}).get("name") or "ct"
            rotulo = f"{rotulo}_{_slug_rotulo(str(_ctn))}"
        st.session_state[JOB] = {
            "turmas": list(turmas),
            "idx": 0,
            "done": False,
            "cancelado": False,
            "zip_path": _novo_zip_path(),
            "gerados": [],
            "erros": [],
            "resumo": [],
            "tids_ok": [],
            "marcado_ok": None,
            "falha_marca": [],
            "cts": listar_cts_completo(),
            "grupo_nome": grupo_nome,
            "empresas_por_id": dict(empresas_por_id),
            "dados_resp": None,
            "resolver_rt": carregar_resolvedor_rt(),
            "opts": dict(opts),
            "nome_zip": (
                f"pacote_{rotulo}_{data_inicio.strftime('%Y%m%d')}_"
                f"{data_fim.strftime('%Y%m%d')}.zip"
            ),
        }
        st.rerun()


# ---------------------------------------------------------------------------
# Abas
# ---------------------------------------------------------------------------

tab_grupo, tab_cnpj = st.tabs(
    ["Grupo / Todas as empresas", "Por CNPJ"]
)

with tab_grupo:
    st.caption(
        "Gera o pacote de **todas as empresas** ou de um **grupo empresarial** "
        "no período escolhido."
    )
    escopo = st.radio(
        "Escopo",
        options=["Todas as empresas", "Grupo empresarial"],
        horizontal=True,
        key="pkg_escopo_grupo",
        help="Todas as empresas = qualquer turma no período, independente de grupo.",
    )

    empresas: list[dict] = []
    grupo_nome = "Todas_Empresas"
    client_ids: list[str] | None = None
    rotulo_zip = "todas_empresas"

    if escopo == "Grupo empresarial":
        grupos = listar_grupos()
        if not grupos:
            st.warning(
                "Nenhum grupo empresarial cadastrado. "
                "Crie um em **Empresas → Grupos Empresariais** ou use **Todas as empresas**."
            )
        else:
            nome_para_id = {
                g.get("nome") or str(g.get("id")): g["id"] for g in grupos
            }
            grupo_nome = st.selectbox(
                "Grupo empresarial*",
                options=list(nome_para_id.keys()),
                key="pkg_sel_grupo",
            )
            grupo_id = nome_para_id[grupo_nome]
            empresas = empresas_do_grupo(grupo_id)
            if not empresas:
                st.warning(f"O grupo **{grupo_nome}** não tem empresas vinculadas.")
            else:
                client_ids = [e["id"] for e in empresas if e.get("id")]
                rotulo_zip = grupo_nome
                with st.expander(
                    f"Empresas do grupo ({len(empresas)})", expanded=False
                ):
                    for e in empresas:
                        unidade = e.get("sigla") or ""
                        extra = f" · {unidade}" if unidade else ""
                        st.caption(
                            f"- {e.get('name')}{extra} — CNPJ {e.get('cnpj') or '—'}"
                        )

    pode_grupo = escopo == "Todas as empresas" or (
        escopo == "Grupo empresarial" and bool(client_ids)
    )
    if pode_grupo:
        data_inicio, data_fim, filtro_status, ct_id_filtro, cts_map = _ui_periodo(
            "grp"
        )
        opts = _ui_documentos("grp")
        _ui_preview_e_gerar(
            prefix="grp",
            client_ids=client_ids,
            empresas=empresas,
            grupo_nome=grupo_nome if escopo == "Grupo empresarial" else "Todas_Empresas",
            rotulo_zip=rotulo_zip,
            data_inicio=data_inicio,
            data_fim=data_fim,
            filtro_status=filtro_status,
            ct_id_filtro=ct_id_filtro,
            cts_map=cts_map,
            opts=opts,
        )


with tab_cnpj:
    st.caption(
        "Gera **toda a documentação** de um **CNPJ** (ou unidade) no período — "
        "ex.: o ano inteiro de um CNPJ específico."
    )

    todas = listar_todas_empresas()
    if not todas:
        st.warning("Nenhuma empresa cadastrada.")
    else:
        busca = st.text_input(
            "Buscar empresa (CNPJ, razão social ou unidade)",
            placeholder="Ex.: 03.007.331/0229-78 ou nome da empresa",
            key="pkg_cnpj_busca",
            help="Digite o CNPJ completo ou parcial, ou parte do nome.",
        )

        termo = (busca or "").strip().lower()
        dig = so_digitos(busca)
        candidatas = todas
        if termo:
            filtradas = []
            for e in todas:
                nome = str(e.get("name") or "").lower()
                unidade = str(e.get("sigla") or "").lower()
                cnpj = str(e.get("cnpj") or "")
                cnpj_d = so_digitos(cnpj)
                if (
                    termo in nome
                    or termo in unidade
                    or termo in cnpj.lower()
                    or (dig and dig in cnpj_d)
                ):
                    filtradas.append(e)
            candidatas = filtradas

        if not candidatas:
            st.info("Nenhuma empresa encontrada com esse filtro.")
        else:
            labels: dict[str, dict] = {}
            for e in sorted(
                candidatas,
                key=lambda x: (
                    (x.get("name") or "").lower(),
                    (x.get("sigla") or "").lower(),
                ),
            ):
                lab = label_empresa(e)
                if lab in labels:
                    lab = f"{lab} [{str(e.get('id', ''))[:8]}]"
                labels[lab] = e

            st.caption(f"{len(labels)} empresa(s) encontrada(s).")
            escolhida_lab = st.selectbox(
                "Empresa / CNPJ*",
                options=list(labels.keys()),
                key="pkg_cnpj_sel",
            )
            emp = labels[escolhida_lab]
            client_ids_cnpj = [emp["id"]] if emp.get("id") else []
            cnpj_txt = emp.get("cnpj") or "sem_cnpj"
            nome_emp = emp.get("name") or "Empresa"
            unidade = emp.get("sigla") or ""

            st.info(
                f"**{nome_emp}**"
                + (f" · {unidade}" if unidade else "")
                + f" — CNPJ **{cnpj_txt}**"
            )

            data_inicio, data_fim, filtro_status, ct_id_filtro, cts_map = _ui_periodo(
                "cnpj"
            )
            opts = _ui_documentos("cnpj")

            rotulo = f"{nome_emp}_{so_digitos(cnpj_txt) or 'cnpj'}"
            if unidade:
                rotulo = f"{rotulo}_{unidade}"

            _ui_preview_e_gerar(
                prefix="cnpj",
                client_ids=client_ids_cnpj,
                empresas=[emp],
                grupo_nome=nome_emp,
                rotulo_zip=rotulo,
                data_inicio=data_inicio,
                data_fim=data_fim,
                filtro_status=filtro_status,
                ct_id_filtro=ct_id_filtro,
                cts_map=cts_map,
                opts=opts,
            )
