"""Helpers leves sobre cursos (sem dependências de PDF)."""
from __future__ import annotations

import re


def eh_curso_bombeiro(curso_nome: str = "", curso_sigla: str = "") -> bool:
    """True quando o curso é de Bombeiro Civil / Bombeiro Profissional Civil."""
    t = f"{curso_nome or ''} {curso_sigla or ''}".lower()
    t = re.sub(r"\s+", " ", t)
    return any(
        k in t
        for k in (
            "bombeiro",
            "bombeiros",
            "bc civil",
            "bombeiro civil",
            "bombeiro profissional",
        )
    ) or (curso_sigla or "").strip().upper() in ("BC", "BPC", "BPCIVIL")


def somente_digitos(valor: str | None) -> str:
    return "".join(ch for ch in (valor or "") if ch.isdigit())


def cpf_valido(cpf: str | None) -> bool:
    """Valida CPF pelos dígitos verificadores."""
    c = somente_digitos(cpf)
    if len(c) != 11 or c == c[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(c[i]) * ((n + 1) - i) for i in range(n))
        dv = (soma * 10) % 11
        if dv == 10:
            dv = 0
        if dv != int(c[n]):
            return False
    return True


def formatar_cpf(cpf: str | None) -> str:
    c = somente_digitos(cpf)
    if len(c) != 11:
        return cpf or ""
    return f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}"


def nome_completo_valido(nome: str | None) -> tuple[bool, str, str]:
    """Valida nome e sobrenome (só letras/acentos).

    Retorna (ok, nome_normalizado_ou_original, mensagem_erro).
    """
    n = re.sub(r"\s+", " ", (nome or "").strip())
    if not n:
        return False, "", "Informe o **nome completo**."
    # Pelo menos 2 palavras; cada uma com 2+ letras (acentos e apóstrofo ok)
    if not re.match(
        r"^[A-Za-zÀ-ÿ]{2,}(?:\s+[A-Za-zÀ-ÿ']{2,})+$",
        n,
        flags=re.UNICODE,
    ):
        return (
            False,
            n,
            "Informe **nome e sobrenome** corretamente (apenas letras, sem números).",
        )
    return True, n.upper(), ""


def validar_cpf_digitado(valor: str | None) -> tuple[bool, str, str]:
    """Valida CPF digitado: só números (máscara .-/ permitida) + dígitos verificadores.

    Retorna (ok, cpf_somente_digitos, mensagem_erro).
    """
    raw = (valor or "").strip()
    if not raw:
        return False, "", "Informe o **CPF**."
    if re.search(r"[A-Za-z]", raw):
        return False, "", "O **CPF** deve conter **apenas números**."
    if re.search(r"[^\d.\-/\s]", raw):
        return False, "", "O **CPF** deve conter **apenas números**."
    dig = somente_digitos(raw)
    if len(dig) < 11:
        return False, dig, "O **CPF** deve ter **11 dígitos**. Continue digitando."
    if len(dig) > 11:
        return False, dig, "O **CPF** tem dígitos a mais. Confira o documento."
    if not cpf_valido(dig):
        return False, dig, "**CPF inválido.** Confira os números digitados."
    return True, dig, ""
