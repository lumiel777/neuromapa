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

    named = medico.codigo_nombrado("ver `D:\\repo\\Pedidos\\Flags.cs:28-88`, C:/x/PerfilSocio.cs:40 y /home/u/a.py:12")
    probar("los archivos que nombra un renglón se leen igual con unidad, barras normales y POSIX",
           named == {"flags.cs", "perfilsocio.cs", "a.py"}, named)
