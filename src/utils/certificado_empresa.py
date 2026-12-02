import os
import base64
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML, CSS

from src.utils.pdf_assets import get_template, html_para_pdf, nome_empresa_documento, resolver_imagem, rotulo_registro_profissional

_FUNDO_DEFAULT = "https://vesgrrejcehseygchigh.supabase.co/storage/v1/object/public/logos/certificado_conecta_fundo.png"


def formatar_cpf(cpf: str) -> str:
    cpf = (cpf or "").strip()
    if len(cpf) == 11 and cpf.isdigit():
        return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"
    return cpf

def formatar_cnpj(cnpj: str) -> str:
    cnpj = (cnpj or "").strip()
    if len(cnpj) == 14 and cnpj.isdigit():
        return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
    return cnpj

def _endereco_ct(ct: dict | None, mostrar: bool) -> str:
    if not mostrar or not ct:
        return ""
    return (
        (ct.get("full_address") or ct.get("endereco") or ct.get("address") or "")
        .strip()
    )

def gerar_certificado_empresa_pdf(
    turma: dict,
    instrutor: dict,
    empresa: dict,
    ct: dict | None = None,
    alunos: list = None, # type: ignore
    normativa: str = "",
    cidade_data: str = "",
    caminho_fundo: str = None, # type: ignore
    caminho_pasta_templates: str = "src/templates",
    nome_template: str = "template_certificado_empresa.html",
) -> bytes:
    
    template = get_template(caminho_pasta_templates, nome_template)

    fundo_path = ""
    if caminho_fundo:
        fundo_path = caminho_fundo
    elif ct and ct.get("fundo_certificado_url"):
        fundo_path = ct.get("fundo_certificado_url")
    else:
        fundo_path = _FUNDO_DEFAULT
    
    imagem_fundo = resolver_imagem(fundo_path) or resolver_imagem(_FUNDO_DEFAULT) or _FUNDO_DEFAULT

    assinatura_instrutor = resolver_imagem(
        instrutor.get("assinatura") or instrutor.get("assinatura_url") or ""
    )
    cnpj_empresa_fmt = formatar_cnpj(empresa.get("cnpj", ""))
    cpf_instrutor_fmt = formatar_cpf(instrutor.get("cpf", ""))
    re_instrutor = (instrutor.get("re") or "").strip()
    formacao_instrutor = (instrutor.get("formacao") or "").strip()

    resp_tecnico_nome = (turma.get("resp_tecnico") or "").strip()
    cpf_resp_fmt = formatar_cpf(turma.get("cpf_resp_tecnico", ""))
    re_resp = (turma.get("re_resp_tecnico") or "").strip()
    formacao_resp = (turma.get("formacao_resp_tecnico") or "").strip()
    
    assinatura_resp_url = turma.get("assinatura_resp_url", "")
    assinatura_resp_tecnico = resolver_imagem(assinatura_resp_url)

    total_colaboradores = len(alunos) if alunos else 0

    dizeres = turma.get("dizeres_certificado_empresa")
    if not dizeres:
        dizeres = "Certificamos que a empresa acima identificada promoveu o treinamento de “Brigada de Incêndio - Prevenção e Combate a Incêndio e Primeiros Socorros”, de acordo com as normas NBR 14277 da ABNT, e IT-17 do Corpo de Bombeiros."

    nivel = (turma.get("nivel") or "").strip() or "Formação"
    modalidade = (turma.get("modalidade") or "").strip() or "In Company"
    carga = (turma.get("carga_horaria") or "").strip() or "08 Horas"

    mostrar_end_ct = bool(turma.get("mostrar_endereco_ct"))
    endereco_ct = _endereco_ct(ct, mostrar_end_ct)

    html_renderizado = template.render( # type: ignore
        IMAGEM_FUNDO=imagem_fundo,
        EMPRESA=nome_empresa_documento(empresa),
        ENDERECO_EMPRESA=empresa.get("full_address", ""),
        CNPJ_EMPRESA=cnpj_empresa_fmt,
        NIVEL=nivel,
        MODALIDADE=modalidade,
        # ENDERECO_CT=endereco_ct,
        CARGA_HORARIA=carga,
        NORMATIVA=normativa,
        TOTAL_COLABORADORES=total_colaboradores,
        CIDADE_DATA=cidade_data,
        NOME_INSTRUTOR=instrutor.get("name", ""),
        FORMACAO_INSTRUTOR=formacao_instrutor,
        CPF_INSTRUTOR=cpf_instrutor_fmt,
        RE_INSTRUTOR=re_instrutor,
        ASSINATURA_INSTRUTOR=assinatura_instrutor,
        RESP_TECNICO=resp_tecnico_nome,
        FORMACAO_RESP=formacao_resp,
        CPF_RESP=cpf_resp_fmt,
        RE_RESP=re_resp,
        ASSINATURA_RESP_TECNICO=assinatura_resp_tecnico,
        DIZERES_CERTIFICADO=dizeres,
        LABEL_RE_INSTRUTOR=rotulo_registro_profissional(formacao_instrutor),
        LABEL_RE_RESP=rotulo_registro_profissional(formacao_resp),
    )

    pdf_bytes = html_para_pdf(html_renderizado, landscape=True)
    return pdf_bytes
