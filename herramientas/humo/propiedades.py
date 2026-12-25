import types
from datetime import datetime, timezone

from humo.base import *


def build_properties_world(root):
    data = root / "datos"
    notes = root / "afuera" / "notas"
    other = root / "afuera" / "otra"
    for folder in (notes / "a", notes / "b", notes / "privado", other, data / "en-vivo"):
        folder.mkdir(parents=True, exist_ok=True)

    def write(path, text):
        path.write_text(text, encoding="utf-8", newline="\n")

    write(notes / "Vieja.md", '---\naliases: [Zorbax, "Nombre Raro", Sinonimoraro]\ntags: [botanica, jardin]\n'
          "vencimiento: 2020-01-05\n---\n\n# Vieja\n\nHabla del quilombrix.\n")
    write(notes / "Lista.md", "---\naliases:\n  - Quimera\n  - 'Seudonimo Unico'\ntags: '#etiqueta-suelta'\n"
          "expires: 2099-01-01T10:00:00\n---\n\n# Lista\n\nHabla del frumbulo.\n")
    write(notes / "Hora.md", "---\nexpires: 2020-06-01T08:30:00+02:00\n---\n\n# Hora\n\nTexto.\n")
    write(notes / "Mala.md", "---\nvencimiento: 07/12/2026\n---\n\n# Mala\n\nTexto.\n")
    write(notes / "Revisada.md", "---\nreview: 2020-01-01\nrevisar: pronto\n---\n\n# Revisada\n\nTexto.\n")
    write(notes / "Duena.md", "---\naliases: [Secreta]\n---\n\n# Duena\n\nTexto.\n")
    write(notes / "privado" / "Secreta.md", "# Secreta\n\nExcluida.\n")
    write(notes / ".neuromapaignore", "privado/\n")
    write(other / "Foranea.md", "---\naliases: [Forastero]\n---\n\n# Foranea\n\nTexto.\n")
    write(notes / "Sin.md", "# Sin propiedades\n\nNota sin frontmatter.\n")
    write(notes / "a" / "Uno.md", "---\naliases: [Repetido]\n---\n\n# Uno\n\nTexto.\n")
    write(notes / "b" / "Dos.md", "---\naliases: [Repetido]\n---\n\n# Dos\n\nTexto.\n")
    write(notes / "Enlaza.md", "# Enlaza\n\nVer [[Zorbax]], [[nombre raro|con texto]], [[Quimera#Lista]], [[Repetido]], [[Secreta]], "
          "[[Forastero]] y [[Inexistente]].\n")
    write(data / "config.json", json.dumps({
        "usuario": "Ana",
        "fuentes": [{"id": "notas", "nombre": "Notas", "color": "#228BE6", "raices": [[str(notes), True, ""]]},
                    {"id": "otra", "nombre": "Otra", "color": "#E64980", "raices": [[str(other), True, ""]]}],
    }, ensure_ascii=False))
    return data


def fake_expiry_brain(text):
    frontmatter, _ = nucleo.separar_frontmatter(text)
    node = {"id": "n", "_frontmatter": frontmatter, "_cabeza": text.split("---\n")[1] if frontmatter else ""}
    return types.SimpleNamespace(nodos=[node])


def check_obsidian_properties(t):
    seccion("Las propiedades de Obsidian: aliases, tags y vencimiento")
    data = build_properties_world(t / "propiedades")
    code, output = cerebro_en(data, "--salida", str(data / "mapa.html"), "--json", str(data / "mapa.json"))
    result = json.loads((data / "mapa.json").read_text(encoding="utf-8")) if code == 0 else {}
    by_name = {Path(n["ruta"]).name: n for n in result.get("nodos", [])}
    names = {n["id"]: Path(n["ruta"]).name for n in result.get("nodos", [])}
    links = sorted((names[a["de"]], names[a["a"]]) for a in result.get("aristas", []) if a["clase"] == "wiki")
    health = result.get("salud", {})
    broken = sorted(r.get("destino") for r in health.get("rotos", []))
    ambiguous = [str(a) for a in health.get("ambiguos", [])]
    probar("un [[alias]] (con otras mayúsculas, con texto o con #sección) lleva a la nota que lo declara, sea que el "
           "alias esté en corchetes o en una lista con guiones",
           ("Enlaza.md", "Vieja.md") in links and ("Enlaza.md", "Lista.md") in links, (links, output[-300:]))
    probar("un alias declarado por dos notas no enlaza a ciegas: sale como mención ambigua y no como enlace",
           not [x for x in links if x[1] in ("Uno.md", "Dos.md")] and any("Repetido" in a for a in ambiguous),
           (links, health.get("ambiguos")))
    probar("lo que no es nombre ni alias de nadie sigue saliendo roto, y un alias que resuelve no sale roto",
           "Inexistente" in broken and "Zorbax" not in broken and "Quimera" not in broken, broken)
    probar("un alias no reabre un enlace a una nota excluida por .neuromapaignore: el [[Secreta]] sigue callado, ni enlaza "
           "a la nota que declara ese alias ni sale roto",
           "Secreta" not in broken and not [x for x in links if x[1] == "Duena.md"], (links, broken))
    probar("un alias solo vale dentro de su fuente: el [[Forastero]] de otra fuente no enlaza y sale roto, como antes",
           "Forastero" in broken and not [x for x in links if x[1] == "Foranea.md"], (links, broken))
    probar("las etiquetas del encabezado (en corchetes o sueltas con #) viajan en los datos del mapa y una nota sin "
           "encabezado no tiene",
           by_name.get("Vieja.md", {}).get("etiquetas") == ["botanica", "jardin"]
           and by_name.get("Lista.md", {}).get("etiquetas") == ["etiqueta-suelta"]
           and "etiquetas" not in by_name.get("Sin.md", {}), {k: v.get("etiquetas") for k, v in by_name.items()})
    for query, expected in (("Sinonimoraro", "Vieja.md"), ("seudonimo unico", "Lista.md"), ("botanica", "Vieja.md")):
        code, found = cerebro_en(data, "--sobre", query, "--todo")
        first = found.split("Para leer primero:")[-1].strip().splitlines()[:1]
        probar(f"buscar «{query}» encuentra {expected} aunque su texto no lo diga",
               bool(first) and expected in first[0], (first, found[-300:]))
    code, health_text = cerebro_en(data, "--salud", "--todo")
    expired = [x for x in health_text.splitlines() if "venció el" in x]
    invalid_lines = [x for x in health_text.splitlines() if "no es una fecha AAAA-MM-DD" in x]
    probar("--salud avisa la nota vencida (fecha sola o con hora ISO) con su fecha y qué hacer, como aviso",
           len(expired) == 2 and all(x.startswith("AVISO") and "Revisarla o actualizar la fecha" in x for x in expired)
           and any("Vieja.md" in x and "venció el 2020-01-05" in x for x in expired)
           and any("Hora.md" in x and "venció el 2020-06-01" in x for x in expired), expired)
    probar("--salud no avisa una fecha futura (Lista.md) y una fecha que no se entiende (07/12/2026 en Mala.md) da otro "
           "aviso; review y revisar no cuentan como vencimiento",
           not any("Lista.md" in x or "Revisada.md" in x for x in expired + invalid_lines)
           and len(invalid_lines) == 1 and "Mala.md" in invalid_lines[0] and invalid_lines[0].startswith("AVISO"),
           (expired, invalid_lines))
    probar("una nota sin encabezado no recibe ningún aviso de vencimiento",
           not any("Sin.md" in x for x in expired + invalid_lines), (expired, invalid_lines))
    brain = fake_expiry_brain("---\nexpires: 2020-01-05\n---\n\nTexto\n")
    same_day = medico.rule_expiry(brain, datetime(2020, 1, 5, 18, 0))
    next_day = medico.rule_expiry(brain, datetime(2020, 1, 6, 0, 1))
    probar("el mismo día del vencimiento la nota todavía no venció; al día siguiente sí",
           not same_day and [h["regla"] for h in next_day] == ["vencida"], (same_day, next_day))
    invalid = medico.rule_expiry(fake_expiry_brain("---\nvencimiento: 2026-02-31\nreview: 2020-01-01\n---\n\nT\n"),
                                 datetime(2026, 1, 1))
    probar("una fecha imposible (31 de febrero) es fecha inválida, y un review con fecha pasada no avisa",
           [h["regla"] for h in invalid] == ["fechaInvalida"], invalid)
    offset = fake_expiry_brain("---\nexpires: 2020-01-05T10:00:00+02:00\n---\n\nT\n")
    before = medico.rule_expiry(offset, datetime(2020, 1, 5, 7, 59, tzinfo=timezone.utc))
    after = medico.rule_expiry(offset, datetime(2020, 1, 5, 8, 1, tzinfo=timezone.utc))
    probar("una fecha con hora y desfase (+02:00) vence en su instante: 10:00+02:00 son las 08:00 UTC",
           not before and [h["regla"] for h in after] == ["vencida"], (before, after))
