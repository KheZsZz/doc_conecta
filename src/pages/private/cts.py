import html
import mimetypes
import uuid
from io import BytesIO

import streamlit as st

from src.config.database import supabase
from src.utils.qrcode_turma import link_cadastro_ct, qrcode_png

st.title("Centros de Treinamento (CTs)")

tab_listar, tab_cadastrar = st.tabs(["Listar CTs", "Cadastrar CT"])


def _content_type(arquivo_upload) -> str:
    ct = (getattr(arquivo_upload, "type", None) or "").strip()
    if ct:
        return ct
    nome = getattr(arquivo_upload, "name", "") or ""
    guess, _ = mimetypes.guess_type(nome)
    if guess:
        return guess
    ext = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    return {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
    }.get(ext, "application/octet-stream")


def fazer_upload_arquivo(arquivo_upload, bucket_name: str, prefixo: str):
    """
    Envia arquivo para o Storage do Supabase e devolve a URL pública.
    """
    if arquivo_upload is None:
        return None

    try:
        extensao = (arquivo_upload.name.rsplit(".", 1)[-1] or "png").lower()
        if extensao not in ("png", "jpg", "jpeg", "webp"):
            extensao = "png"
        nome_arquivo = f"{prefixo}_{uuid.uuid4().hex}.{extensao}"
        file_bytes = arquivo_upload.getvalue()
        if not file_bytes:
            st.error("Arquivo vazio — selecione a imagem novamente.")
            return None

        mime = _content_type(arquivo_upload)
        bucket = supabase.storage.from_(bucket_name)

        # supabase-py aceita bytes ou file-like; tenta várias formas
        last_err = None
        for options in (
            {"content-type": mime, "upsert": "true"},
            {"content-type": mime, "x-upsert": "true"},
            {"content-type": mime},
        ):
            try:
                bucket.upload(nome_arquivo, file_bytes, file_options=options)
                last_err = None
                break
            except TypeError:
                try:
                    bucket.upload(
                        path=nome_arquivo,
                        file=file_bytes,
                        file_options=options,
                    )
                    last_err = None
                    break
                except Exception as e:
                    last_err = e
            except Exception as e:
                last_err = e
                try:
                    bucket.upload(
                        nome_arquivo, BytesIO(file_bytes), file_options=options
                    )
                    last_err = None
                    break
                except Exception as e2:
                    last_err = e2

        if last_err is not None:
            raise last_err

        url = bucket.get_public_url(nome_arquivo)
        if isinstance(url, str):
            # remove query string residual se houver
            return url.split("?")[0]
        return url
    except Exception as e:
        msg = str(e)
        st.error(f"Erro ao fazer upload ({bucket_name}/{prefixo}): {msg}")
        if "Bucket not found" in msg or "not found" in msg.lower():
            st.info(
                f"Confira no Supabase Storage se o bucket **`{bucket_name}`** existe "
                "e está **público**."
            )
        if (
            "row-level security" in msg.lower()
            or "policy" in msg.lower()
            or "403" in msg
            or "401" in msg
            or "unauthorized" in msg.lower()
            or "permission" in msg.lower()
        ):
            st.info(
                "O Storage está bloqueando o upload (policy). "
                "No Supabase → Storage → Policies do bucket, libere **INSERT** "
                "(e SELECT) para o role do app (`anon` / `authenticated`)."
            )
            st.code(
                f"""-- Policies sugeridas para o bucket {bucket_name}
CREATE POLICY "public_read_{bucket_name}"
ON storage.objects FOR SELECT
USING (bucket_id = '{bucket_name}');

CREATE POLICY "public_insert_{bucket_name}"
ON storage.objects FOR INSERT
WITH CHECK (bucket_id = '{bucket_name}');

CREATE POLICY "public_update_{bucket_name}"
ON storage.objects FOR UPDATE
USING (bucket_id = '{bucket_name}');
""",
                language="sql",
            )
        if "413" in msg or "too large" in msg.lower():
            st.info("Arquivo muito grande. Use PNG/JPG com poucos MB.")
        return None


_ICO = {
    "empresa": "M12 7V3H2v18h20V7H12zM6 19H4v-2h2v2zm0-4H4v-2h2v2zm0-4H4V9h2v2zm0-4H4V5h2v2zm4 12H8v-2h2v2zm0-4H8v-2h2v2zm0-4H8V9h2v2zm0-4H8V5h2v2zm10 12h-8v-2h2v-2h-2v-2h2v-2h-2V9h8v10zm-2-8h-2v2h2v-2zm0 4h-2v2h2v-2z",
    "cnpj": "M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z",
    "endereco": "M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z",
    "telefone": "M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z",
    "imagem": "M21 19V5c0-1.1-.9-2-2-2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2zM8.5 13.5l2.5 3.01L14.5 12l4.5 6H5l3.5-4.5z",
    "cartao": "M20 4H4c-1.11 0-1.99.89-1.99 2L2 18c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V6c0-1.11-.89-2-2-2zm0 14H4v-6h16v6zm0-10H4V6h16v2z",
    "ok": "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z",
    "alerta": "M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z",
}

_CSS_CT = """
<style>
  .ctc { display:flex; flex-direction:column; gap:.4rem; padding:.2rem 0; }
  .ctc-l { display:flex; align-items:flex-start; gap:.6rem; line-height:1.35; min-width:0; }
  .ctc-l svg { flex:0 0 auto; margin-top:.12rem; opacity:.65; }
  .ctc-nome { font-weight:700; font-size:1.15rem; }
  .ctc-razao { font-weight:600; }
  .ctc-cnpj { font-variant-numeric:tabular-nums; opacity:.9; }
  .ctc-sec { opacity:.78; font-size:.92rem; }
  .ctc-vazio { opacity:.4; font-style:italic; }
  .ctc-sep { opacity:.5; margin:0 .3rem; }
  .ctc-chips { display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.15rem; }
  .ctc-chip { display:inline-flex; align-items:center; gap:.35rem; font-size:.8rem; font-weight:600;
      padding:.2rem .6rem; border-radius:999px; border:1px solid rgba(128,128,128,.3); }
  .ctc-chip svg { margin:0; opacity:1; }
  .ctc-chip.ok { color:#1e7e34; border-color:rgba(30,126,52,.45); background:rgba(30,126,52,.08); }
  .ctc-chip.no { color:#b9770e; border-color:rgba(185,119,14,.45); background:rgba(185,119,14,.08); }
  .ctc-logo { display:flex; align-items:center; justify-content:center; height:110px; padding:.5rem;
      border-radius:10px; border:1px solid rgba(128,128,128,.25); background:light-dark(#ffffff, #3b4048); overflow:hidden; }
  .ctc-logo img { max-width:100%; max-height:100%; object-fit:contain; }
  .ctc-logo span { opacity:.5; font-size:.85rem; color:light-dark(#555555, #e8eef5); }
  /* faixa de 8px na borda direita: verde = ativo, vermelha = desativado */
  [class*="st-key-ct_card_"] { padding-right:8px !important; transition: box-shadow .2s ease; }
  [class*="st-key-ct_card_on_"] { box-shadow: inset -8px 0 0 #1e7e34; }
  [class*="st-key-ct_card_off_"] { box-shadow: inset -8px 0 0 #c0392b; }
  [class*="st-key-ct_card_off_"] .ctc-nome, [class*="st-key-ct_card_off_"] .ctc-razao,
  [class*="st-key-ct_card_off_"] .ctc-cnpj, [class*="st-key-ct_card_off_"] .ctc-sec { opacity:.6; }
  [class*="st-key-ct_card_off_"] .ctc-logo { opacity:.6; }
  [class*="st-key-ct_card_"] [data-testid="stColumn"]:last-child { padding:.3rem calc(8px + .9rem) .3rem .6rem; }
  /* sombra + animação dos botões (padrão das demais telas) */
  [class*="st-key-ct_card_"] .stButton > button {
    transition: transform .15s ease, box-shadow .2s ease, filter .15s ease, background-color .15s ease !important;
    box-shadow: 0 1px 3px rgba(0,0,0,.12);
  }
  [class*="st-key-ct_card_"] .stButton > button:hover {
    transform: translateY(-1px); box-shadow: 0 4px 12px rgba(26,95,158,.28); filter: brightness(1.04);
  }
  [class*="st-key-ct_card_"] .stButton > button:active { transform: translateY(0); box-shadow: 0 1px 2px rgba(0,0,0,.15); }
  @media (max-width: 640px) { .ctc-logo { height:80px; } }
</style>
"""


def _svg(tipo: str, size: int = 18) -> str:
    return (
        f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="currentColor" aria-hidden="true">'
        f'<path d="{_ICO[tipo]}"/></svg>'
    )


def _linha(tipo: str, conteudo: str) -> str:
    return f'<div class="ctc-l">{_svg(tipo)}<div>{conteudo}</div></div>'


def _fmt_cnpj(v) -> str:
    d = "".join(ch for ch in str(v or "") if ch.isdigit())
    if len(d) == 14:
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    return str(v or "").strip()


def _fmt_fone(v) -> str:
    d = "".join(ch for ch in str(v or "") if ch.isdigit())
    if len(d) == 11:
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}) {d[2:6]}-{d[6:]}"
    return str(v or "").strip()


def _chip(tipo: str, rotulo: str, ok: bool) -> str:
    cls = "ok" if ok else "no"
    ico = "ok" if ok else "alerta"
    txt = f"{rotulo}" if ok else f"{rotulo} pendente"
    return f'<span class="ctc-chip {cls}">{_svg(ico, 14)}{_svg(tipo, 14)}{html.escape(txt)}</span>'


def _html_logo(url) -> str:
    css = _CSS_CT
    if (url or "").strip():
        corpo = f'<img src="{html.escape(str(url).strip(), quote=True)}" alt="Logo">'
    else:
        corpo = "<span>Sem logo</span>"
    return css + f'<div class="ctc-logo">{corpo}</div>'


def _html_ct(ct: dict) -> str:
    esc = lambda v: html.escape(str(v or "").strip())  # noqa: E731
    vazio = lambda t: f'<span class="ctc-vazio">{t}</span>'  # noqa: E731
    razao = esc(ct.get("full_name"))
    cnpj = _fmt_cnpj(ct.get("cnpj"))
    linha_razao = (
        f'<span class="ctc-razao">{razao}</span>' if razao else vazio("Razão social não informada")
    ) + '<span class="ctc-sep">|</span>' + (
        f'<span class="ctc-cnpj">{esc(cnpj)}</span>' if cnpj else vazio("CNPJ não informado")
    )
    end = esc(ct.get("full_address"))
    fone = esc(_fmt_fone(ct.get("phone")))
    return (
        '<div class="ctc">'
        + _linha("empresa", f'<span class="ctc-nome">{esc(ct.get("name")) or "Sem nome"}</span>')
        + _linha("cnpj", linha_razao)
        + _linha("endereco", f'<span class="ctc-sec">{end}</span>' if end else vazio("Endereço não informado"))
        + _linha("telefone", f'<span class="ctc-sec">{fone}</span>' if fone else vazio("Telefone não informado"))
        + '<div class="ctc-chips">'
        + _chip("imagem", "Fundo de certificado", bool(ct.get("fundo_certificado_url")))
        + _chip("cartao", "Fundo de carteirinha", bool(ct.get("fundo_carteirinha_url")))
        + "</div></div>"
    )


def _definir_ativo_ct(ct_id, ativo: bool) -> tuple[bool, str]:
    try:
        supabase.table("cts").update({"ativo": ativo}).eq("id", ct_id).execute()
        return True, ""
    except Exception as e:
        if "ativo" in str(e).lower():
            return False, "A coluna `ativo` ainda não existe. Rode sql/2026-12-04_cts_ativo.sql no Supabase."
        return False, f"Erro ao atualizar o CT: {e}"


@st.dialog("QR Code de cadastro do CT")
def modal_qrcode_ct(ct_id, nome):
    link = link_cadastro_ct(str(ct_id))
    png = qrcode_png(link)
    st.markdown(f"**{nome}**")
    st.image(png, width=280)
    st.caption(
        "Ao ler, o aluno vê apenas as turmas deste CT com a data de hoje e documentos "
        "ainda não emitidos, escolhe a sua e preenche o cadastro."
    )
    st.code(link, language=None)
    st.download_button(
        "Baixar QR Code (PNG)",
        data=png,
        file_name=f"qrcode_ct_{str(nome)[:40].replace(' ', '_')}.png",
        mime="image/png",
        type="primary",
        width="stretch",
    )
    st.link_button("Abrir formulário", link, width="stretch")


@st.dialog("Editar Centro de Treinamento", width="large")
def modal_editar_ct(
    ct_id,
    name_atual,
    full_name_atual,
    cnpj_atual,
    phone_atual,
    address_atual,
    logo_atual,
    fundo_cert_atual,
    fundo_cart_atual,
):
    # Uploaders FORA do form — no Streamlit, file_uploader dentro de form
    # frequentemente não envia o arquivo no submit.
    st.markdown("**Logomarca**")
    if logo_atual:
        st.image(logo_atual, width=160, caption="Logo atual")
    nova_logo = st.file_uploader(
        "Nova logomarca (PNG, JPG, WEBP)",
        type=["png", "jpg", "jpeg", "webp"],
        key=f"up_edit_logo_{ct_id}",
    )
    if nova_logo is not None:
        st.image(nova_logo, width=160, caption="Prévia da nova logo")

    st.markdown("---")
    st.markdown("**Fundo de certificado**")
    if fundo_cert_atual:
        st.image(fundo_cert_atual, width=160, caption="Fundo certificado atual")
    novo_fundo_cert = st.file_uploader(
        "Novo fundo de certificado",
        type=["png", "jpg", "jpeg", "webp"],
        key=f"up_edit_fundo_{ct_id}",
    )

    st.markdown("---")
    st.markdown("**Fundo de carteirinha**")
    if fundo_cart_atual:
        st.image(fundo_cart_atual, width=160, caption="Fundo carteirinha atual")
    novo_fundo_cart = st.file_uploader(
        "Novo fundo de carteirinha",
        type=["png", "jpg", "jpeg", "webp"],
        key=f"up_edit_fundo_cart_{ct_id}",
    )

    st.markdown("---")
    with st.form(f"form_editar_ct_{ct_id}"):
        novo_name = st.text_input("Nome Fantasia / Apelido do CT*", value=name_atual)
        novo_full_name = st.text_input(
            "Razão Social (Nome Completo)", value=full_name_atual or ""
        )

        col1, col2 = st.columns(2)
        with col1:
            novo_cnpj = st.text_input("CNPJ", value=cnpj_atual or "")
        with col2:
            novo_phone = st.text_input("Telefone", value=phone_atual or "")

        novo_address = st.text_area(
            "Endereço Completo", value=address_atual or ""
        )

        salvar = st.form_submit_button(
            "Salvar Alterações", icon=":material/save:", type="primary", use_container_width=True
        )

        if salvar:
            if not (novo_name or "").strip():
                st.warning("O Nome Fantasia é obrigatório.")
            else:
                try:
                    payload = {
                        "name": novo_name.strip(),
                        "full_name": (novo_full_name or "").strip() or None,
                        "cnpj": (novo_cnpj or "").strip() or None,
                        "phone": (novo_phone or "").strip() or None,
                        "full_address": (novo_address or "").strip() or None,
                    }

                    falhou_upload = False
                    ok_logo = False

                    if nova_logo is not None:
                        with st.spinner("Enviando logomarca..."):
                            url_nova_logo = fazer_upload_arquivo(
                                nova_logo, "logos", "ct_logo"
                            )
                        if url_nova_logo:
                            payload["logo_url"] = url_nova_logo
                            ok_logo = True
                        else:
                            falhou_upload = True

                    if novo_fundo_cert is not None:
                        with st.spinner("Enviando fundo de certificado..."):
                            url_novo_fundo = fazer_upload_arquivo(
                                novo_fundo_cert, "certificados_fundos", "ct_fundo"
                            )
                        if url_novo_fundo:
                            payload["fundo_certificado_url"] = url_novo_fundo
                        else:
                            falhou_upload = True

                    if novo_fundo_cart is not None:
                        with st.spinner("Enviando fundo de carteirinha..."):
                            url_fundo_cart = fazer_upload_arquivo(
                                novo_fundo_cart,
                                "certificados_fundos",
                                "ct_fundo_carteirinha",
                            )
                        if url_fundo_cart:
                            payload["fundo_carteirinha_url"] = url_fundo_cart
                        else:
                            falhou_upload = True

                    supabase.table("cts").update(payload).eq("id", ct_id).execute()

                    if falhou_upload:
                        st.warning(
                            "Dados do CT salvos, mas **algum upload de imagem falhou**. "
                            "Veja a mensagem de erro acima (muitas vezes é policy do Storage)."
                        )
                    else:
                        msg = "CT atualizado com sucesso!"
                        if ok_logo:
                            msg += " Nova logo gravada."
                        st.success(msg)
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao atualizar CT: {e}")


with tab_listar:
    st.subheader("Centros de Treinamento Cadastrados")

    try:
        res_cts = supabase.table("cts").select("*").order("name").execute()

        if res_cts and res_cts.data:
            for ct in res_cts.data:
                cid = ct.get("id")
                ativo = ct.get("ativo") is not False  # sem a coluna / nulo = ativo
                with st.container(
                    border=True, key=f"ct_card_{'on' if ativo else 'off'}_{cid}"
                ):
                    col_logo, col_info, col_acao = st.columns(
                        [1.5, 4.3, 2], vertical_alignment="center"
                    )
                    with col_logo:
                        st.markdown(_html_logo(ct.get("logo_url")), unsafe_allow_html=True)
                    with col_info:
                        st.markdown(_html_ct(ct), unsafe_allow_html=True)
                    with col_acao:
                        if st.button(
                            "Editar",
                            key=f"edit_ct_{cid}",
                            icon=":material/edit:",
                            use_container_width=True,
                        ):
                            modal_editar_ct(
                                ct_id=cid,
                                name_atual=ct.get("name", ""),
                                full_name_atual=ct.get("full_name", ""),
                                cnpj_atual=ct.get("cnpj", ""),
                                phone_atual=ct.get("phone", ""),
                                address_atual=ct.get("full_address", ""),
                                logo_atual=ct.get("logo_url", ""),
                                fundo_cert_atual=ct.get("fundo_certificado_url", ""),
                                fundo_cart_atual=ct.get("fundo_carteirinha_url", ""),
                            )
                        if st.button(
                            "QR Code",
                            key=f"qr_ct_{cid}",
                            icon=":material/qr_code_2:",
                            help=None if ativo else "CT desativado: reative para gerar o QR Code",
                            disabled=not ativo,
                            use_container_width=True,
                        ):
                            modal_qrcode_ct(cid, ct.get("name", ""))
                        if st.button(
                            "Desativar" if ativo else "Reativar",
                            key=f"ativo_ct_{cid}",
                            icon=":material/toggle_on:" if ativo else ":material/toggle_off:",
                            help="Marcar o CT como desativado" if ativo else "Marcar o CT como ativo",
                            use_container_width=True,
                        ):
                            ok, msg = _definir_ativo_ct(cid, not ativo)
                            if ok:
                                st.rerun()
                            else:
                                st.error(msg)
        else:
            st.info("Nenhum Centro de Treinamento cadastrado ainda.")

    except Exception as e:
        st.error(f"Erro ao buscar CTs: {e}")


with tab_cadastrar:
    st.subheader("Cadastrar Novo CT")

    # Uploaders fora do form também no cadastro
    st.markdown("**Logomarca**")
    logo_file = st.file_uploader(
        "Logomarca (PNG, JPG, WEBP)",
        type=["png", "jpg", "jpeg", "webp"],
        key="up_novo_logo",
    )
    st.markdown("**Fundo de certificado**")
    fundo_file = st.file_uploader(
        "Fundo de certificado",
        type=["png", "jpg", "jpeg", "webp"],
        key="up_novo_fundo",
    )
    st.markdown("**Fundo de carteirinha**")
    fundo_cart_file = st.file_uploader(
        "Fundo de carteirinha",
        type=["png", "jpg", "jpeg", "webp"],
        key="up_novo_fundo_cart",
    )

    with st.form("form_novo_ct", clear_on_submit=True):
        col1, col2 = st.columns(2)

        with col1:
            name = st.text_input("Nome Fantasia / Apelido do CT*")
            cnpj = st.text_input("CNPJ (Apenas números)")

        with col2:
            full_name = st.text_input("Razão Social (Nome Completo)")
            phone = st.text_input("Telefone (Apenas números)")

        full_address = st.text_area("Endereço Completo")

        submit_novo_ct = st.form_submit_button(
            "Cadastrar CT", icon=":material/add_circle:", type="primary", use_container_width=True
        )

        if submit_novo_ct:
            if not name:
                st.warning("O Nome Fantasia é obrigatório para cadastrar o CT.")
            else:
                try:
                    with st.spinner("Salvando CT e fazendo upload das imagens..."):
                        url_logo = None
                        url_fundo = None
                        url_fundo_cart = None

                        if logo_file is not None:
                            url_logo = fazer_upload_arquivo(
                                logo_file, "logos", "ct_logo"
                            )

                        if fundo_file is not None:
                            url_fundo = fazer_upload_arquivo(
                                fundo_file, "certificados_fundos", "ct_fundo"
                            )

                        if fundo_cart_file is not None:
                            url_fundo_cart = fazer_upload_arquivo(
                                fundo_cart_file,
                                "certificados_fundos",
                                "ct_fundo_carteirinha",
                            )

                        novo_ct = {
                            "name": name.strip(),
                            "full_name": full_name.strip() if full_name else None,
                            "cnpj": cnpj.strip() if cnpj else None,
                            "phone": phone.strip() if phone else None,
                            "full_address": full_address.strip()
                            if full_address
                            else None,
                            "logo_url": url_logo,
                            "fundo_certificado_url": url_fundo,
                            "fundo_carteirinha_url": url_fundo_cart,
                        }

                        supabase.table("cts").insert(novo_ct).execute()

                        st.success("Centro de Treinamento cadastrado com sucesso!")
                        st.rerun()
                except Exception as e:
                    st.error(f"Erro ao cadastrar CT: {e}")
