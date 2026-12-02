"""Helpers de grupos empresariais para a página de Empresas."""
from __future__ import annotations

import streamlit as st

from src.config.database import supabase


def carregar_grupos() -> list[dict]:
    try:
        res = (
            supabase.table("grupos_empresariais")
            .select("*")
            .order("nome")
            .execute()
        )
        return res.data if res and isinstance(res.data, list) else []
    except Exception as e:
        st.warning(
            f"Não foi possível carregar grupos. Rode o SQL de criação no Supabase. ({e})"
        )
        return []


def mapa_grupos(grupos: list[dict]) -> dict[str, str]:
    """id -> nome"""
    return {g["id"]: g.get("nome") or "Sem nome" for g in grupos if g.get("id")}


def opcoes_grupo(grupos: list[dict]) -> tuple[list[str], dict[str, str | None]]:
    labels = ["— Sem grupo —"]
    mapa: dict[str, str | None] = {"— Sem grupo —": None}
    for g in grupos:
        lab = g.get("nome") or str(g.get("id"))
        labels.append(lab)
        mapa[lab] = g.get("id")
    return labels, mapa


def label_grupo_atual(grupo_id, grupos: list[dict]) -> str:
    if not grupo_id:
        return "— Sem grupo —"
    for g in grupos:
        if g.get("id") == grupo_id:
            return g.get("nome") or "— Sem grupo —"
    return "— Sem grupo —"
