"""
Capa de IA generativa: genera explicaciones personalizadas cuando el
usuario falla una pregunta, usando la API de Claude (Anthropic).

Si no hay ANTHROPIC_API_KEY configurada, cae a explicaciones "de
respaldo" precocinadas para que la demo nunca se caiga por falta de
internet o de API key (muy importante para un hackathon).
"""

import os

API_KEY = os.environ.get("ANTHROPIC_API_KEY")

_cliente = None
if API_KEY:
    try:
        import anthropic
        _cliente = anthropic.Anthropic(api_key=API_KEY)
    except Exception:
        _cliente = None


def explicar_error(tema: str, pregunta: str, respuesta_correcta: str, nivel: int) -> str:
    """Genera una explicación adaptada al nivel del estudiante."""
    if _cliente is None:
        return (
            f"La respuesta correcta era '{respuesta_correcta}'. "
            f"Repasa este concepto de {tema} con calma antes de seguir."
        )

    nivel_texto = {
        1: "muy principiante, usa lenguaje muy simple y ejemplos cotidianos",
        2: "principiante",
        3: "nivel intermedio",
        4: "nivel avanzado",
        5: "nivel avanzado, puedes usar terminología técnica",
    }.get(nivel, "nivel intermedio")

    prompt = (
        f"Eres un tutor educativo. Un estudiante de {tema} respondió mal "
        f"esta pregunta: \"{pregunta}\". La respuesta correcta es "
        f"\"{respuesta_correcta}\". Explica por qué en máximo 3 frases, "
        f"adaptando el lenguaje a un estudiante de {nivel_texto}. "
        f"No repitas la pregunta, ve directo a la explicación."
    )

    try:
        respuesta = _cliente.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )
        return respuesta.content[0].text.strip()
    except Exception:
        return (
            f"La respuesta correcta era '{respuesta_correcta}'. "
            f"Repasa este concepto de {tema} con calma antes de seguir."
        )


def mensaje_motivacional(nombre_tema: str, nivel: int, subio: bool, bajo: bool) -> str:
    """Mensaje corto de refuerzo positivo tras cada respuesta."""
    if subio:
        return f"¡Vas subiendo de nivel en {nombre_tema}! Ahora nivel {nivel}."
    if bajo:
        return f"No te preocupes, bajamos un poco la dificultad en {nombre_tema} para reforzar la base."
    return "Sigue así."
