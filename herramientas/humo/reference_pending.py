import re

RE_PENDING = re.compile(r"\b(?:pendientes?|faltan?|esper(?:a|an|ando)|retomar|en curso|pending|waiting|in progress|"
                        r"untested|not tested|sin (?:probar|publicar|aplicar|verificar|subir|arreglar|instalar|mezclar)|"
                        r"por (?:hacer|probar|publicar))\b|\[ \]|\bto-do:|(?-i:\bTODO(?=\s*[:\]\)])|^\s*(?:[-*+#>]+\s*)?TODO\b)",
                        re.I)
RE_SETTLED = re.compile(r"\bno\s+(?:(?:hace|hacen)\s+falta|faltan?\s+nada|(?:queda|quedan|hay)\s+(?:nada\s+|ning[uú]na?\s+)?"
                        r"(?:pendientes?|por hacer))\b|\bya\s+no\s+faltan?\b|\b(?:sin|nada|ning[uú]n|cero)\s+"
                        r"(?:pendientes?|por hacer)\b|\b(?:tiempos?|listas?|salas?)\s+de\s+espera\b|"
                        r"\b(?:nothing|none)\s+(?:is\s+)?pending\b|\bno\s+longer\s+pending\b", re.I)


def is_pending(line):
    return bool(RE_PENDING.search(RE_SETTLED.sub(" ", line)))
