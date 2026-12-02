"""Gestão de Empresas — página principal (entry point do st.Page)."""
import streamlit as st

from src.pages.private.empresas.helpers import carregar_grupos
from src.pages.private.empresas.tab_cadastrar import render_tab_cadastrar
from src.pages.private.empresas.tab_grupos import render_tab_grupos
from src.pages.private.empresas.tab_listar import render_tab_listar

st.title("Gestão de Empresas")
st.markdown(
    "Cadastre empresas (CNPJ) e **grupos empresariais** para unificar unidades "
    "com CNPJs diferentes no mesmo cliente."
)

tab_listar, tab_cadastrar, tab_grupos = st.tabs(
    ["Listar", "Criar", "Grupos Empresariais"]
)

grupos = carregar_grupos()

with tab_listar:
    render_tab_listar(grupos)

with tab_cadastrar:
    render_tab_cadastrar(grupos)

with tab_grupos:
    render_tab_grupos(grupos)
