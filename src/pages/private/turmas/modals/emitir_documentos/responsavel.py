import streamlit as st
from .data import (
    fetch_responsaveis,
    fetch_responsaveis_do_curso,
    label_responsavel,
    dados_resp_de_registro,
    resolver_responsavel,
)


def ui_selecionar_responsavel(
    tid: str,
    tipo_documento: str,
    curso_id: str | None = None,
    responsavel_id_turma: str | None = None,
    empresa: dict | None = None,
    turma: dict | None = None,
) -> dict:
    """Select de RT com pré-seleção: ART da turma → turma RT → curso → is_default."""
    from .data import resolver_responsavel_art

    art_ativa = bool((turma or {}).get("possui_art")) or bool(
        (empresa or {}).get("possui_art")
    )
    if art_ativa:
        art = resolver_responsavel_art()
        if art:
            origem = "turma" if (turma or {}).get("possui_art") else "empresa"
            st.info(
                f"**Possui ART** (configurado na {origem}): responsável técnico fixo "
                f"**{art.get('nome') or 'Andreia Freitas'}**."
            )
            return art
        st.warning(
            "Turma/empresa marcada com **Possui ART**, mas o cadastro "
            "**Andreia Freitas** não foi encontrado em Responsáveis Técnicos. "
            "Cadastre-a ou desmarque a flag na turma."
        )

    responsaveis = [r for r in fetch_responsaveis() if r.get("is_active", True)]

    if not responsaveis:
        st.warning("Nenhum responsável técnico ativo encontrado. Usando padrão.")
        return resolver_responsavel(
            curso_id=curso_id, empresa=empresa, turma=turma
        )

    # Preferidos do curso no topo da lista
    preferidos_ids: set[str] = set()
    if curso_id:
        for r in fetch_responsaveis_do_curso(curso_id):
            if r.get("id"):
                preferidos_ids.add(str(r["id"]))

    ordenados = sorted(
        responsaveis,
        key=lambda r: (
            0 if str(r.get("id")) in preferidos_ids else 1,
            (r.get("nome") or "").lower(),
        ),
    )

    opcoes: dict[str, dict] = {}
    for r in ordenados:
        lbl = label_responsavel(r)
        if str(r.get("id")) in preferidos_ids:
            lbl = f"★ {lbl}"
        opcoes[lbl] = r

    # índice padrão
    default_idx = 0
    if responsavel_id_turma:
        for i, r in enumerate(ordenados):
            if str(r.get("id")) == str(responsavel_id_turma):
                default_idx = i
                break
    elif preferidos_ids:
        for i, r in enumerate(ordenados):
            if str(r.get("id")) in preferidos_ids:
                default_idx = i
                break
    else:
        for i, r in enumerate(ordenados):
            if r.get("is_default"):
                default_idx = i
                break

    selecionado = st.selectbox(
        "Responsável Técnico Assinante",
        options=list(opcoes.keys()),
        index=default_idx,
        key=f"sel_resp_{tipo_documento}_{tid}",
        help=(
            "★ = vinculado ao curso desta turma. "
            "O padrão global só é usado se o curso não tiver RT vinculado."
        ),
    )
    return dados_resp_de_registro(opcoes.get(selecionado, {}))
