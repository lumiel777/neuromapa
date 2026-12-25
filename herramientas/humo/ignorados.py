from humo.base import *


def build_ignore_world(root, with_ignore_files):
    data = root / "datos"
    notes = root / "afuera" / "notas"
    project = root / "afuera" / "proyecto"
    for folder in (notes / "borradores", notes / "privado", notes / "util", notes / "src" / "a", project / "generado",
                   project / "src", data / "en-vivo"):
        folder.mkdir(parents=True, exist_ok=True)
    body = "# {0}\n\nHabla del zorbaxiano y enlaza a [una que no existe](no-existe-{1}.md).\n"
    (notes / "Normal.md").write_text("# Normal\n\nHabla del zorbaxiano sin enlaces rotos.\n", encoding="utf-8")
    (notes / "Enlaza.md").write_text("# Enlaza\n\nMira [[Secreta]] y [[Viejo]] y [[Normal]].\n", encoding="utf-8")
    (notes / "borradores" / "Viejo.md").write_text(body.format("Viejo", "a"), encoding="utf-8")
    (notes / "Auto.gen.md").write_text(body.format("Auto", "b"), encoding="utf-8")
    (notes / "privado" / "Secreta.md").write_text(body.format("Secreta", "c"), encoding="utf-8")
    (notes / "util" / "Medio.md").write_text("# Medio\n\nHabla del zorbaxiano.\n", encoding="utf-8")
    (notes / "src" / "Plana.md").write_text("# Plana\n\nHabla del zorbaxiano.\n", encoding="utf-8")
    (notes / "src" / "a" / "Honda.md").write_text("# Honda\n\nHabla del zorbaxiano.\n", encoding="utf-8")
    (project / "src" / "Visible.cs").write_text("class Visible\n{\n}\n", encoding="utf-8")
    (project / "generado" / "Oculto.cs").write_text("class Oculto\n{\n}\n", encoding="utf-8")
    (project / "src" / "Auto.gen.cs").write_text("class AutoGen\n{\n}\n", encoding="utf-8")
    if with_ignore_files:
        (data / ".neuromapaignore").write_text(
            "# comentario que no rompe nada\n\n   \n*.gen.md\n*.gen.cs\n!no-se-soporta.md\nborradores/\nutil/Medio.md\n"
            "generado/\n", encoding="utf-8")
        (notes / ".neuromapaignore").write_text("privado/\nsrc/*.md\n", encoding="utf-8")
    (data / "config.json").write_text(json.dumps({
        "usuario": "Ana",
        "fuentes": [{"id": "notas", "nombre": "Notas", "color": "#228BE6", "raices": [[str(notes), True, ""]]}],
        "proyectos": [{"raiz": str(project), "alias": "pry", "marca": "(?i)proyecto", "codigo": [str(project)]}],
    }, ensure_ascii=False), encoding="utf-8")
    return data


def map_note_names(data):
    code, output = cerebro_en(data, "--salida", str(data / "mapa.html"), "--json", str(data / "mapa.json"))
    result = json.loads((data / "mapa.json").read_text(encoding="utf-8")) if code == 0 else {}
    names = sorted(Path(n["ruta"]).name for n in result.get("nodos", []))
    broken = sorted(r.get("destino") for r in result.get("salud", {}).get("rotos", []))
    return names, broken, output


def check_ignore_file(t):
    seccion("El archivo .neuromapaignore")
    plain = build_ignore_world(t / "ignore-sin", False)
    names, broken, output = map_note_names(plain)
    probar("sin .neuromapaignore el mapa trae todas las notas y avisa los tres enlaces rotos, como siempre",
           len(names) == 8 and len(broken) == 3, (names, broken, output[-300:]))

    data = build_ignore_world(t / "ignore-con", True)
    world = data.parent
    names, broken, output = map_note_names(data)
    probar("las notas excluidas por un .neuromapaignore global (fuera de su carpeta), por el de la fuente o por nombre "
           "exacto no aparecen en el mapa; `src/*.md` deja fuera la plana pero no la honda",
           names == ["Enlaza.md", "Honda.md", "Normal.md"], (names, output[-300:]))
    probar("el comentario #, la línea vacía, la de solo espacios y la que empieza con ! no rompen nada",
           bool(names) and "Traceback" not in output, output[-300:])
    probar("lo excluido no da enlaces rotos, y un enlace [[Secreta]] desde una nota visible a una excluida tampoco",
           broken == [], broken)
    code, health = cerebro_en(data, "--salud")
    probar("--salud no nombra ninguna nota excluida", code in (0, 1) and not any(
        n in health for n in ("Viejo.md", "Auto.gen.md", "Secreta.md", "Medio.md", "no-existe-")), health[-400:])
    code, found = cerebro_en(data, "--sobre", "zorbaxiano")
    probar("el buscador (--sobre) trae la nota normal y ninguna excluida",
           code == 0 and "Normal.md" in found and not any(n in found for n in ("Viejo.md", "Auto.gen.md", "Secreta.md",
                                                                               "Medio.md", "Plana.md")), found[-400:])
    code, found_plain = cerebro_en(plain, "--sobre", "zorbaxiano")
    probar("sin el archivo, el mismo buscador sí trae las notas que ahora se excluyen",
           code == 0 and "Viejo.md" in found_plain and "Secreta.md" in found_plain, found_plain[-400:])
    code, check = cerebro_en(data, "--chequeo")
    probar("el chequeo de la instalación cuenta las mismas notas que el mapa", "Notas: 3 " in check or "Encontré 3 notas" in check,
           check[:600])

    notes = world / "afuera" / "notas"
    project = world / "afuera" / "proyecto"
    saved_projects = nucleo.CONFIG["proyectos"]
    saved = (nucleo._ignore_state["bases"], medico.CODIGO)
    nucleo.forget_ignore_cache()
    nucleo._ignore_state["bases"] = [(nucleo.fold_path(b), str(b), b == data) for b in (data, notes, project)]
    medico.CODIGO = [{"alias": "pry", "codigo": [{"ruta": str(project)}]}]
    nucleo.CONFIG["proyectos"] = [{"raiz": str(project), "codigo": [{"ruta": str(project)}]}]
    try:
        index = medico.Codigo().indice("pry")
        probar("un archivo de código excluido por el .neuromapaignore global (carpeta o *.gen.cs) no entra al índice de "
               "anclas; el otro sí", "oculto.cs" not in index and "auto.gen.cs" not in index and "visible.cs" in index,
               sorted(index))
        paths = buscador.rutas_de_codigo() or {}
        inside = {n: [r for r in rs if r.startswith(str(project))] for n, rs in paths.items()}
        probar("la lista de archivos de código del buscador tampoco trae lo excluido",
               inside.get("visible.cs") and not inside.get("oculto.cs") and not inside.get("auto.gen.cs"),
               {n: r for n, r in inside.items() if r and n.endswith(".cs")})
        probar("la carpeta excluida se reconoce como carpeta y el archivo con ese nombre, no",
               nucleo.ignored_by_file(str(project / "generado"), True)
               and not nucleo.ignored_by_file(str(project / "generado"))
               and nucleo.ignored_by_file(str(project / "generado" / "x" / "y.cs")), "")
        probar("el patrón `util/Medio.md` del archivo global vale en cualquier ruta (flotante), también fuera de la carpeta "
               "de datos", nucleo.ignored_by_file(str(notes / "util" / "Medio.md"))
               and nucleo.ignored_by_file(str(world / "otro" / "util" / "Medio.md"))
               and not nucleo.ignored_by_file(str(notes / "util" / "Otra.md")), "")
        probar("en un patrón con `/` el `*` no cruza carpetas",
               nucleo.ignored_by_file(str(notes / "src" / "Plana.md"))
               and not nucleo.ignored_by_file(str(notes / "src" / "a" / "Honda.md")), "")
        regex = nucleo.ignore_patterns("a/**/b.md\n/raiz.md\n**/x.md\n", False)
        probar("`a/**/b.md` acepta también `a/b.md`; `/raiz.md` solo en la raíz; `**/x.md` en cualquier nivel",
               nucleo.matches_ignore(regex, "a/b.md", False) and nucleo.matches_ignore(regex, "a/q/r/b.md", False)
               and not nucleo.matches_ignore(regex, "z/a/b.md", False) and nucleo.matches_ignore(regex, "raiz.md", False)
               and not nucleo.matches_ignore(regex, "z/raiz.md", False) and nucleo.matches_ignore(regex, "q/w/x.md", False),
               "")
        many = "\n".join(f"**/x{i}" for i in range(2000)) + "\n" + "\n".join(f"deep{i}/sub/f{i}.md" for i in range(300))
        compiled = nucleo.ignore_patterns(many, True)
        deep = [f"d:/p{i}/a/b/c/d/e/f/g/h/i/j/k/l/m/n/o/file{i}.md" for i in range(10000)]
        started = time.perf_counter()
        hits = sum(nucleo.matches_ignore(compiled, d, False) for d in deep)
        took = time.perf_counter() - started
        probar("500 patrones contra 10.000 rutas profundas tardan menos de 1 segundo", hits == 0 and took < 1.0,
               f"{took:.2f} s, aciertos {hits}")

        def timed_ignored(text, path):
            (data / ".neuromapaignore").write_text(text, encoding="utf-8")
            nucleo.forget_ignore_cache()
            nucleo._ignore_state["bases"] = [(nucleo.fold_path(b), str(b), b == data) for b in (data, notes, project)]
            nucleo.ignored_by_file(str(notes / "calentar.md"))
            started = time.perf_counter()
            answer = nucleo.ignored_by_file(path)
            return answer, time.perf_counter() - started

        for label, text, name in (
                ("`a*a*a*a*a*a*a*a*b` contra un nombre de 60 letras", "a*a*a*a*a*a*a*a*b\n", "a" * 60 + ".md"),
                ("el mismo contra un nombre de 200 letras", "a*a*a*a*a*a*a*a*b\n", "a" * 200 + ".md"),
                ("`a/**/a/**/a/**/a/**/b` contra 40 niveles", "a/**/a/**/a/**/a/**/b\n", "a/" * 40 + "c.md"),
                ("500 patrones así", "".join(f"a*a*a*a*a*a*a*a*b{i}\n" for i in range(500)), "a" * 200 + ".md"),
                ("500 patrones permitidos con tres `*`", "".join(f"a*a*a*b{i}\n" for i in range(500)), "a" * 200 + ".md"),
                ("500 patrones con `**` contra 40 niveles", "".join(f"a/**/a/**/b{i}\n" for i in range(500)),
                 "a/" * 40 + "c.md")):
            path = str(notes / name) if "/" not in name else str(notes / Path(name))
            answer, took = timed_ignored(text, path)
            probar(f"{label}: responde que no y tarda menos de 50 ms", answer is False and took < 0.05,
                   f"{took * 1000:.1f} ms, respuesta {answer}")
        deep_name = "/".join("b" * 255 for _ in range(100)) + "/c.md"
        answer, took = timed_ignored("".join("**/?*a*a*?/**/?*a*a*?\n" for _ in range(500)), str(notes / Path(deep_name)))
        probar("500 patrones `**/?*a*a*?/**/?*a*a*?` (se recortan a 50) contra 100 niveles de 255 letras: no excluye y "
               "tarda menos de 50 ms", answer is False and took < 0.05, f"{took * 1000:.1f} ms, respuesta {answer}")
        long_names = "".join("a" * 236 + f"{i:03d}*\n" for i in range(500))
        wide = "/".join("a" * 250 + f"{i:05d}" for i in range(100)) + "/c.md"
        answer, took = timed_ignored(long_names, str(notes / Path(wide)))
        probar("500 patrones de nombre con 240 letras contra 100 niveles: el presupuesto corta y tarda menos de 50 ms",
               answer is False and took < 0.05, f"{took * 1000:.1f} ms, respuesta {answer}")
        anchored = nucleo.ignore_patterns("a/b\n", False)
        far = "a/b/" + "/".join(f"d{i}" for i in range(50)) + "/f.md"
        probar("un patrón anclado `a/b` excluye una ruta que sigue 50 niveles más abajo y no una que lo tiene más adentro",
               nucleo.matches_ignore(anchored, far, False) and not nucleo.matches_ignore(anchored, "x/" + far, False)
               and nucleo.matches_ignore(nucleo.ignore_patterns("a/b/\n", False), far, False), "")
        compiled = nucleo.ignore_patterns("\n".join(f"a/b{i}/c" for i in range(200)), True)
        probar("de los patrones con `/` o `**` solo se usan los primeros 50",
               sum(len(v) for v in compiled["by_literal"].values()) + len(compiled["free"]) == 50, "")
        literal = nucleo.ignore_patterns("x[]y.md\ny[!]z.md\n", True)
        probar("`[]` y `[!]` se toman como letras, igual que fnmatch",
               nucleo.matches_ignore(literal, "q/x[]y.md", False) and nucleo.matches_ignore(literal, "y[!]z.md", False)
               and not nucleo.matches_ignore(literal, "xy.md", False), "")
        answer, took = timed_ignored("x*y*z*.pat\na/**/q.md\n", str(notes / "xAyBzC.pat"))
        probar("un patrón válido con tres `*` sí coincide, y a/**/q.md acepta niveles intermedios, rápido",
               answer is True and took < 0.05 and nucleo.ignored_by_file(str(notes / "a" / "b" / "c" / "q.md"))
               and nucleo.ignored_by_file(str(notes / "a" / "q.md")), f"{took * 1000:.1f} ms")
        (data / ".neuromapaignore").write_bytes(b"\xff\xfe\x00basura\x00\x01\n[[[\n")
        nucleo.forget_ignore_cache()
        nucleo._ignore_state["bases"] = [(nucleo.fold_path(b), str(b), b == data) for b in (data, notes, project)]
        probar("un archivo con basura binaria no rompe nada", nucleo.excluido(str(notes / "Normal.md")) is False, "")
        (data / ".neuromapaignore").write_text("*.md\n", encoding="utf-8")
        nucleo._ignore_state["checked"] = float("-inf")
        probar("si el archivo cambia, se relee (la caché mira la fecha y el tamaño)",
               nucleo.excluido(str(notes / "Normal.md")), "")
        (data / ".neuromapaignore").unlink()
        nucleo.forget_ignore_cache()
        nucleo._ignore_state["bases"] = [(nucleo.fold_path(b), str(b), b == data) for b in (data, notes, project)]
        probar("sin ningún .neuromapaignore vigente no se excluye nada", nucleo.excluido(str(notes / "Normal.md")) is False
               and nucleo.ignored_by_file(str(notes / "Normal.md")) is False, "")
    finally:
        nucleo._ignore_state["bases"], medico.CODIGO = saved
        nucleo.CONFIG["proyectos"] = saved_projects
        nucleo.forget_ignore_cache()
