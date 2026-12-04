"""Peças reutilizáveis dos cards de listagem (ícones SVG, chips, faixa lateral de status)."""
from __future__ import annotations

import html

ICO = {
    "pessoa": "M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z",
    "doc": "M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z",
    "escola": "M5 13.18v4L12 21l7-3.82v-4L12 17l-7-3.82zM12 3L1 9l11 6 9-4.91V17h2V9L12 3z",
    "selo": "M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm-2 16l-4-4 1.41-1.41L10 14.17l6.59-6.59L18 9l-8 8z",
    "telefone": "M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z",
    "email": "M20 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4l-8 5-8-5V6l8 5 8-5v2z",
    "livro": "M18 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zM6 4h5v8l-2.5-1.5L6 12V4z",
    "relogio": "M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67z",
    "caneta": "M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41l-2.34-2.34c-.39-.39-1.02-.39-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z",
    "ok": "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z",
    "alerta": "M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z",
    "info": "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z",
}


def esc(v) -> str:
    return html.escape(str(v or "").strip())


def svg(tipo: str, size: int = 18) -> str:
    return (
        f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="currentColor" aria-hidden="true">'
        f'<path d="{ICO[tipo]}"/></svg>'
    )


def linha(tipo: str, conteudo: str) -> str:
    return f'<div class="dfc-l">{svg(tipo)}<div>{conteudo}</div></div>'


def vazio(texto: str) -> str:
    return f'<span class="dfc-vazio">{esc(texto)}</span>'


def chip(tipo: str, texto: str, estado: str = "ok") -> str:
    """estado: ok (verde) | no (laranja) | neutro (cinza)."""
    ico = {"ok": "ok", "no": "alerta"}.get(estado)
    pre = svg(ico, 14) if ico else ""
    return f'<span class="dfc-chip {estado}">{pre}{svg(tipo, 14)}{esc(texto)}</span>'


def caixa_imagem(url, vazio_txt: str = "Sem imagem") -> str:
    """Quadro com fundo branco (tema claro) / cinza (tema escuro) para logos e assinaturas."""
    if (url or "").strip():
        corpo = f'<img src="{html.escape(str(url).strip(), quote=True)}" alt="">'
    else:
        corpo = f"<span>{esc(vazio_txt)}</span>"
    return f'<div class="dfc-img">{corpo}</div>'


def css(prefixo: str) -> str:
    """CSS dos cards cujo container tem key `<prefixo>_card_on_<id>` / `<prefixo>_card_off_<id>`."""
    k = f'[class*="st-key-{prefixo}_card_'
    return f"""
<style>
  .dfc {{ display:flex; flex-direction:column; gap:.4rem; padding:.2rem 0; }}
  .dfc-l {{ display:flex; align-items:flex-start; gap:.6rem; line-height:1.35; min-width:0; }}
  .dfc-l svg {{ flex:0 0 auto; margin-top:.12rem; opacity:.65; }}
  .dfc-nome {{ font-weight:700; font-size:1.15rem; }}
  .dfc-tag {{ font-weight:600; opacity:.65; font-size:.9rem; margin-left:.35rem; }}
  .dfc-sec {{ opacity:.8; font-size:.93rem; }}
  .dfc-vazio {{ opacity:.4; font-style:italic; }}
  .dfc-mono {{ font-variant-numeric:tabular-nums; }}
  .dfc-sep {{ opacity:.5; margin:0 .35rem; }}
  .dfc-chips {{ display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.15rem; }}
  .dfc-chip {{ display:inline-flex; align-items:center; gap:.35rem; font-size:.8rem; font-weight:600;
      padding:.2rem .6rem; border-radius:999px; border:1px solid rgba(128,128,128,.3); }}
  .dfc-chip svg {{ margin:0; opacity:1; }}
  .dfc-chip.ok {{ color:#1e7e34; border-color:rgba(30,126,52,.45); background:rgba(30,126,52,.08); }}
  .dfc-chip.no {{ color:#b9770e; border-color:rgba(185,119,14,.45); background:rgba(185,119,14,.08); }}
  .dfc-img {{ display:flex; align-items:center; justify-content:center; height:110px; padding:.5rem;
      border-radius:10px; border:1px solid rgba(128,128,128,.25); overflow:hidden;
      background:light-dark(#ffffff, #3b4048); }}
  .dfc-img img {{ max-width:100%; max-height:100%; object-fit:contain; }}
  .dfc-img span {{ opacity:.5; font-size:.85rem; color:light-dark(#555555, #e8eef5); }}
  /* faixa de 8px na borda direita: verde = ativo, vermelha = desativado */
  {k}"] {{ padding-right:8px !important; transition: box-shadow .2s ease; }}
  {k}on_"] {{ box-shadow: inset -8px 0 0 #1e7e34; }}
  {k}off_"] {{ box-shadow: inset -8px 0 0 #c0392b; }}
  {k}off_"] .dfc-nome, {k}off_"] .dfc-sec, {k}off_"] .dfc-img, {k}off_"] .dfc-mono {{ opacity:.6; }}
  {k}"] [data-testid="stColumn"]:last-child {{ padding:.3rem calc(8px + .9rem) .3rem .6rem; }}
  /* sombra + animação dos botões (padrão das demais telas) */
  {k}"] .stButton > button {{
    transition: transform .15s ease, box-shadow .2s ease, filter .15s ease, background-color .15s ease !important;
    box-shadow: 0 1px 3px rgba(0,0,0,.12);
  }}
  {k}"] .stButton > button:hover {{
    transform: translateY(-1px); box-shadow: 0 4px 12px rgba(26,95,158,.28); filter: brightness(1.04);
  }}
  {k}"] .stButton > button:active {{ transform: translateY(0); box-shadow: 0 1px 2px rgba(0,0,0,.15); }}
  @media (max-width: 640px) {{ .dfc-img {{ height:80px; }} }}
</style>
"""
