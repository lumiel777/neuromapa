from humo.base import *


def check_path_citations(t):
    seccion("Citas archivo:línea con rutas de Windows, relativas y POSIX")

    def parse(text):
        return [a for group in medico.anclas_de_nodo({"_cuerpo": text}).values() for a in group]

    def folder_words(anchor):
        return [w for w in re.split(r"[\\/]", anchor["carpeta"]) if w]

    cases = [
        ("unidad y barras invertidas", "Ver D:\\repo\\sub\\archivo.py:45 para eso.", ["repo", "sub"], "archivo", "py", 45, 45),
        ("unidad y barras normales", "Ver C:/x/y.cs:120 para eso.", ["x"], "y", "cs", 120, 120),
        ("relativa con barras invertidas", "Ver app\\models\\cosa.py:564 para eso.", ["app", "models"], "cosa", "py", 564, 564),
        ("relativa con barras normales y rango", "Ver app/models/cosa.py:564-570 para eso.", ["app", "models"], "cosa", "py",
         564, 570),
        ("entre comillas invertidas con unidad", "Ver `D:\\repo\\sub\\archivo.py:45` para eso.", ["repo", "sub"], "archivo",
         "py", 45, 45),
        ("rango con unidad", "Ver `D:\\repo\\a.cs:45-50` para eso.", ["repo"], "a", "cs", 45, 50),
        ("POSIX absoluta", "Ver /home/u/p/a.py:12 para eso.", ["home", "u", "p"], "a", "py", 12, 12),
        ("solo el archivo", "Ver Program.cs:91 para eso.", [], "Program", "cs", 91, 91),
        ("unidad en la raíz", "Ver D:\\archivo.py:7 para eso.", [], "archivo", "py", 7, 7),
    ]
    for label, text, words, name, ext, since, until in cases:
        found = parse(text)
        ok = (len(found) == 1 and folder_words(found[0]) == words and found[0]["nombre"] == name
              and found[0]["ext"] == ext and found[0]["desde"] == since and found[0]["hasta"] == until)
        probar(f"la cita «{label}» se separa en carpeta, nombre y línea", ok, (text, found))

    not_citations = [
        ("una carpeta con unidad y sin línea", "Está en D:\\carpeta\\sub y nada más."),
        ("una URL con puerto", "Abre http://x:8080/a para verlo."),
        ("una hora", "Quedamos a las 12:30 en la sala."),
        ("un archivo sin línea", "Mira D:\\repo\\archivo.py y listo."),
        ("un archivo con extensión desconocida", "Mira D:\\repo\\datos.xyz:45 y listo."),
    ]
    for label, text in not_citations:
        probar(f"«{label}» no se toma por una cita", parse(text) == [], (text, parse(text)))

    two = parse("Vale D:\\repo\\sub\\archivo.py:45 y también app/models/cosa.py:564-570.")
    probar("dos citas en el mismo renglón (una con unidad) salen separadas y en orden",
           [(a["nombre"], a["desde"]) for a in two] == [("archivo", 45), ("cosa", 564)], two)

    root = t / "citas_windows"
    (root / "sub").mkdir(parents=True)
    (root / "otro").mkdir()
    lines = "".join(f"linea {n}\n" for n in range(1, 101))
    for folder in ("sub", "otro"):
        (root / folder / "archivo.py").write_text(lines, encoding="utf-8", newline="\n")
    real = {str(root / folder / "archivo.py") for folder in ("sub", "otro")}
    code = medico.Codigo()
    code.indices["X"] = {"archivo.py": sorted(real)}

    def resolve(text):
        anchor = parse(text)[0]
        return medico.archivos_del_ancla(code, "X", anchor, text, "nota.md", {})

    inner = "\\".join(Path(root / "sub").parts[1:])
    inner_posix = inner.replace("\\", "/")
    forms = [f"Ver D:\\{inner}\\archivo.py:45.", f"Ver C:/{inner_posix}/archivo.py:45.", f"Ver `{inner}\\archivo.py:45`.",
             f"Ver {inner_posix}/archivo.py:45.", "Ver `sub\\archivo.py:45`.", "Ver sub/archivo.py:45."]
    resolved = [resolve(text) for text in forms]
    expected = [str(root / "sub" / "archivo.py")]
    probar("seis formas de citar la misma carpeta (unidad con barras invertidas, unidad con barras normales, relativa con "
           "ambas) llegan al mismo archivo entre dos del mismo nombre",
           all(x == expected for x in resolved), resolved)

    original = (medico.base_de_nota, medico.base_de_linea)
    medico.base_de_nota = lambda cerebro, nodo, descripcion: "X"
    medico.base_de_linea = lambda texto, encabezado, base_nota: "X"
    try:
        def node(body, ident):
            return {"id": ident, "grupo": "memoria", "ruta": str(t / f"{ident}.md"), "titulo": ident, "tipo": "nota",
                    "_cuerpo": body, "_frontmatter": {}, "_desfase": 0}
        body = f"Vale `D:\\{inner}\\archivo.py:45` y C:/{inner_posix}/archivo.py:30-40 y sub\\archivo.py:99.\n"
        fake = type("Cerebro", (), {"nodos": [node(body, "citas-windows")]})()
        marked, counts = medico.revisar_anclas(fake, code)
        probar("una nota con citas válidas de Windows a un archivo que existe no sale como problema en el médico",
               marked == [] and counts["revisadas"] == 3 and counts["sinArchivo"] == 0 and counts["ambiguas"] == 0,
               (marked, counts))
        beyond = node(f"Falla en `D:\\{inner}\\archivo.py:500`.\n", "citas-fuera")
        marked, counts = medico.revisar_anclas(type("Cerebro", (), {"nodos": [beyond]})(), code)
        probar("una cita de Windows pasada del final del archivo sí se marca como fuera del archivo",
               len(marked) == 1 and marked[0]["estado"] == "fuera" and marked[0]["archivo"] == expected[0], (marked, counts))
    finally:
        medico.base_de_nota, medico.base_de_linea = original

    short = t / "citas_windows" / "RUNNER~1"
    for folder in (short, t / "citas_windows" / "OTHERS~1"):
        folder.mkdir(exist_ok=True)
        (folder / "corto.py").write_text(lines, encoding="utf-8", newline="\n")
    code.indices["X"]["corto.py"] = sorted(str(t / "citas_windows" / name / "corto.py") for name in ("RUNNER~1", "OTHERS~1"))
    cited = [resolve(text) for text in (f"Ver {short / 'corto.py'}:45.", "Ver `RUNNER~1\\corto.py:45`.",
                                        "Ver RUNNER~1/corto.py:45.")]
    probar("una carpeta con nombre corto de Windows (RUNNER~1) se lee entera en la cita, no cortada en la virgulilla",
           all(x == [str(short / "corto.py")] for x in cited), cited)
    routes = [r for r, _, _ in medico.extraer_rutas("Ver `RUNNER~1\\sub\\leeme.md` y RUNNER~1/otro.md.")]
    probar("una ruta relativa a una nota con nombre corto de Windows se extrae entera",
           routes == ["RUNNER~1\\sub\\leeme.md", "RUNNER~1/otro.md"], routes)
    home = parse("Ver ~/proyecto/app.py:12 y ~~viejo.py:3~~.")
    probar("la virgulilla de la carpeta personal o del tachado no se mete en la cita",
           [(folder_words(a), a["nombre"]) for a in home] == [(["proyecto"], "app"), ([], "viejo")], home)
    found = [m.group(1) for m in importlib.import_module("buscador").code_mentions(
        "Ver C:\\Users\\RUNNER~1\\sub\\corto.py:4 y ~/proyecto/app.py.")]
    probar("el buscador lee entera una ruta de código con nombre corto de Windows",
           found == ["C:\\Users\\RUNNER~1\\sub\\corto.py", "/proyecto/app.py"], found)

    search = importlib.import_module("buscador")
    slowest = {}
    for text in ("Ver C:\\Users\\RUNNER~1\\x.md.", "Ver PROGRA~2\\a.md.", "Ver c:\\users\\runner~1\\x.md."):
        found = [r for r, _, _ in medico.extraer_rutas(text)]
        probar(f"«{text}» lee el nombre corto entero", found == [text[4:-1]], found)
    short_paths = [m.group(1) for m in search.code_mentions("Ver PROGRA~2\\a.py, sub\\runner~1\\b.py y MYDIR~1/c.py.")]
    probar("el buscador lee enteros los nombres cortos de verdad",
           short_paths == ["PROGRA~2\\a.py", "sub\\runner~1\\b.py", "MYDIR~1/c.py"], short_paths)
    for reference in ("HEAD~1/notas.md", "main~2/a.md", "abc1234~3/x.md", "@~2/notas.md", "feature/main~2/a.md"):
        code_text = f"Comparar con {reference[:-2]}py:3 y con {reference}."
        read = ([r for r, _, _ in medico.extraer_rutas(f"Comparar con {reference}")]
                + [m.group(1) for m in search.code_mentions(code_text)]
                + [a["carpeta"] for a in parse(code_text)])
        probar(f"la referencia de git «{reference}» no se lee como una ruta", not any("~" in x for x in read), read)

    for unit in ("a/", "x\\", "a~", "./", "a.b/", "/"):
        text = unit * (40_000 // len(unit))
        start = time.perf_counter()
        list(search.code_mentions(text))
        slowest[unit] = round(time.perf_counter() - start, 3)
    probar("el buscador no se traba con un renglón largo de barras y puntos sin ningún archivo (antes tardaba con el "
           "cuadrado del largo)", max(slowest.values()) < 0.5, slowest)
    for unit in ("a.md/", "a.md ", "x\\a.md:", "C:\\a.md "):
        text = unit * (40_000 // len(unit))
        start = time.perf_counter()
        medico.extraer_rutas(text)
        slowest[unit] = round(time.perf_counter() - start, 3)
    probar("el médico tampoco se traba con un renglón enorme lleno de nombres de nota pegados",
           max(slowest.values()) < 1.5, slowest)
    deep = "carpeta\\" * 60 + "nota.md"
    probar("una ruta larga de verdad (500 letras) se sigue leyendo entera, y un amasijo de más de 1.024 no se toma por ruta",
           [r for r, _, _ in medico.extraer_rutas(f"Ver {deep} y {'a/' * 900}b.md.")] == [deep],
           [len(r) for r, _, _ in medico.extraer_rutas(f"Ver {deep} y {'a/' * 900}b.md.")])
    read = [(m.group(1), m.group(2), m.group(3), m.start()) for m in search.code_mentions(
        "a.py/b.cs:3 - 9 y D:\\x\\c.py:4, xD:\\d.py.")]
    probar("varias rutas pegadas, con unidad y con rango, se leen una por una",
           read == [("a.py", None, None, 0), ("b.cs", "3", "9", 5), ("D:\\x\\c.py", "4", None, 18),
                    ("\\d.py", None, None, 34)], read)

    named = medico.codigo_nombrado("ver `D:\\repo\\Pedidos\\Flags.cs:28-88`, C:/x/PerfilSocio.cs:40 y /home/u/a.py:12")
    probar("los archivos que nombra un renglón se leen igual con unidad, barras normales y POSIX",
           named == {"flags.cs", "perfilsocio.cs", "a.py"}, named)
