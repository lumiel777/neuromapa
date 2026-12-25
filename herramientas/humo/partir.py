from humo.base import *


def lost_lines(before, after):
    return [r for r in before if r not in after and not (r.startswith("- ") and any(x.startswith(r) for x in after))]


def revisar_partir_en_varias(t):
    seccion("Partir sola en tantas partes como haga falta, en una sola pasada")
    import datetime
    medico_mod = importlib.import_module("medico")
    tope = medico_mod.TOKENS_READ * medico_mod.BYTES_POR_TOKEN
    mundo = t / "partir-en-varias"
    memoria = mundo / "memoria"
    memoria.mkdir(parents=True)
    (mundo / "en-vivo").mkdir()
    real = datetime.date.today()
    enorme = memoria / "enorme.md"
    enorme.write_text(frontmatter("enorme", "Cómo se cuida cada planta del vivero, todo junto", "project")
                      + "# Cuidados\n\nUna sección por planta.\n\n"
                      + "".join(f"## Planta {k}\n\n" + "palabra " * 500 + "\n\n" for k in range(36)),
                      encoding="utf-8", newline="\n")
    diario = memoria / "diario.md"
    diario.write_text(frontmatter("diario", "Diario del vivero, un día por entrada", "project")
                      + "# Diario\n\nLo nuevo va abajo.\n\n"
                      + "".join(f"## {(real - datetime.timedelta(days=d)).isoformat()} — día {d}\n\n- **Qué:** "
                                + "palabra " * 450 + "\n- **Listo.**\n\n" for d in range(45, 5, -1)),
                      encoding="utf-8", newline="\n")
    (memoria / "MEMORY.md").write_text("# Memoria\n\n- [Cuidados](enorme.md) — una sección por planta\n"
                                       "- [Diario](diario.md) — un día por entrada\n", encoding="utf-8", newline="\n")
    (mundo / "config.json").write_text(json.dumps({"usuario": "Ana", "partir_sola": True, "fuentes": [
        {"id": "memoria", "nombre": "Memoria", "color": "#E64980", "raices": [[str(memoria), False, ""]],
         "memoria": True, "foco": True}]}, ensure_ascii=False), encoding="utf-8", newline="\n")
    viejo = time.time() - 3600
    for nota in (enorme, diario):
        os.utime(nota, (viejo, viejo))

    def renglones():
        return sorted(r for p in memoria.glob("*.md") for r in p.read_text(encoding="utf-8").split("\n") if r.strip())

    todos = renglones()
    antes = {"enorme": len(enorme.read_bytes()) / tope, "diario": len(diario.read_bytes()) / tope}
    _, que_haria = cerebro_en(mundo, "--por-partir")
    codigo, salida = cerebro_en(mundo, "--partir-llenas")
    partes = sorted(memoria.glob("enorme*.md"))
    secciones = {p.name: [k for k in range(36) if f"## Planta {k}\n" in p.read_text(encoding="utf-8")] for p in partes}
    probar("--por-partir avisa que la parte nueva seguiría pasada del tope y que la misma pasada la volvería a partir",
           "enorme-parte-2.md seguiría pasada del tope, así que la misma pasada la volvería a partir" in que_haria,
           que_haria[-600:])
    probar("una nota sin fechas que triplica el tope se parte en una sola pasada en tantas partes como hagan falta, todas "
           "por debajo del 85 % de una lectura, cada sección entera y en orden",
           codigo == 0 and antes["enorme"] > 2.5 and len(partes) >= 4
           and all(len(p.read_bytes()) < 0.85 * tope for p in partes)
           and sorted(k for ks in secciones.values() for k in ks) == list(range(36))
           and (memoria / "enorme-parte-3.md").exists(), (salida[-500:], {p.name: len(p.read_bytes()) for p in partes}))
    historias = sorted(memoria.glob("diario-historia-*.md"))
    probar("un registro con fechas que triplica el tope pasa lo viejo a varias notas de historia en la misma pasada, ninguna "
           "más llena que lo que acepta una historia, y la nota queda por debajo del 85 %",
           antes["diario"] > 2.5 and len(historias) >= 3
           and all(len(h.read_bytes()) < 0.85 * tope for h in historias)
           and len(diario.read_bytes()) < 0.85 * tope and "día 45\n" in historias[0].read_text(encoding="utf-8"),
           (salida[-500:], {h.name: len(h.read_bytes()) for h in historias}, len(diario.read_bytes())))
    agregados = [r for r in renglones() if r not in todos]
    probar("en todo eso no se pierde ni un renglón (los del índice solo crecen), y cada partida queda en el registro de "
           "partidas", not lost_lines(todos, renglones()) and len(agregados) < 60
           and salida.count("Partió sola") >= len(partes) - 1 + len(historias),
           (len(agregados), salida.count("Partió sola")))


def revisar_renglon_gigante(t):
    seccion("Una memoria con un renglón más grande que una lectura no se parte en bucle")
    mundo = t / "renglon-gigante"
    memoria = mundo / "memoria"
    memoria.mkdir(parents=True)
    (mundo / "en-vivo").mkdir()
    gigante = "**Ronda grande:** " + "; ".join(f"hecho {k} (`{k:07x}`) con algo de texto" for k in range(1800))
    ronda = memoria / "ronda.md"
    ronda.write_text(frontmatter("ronda", "Lo que se hizo en la ronda grande, todo junto", "project")
                     + "# Ronda\n\n" + "".join(f"Antes {k}: " + "palabra " * 60 + "\n\n" for k in range(8))
                     + gigante + "\n\n" + "".join(f"- Cola {k}: " + "palabra " * 40 + "\n" for k in range(25)),
                     encoding="utf-8", newline="\n")
    (memoria / "MEMORY.md").write_text("# Memoria\n\n- [Ronda](ronda.md) — la ronda grande\n", encoding="utf-8",
                                       newline="\n")
    (mundo / "config.json").write_text(json.dumps({"usuario": "Ana", "partir_sola": True, "fuentes": [
        {"id": "memoria", "nombre": "Memoria", "color": "#E64980", "raices": [[str(memoria), False, ""]],
         "memoria": True, "foco": True}]}, ensure_ascii=False), encoding="utf-8", newline="\n")

    def envejecer():
        viejo = time.time() - 3600
        for nota in memoria.glob("*.md"):
            os.utime(nota, (viejo, viejo))

    def con_texto():
        return sorted(r for p in memoria.glob("ronda*.md") for r in p.read_text(encoding="utf-8").split("\n") if r.strip())

    envejecer()
    todos = con_texto()
    codigo, salida = cerebro_en(mundo, "--partir-llenas")
    partes = sorted(memoria.glob("ronda*.md"))
    vacias = [p.name for p in partes if not [r for r in p.read_text(encoding="utf-8").split("\n")[7:]
                                             if r.strip() and not r.startswith(("# ", "Sigue de ", "Sigue en ", "- Sigue en "))]]
    probar("no deja partes vacías ni crea una tras otra: corta por donde puede y para",
           codigo == 0 and len(partes) <= 3 and not vacias
           and sum(gigante in p.read_text(encoding="utf-8") for p in partes) == 1, (salida[-600:], [p.name for p in partes], vacias))
    probar("dice que el renglón gigante hay que pasarlo a ítems a mano, y no se pierde ni un renglón",
           "un solo renglón de" in salida and not [r for r in todos if r not in con_texto()], salida[-600:])
    envejecer()
    codigo, otra = cerebro_en(mundo, "--partir-llenas")
    probar("volver a correrla no crea ninguna parte nueva", codigo == 0 and sorted(memoria.glob("ronda*.md")) == partes,
           (otra[-400:], [p.name for p in sorted(memoria.glob("ronda*.md"))]))


def revisar_memoria_llena(t):
    seccion("Una memoria que pasa el tope durante el día")
    dormir = importlib.import_module("dormir")
    mundo = t / "memoria-llena"
    memoria = mundo / "memoria"
    memoria.mkdir(parents=True)
    (mundo / "en-vivo").mkdir()
    llena, chica = memoria / "bitacora-llena.md", memoria / "chica.md"
    entradas = "".join(f"## {d}/{m}/2026\n\n" + "Se regó el cantero del fondo y se anotó cómo quedó la tierra. " * 30
                       + "\n\n" for m in (7, 8) for d in range(1, 29))
    llena.write_text(frontmatter("bitacora-llena", "Lo que se hizo cada día en el vivero", "project") + "# Bitácora\n\n"
                     + entradas, encoding="utf-8", newline="\n")
    chica.write_text(frontmatter("chica", "Una nota chica del vivero", "project") + "Poco texto.\n", encoding="utf-8",
                     newline="\n")
    (memoria / "MEMORY.md").write_text("# Memoria\n\n- [Bitácora](bitacora-llena.md) — lo de cada día\n"
                                       "- [Chica](chica.md) — poco\n", encoding="utf-8", newline="\n")

    def configurar(**mas):
        (mundo / "config.json").write_text(json.dumps(dict({"usuario": "Ana", "fuentes": [
            {"id": "memoria", "nombre": "Memoria", "color": "#E64980", "raices": [[str(memoria), False, ""]],
             "memoria": True, "foco": True}]}, **mas), ensure_ascii=False), encoding="utf-8", newline="\n")

    def editar(nota):
        entrada = {"hook_event_name": "PostToolUse", "tool_name": "Edit", "session_id": "llena001-x", "cwd": str(mundo),
                   "tool_input": {"file_path": str(nota), "old_string": "Poco", "new_string": "Poco"}}
        return correr_hook("hook_choques.py", json.dumps(entrada).encode("utf-8"), CEREBRO_CONFIG=str(mundo / "config.json"))

    marca = mundo / "en-vivo" / "memoria-llena.txt"

    def desde():
        return marca.read_text(encoding="utf-8").strip() if marca.exists() else None

    configurar()
    editar(llena)
    sin_partir_sola = marca.exists()
    configurar(partir_sola=True)
    editar(chica)
    por_la_chica = marca.exists()
    respuesta = editar(llena)
    primera = desde()
    editar(llena)
    ahora = time.time()
    probar("al editar una memoria que quedó por arriba del tope de un Read, el hook deja una marca (una sola, con la hora "
           "de la primera vez), sin decirle nada al chat; una nota chica o «partir_sola» apagado, no",
           not sin_partir_sola and not por_la_chica and respuesta.returncode == 0 and not respuesta.stdout.strip()
           and primera is not None and desde() == primera, (sin_partir_sola, por_la_chica, primera, respuesta.stdout[:300]))
    probar("con esa marca, el primer pedido que llega pasados 10 minutos larga la partición de fondo (antes esperaba a la "
           "pasada del día siguiente, hasta 20 horas); antes de los 10 minutos, no",
           not dormir.falta_partir(str(mundo), ahora + 60) and dormir.falta_partir(str(mundo), ahora + 601), desde())
    viejo = time.time() - 3600
    os.utime(llena, (viejo, viejo))
    codigo, salida = cerebro_en(mundo, "--partir-llenas")
    probar("esa partición la parte como la pasada (a una nota de historia) y saca la marca, así no se vuelve a largar",
           codigo == 0 and "Partió sola bitacora-llena.md" in salida and (memoria / "bitacora-llena-historia-1.md").exists()
           and not marca.exists() and not dormir.falta_partir(str(mundo), time.time() + 3600), salida[-500:])


def revisar_partir_sola(t):
    seccion("Partir sola la memoria que está por llenarse (partir_sola)")
    import datetime
    ordenar = importlib.import_module("ordenar")
    dormir = importlib.import_module("dormir")
    hoy = datetime.date(2026, 10, 10)
    fechas = [ordenar.fecha_de(texto, hoy) for texto in (
        "2026-10-08 — el aro salía arriba", "Lo último del 6/10 (master)", "31/12, cierre del año", "Versión 0.8/10 lista",
        "3/4/25: la bomba", "1/13 in US style", "30/2 no existe", "sin fecha")]
    probar("lee la fecha del título de una entrada (2026-10-08, 6/10, 3/4/25): sin año toma el último que no cae en el "
           "futuro, y no confunde un número de versión ni una fecha imposible",
           fechas == [datetime.date(2026, 10, 8), datetime.date(2026, 10, 6), datetime.date(2025, 12, 31), None,
                      datetime.date(2025, 4, 3), datetime.date(2026, 1, 13), None, None], fechas)

    def nota_de(dias, relleno=900, titulo="## {f} — arreglo"):
        partes = ["# Registro\n\nLo nuevo va arriba.\n\n"]
        for d in dias:
            f = (hoy - datetime.timedelta(days=d)).isoformat() if d is not None else "sin fecha"
            partes.append(titulo.replace("{f}", f) + f" {d}\n\n- **Problema:** " + "x" * relleno + "\n- **Arreglo:** listo.\n\n")
        return "".join(partes)

    def eleccion(dias, objetivo=0.5, frescos=3):
        texto = nota_de(dias)
        piezas = ordenar.piezas_de(ordenar.renglones_de(texto))
        elegida = ordenar.elegir_viejas(piezas, len(texto.encode()), len(texto.encode()) * objetivo, hoy, frescos)
        if not elegida:
            return None
        return elegida["entradas"], (hoy - elegida["ultima"]).days, (hoy - elegida["primera"]).days
    probar("de un registro con lo nuevo arriba elige las entradas más viejas, las de abajo, hasta dejar la nota en el "
           "tamaño pedido; con lo nuevo abajo, las de arriba",
           eleccion(list(range(20))) == (11, 9, 19) and eleccion(list(range(19, -1, -1))) == (11, 9, 19),
           (eleccion(list(range(20))), eleccion(list(range(19, -1, -1)))))
    probar("nunca se lleva las entradas de los últimos días ni deja menos de tres, aunque la nota siga grande",
           eleccion(list(range(20)), objetivo=0.01, frescos=12) == (7, 13, 19)
           and eleccion(list(range(20)), objetivo=0.01, frescos=0) == (17, 3, 19),
           (eleccion(list(range(20)), 0.01, 12), eleccion(list(range(20)), 0.01, 0)))
    probar("si no puede saber qué es lo viejo no elige nada: fechas desordenadas, todas del mismo día, menos de cuatro "
           "entradas, o entradas sin fecha",
           eleccion([5, 19, 2, 14, 9, 0, 17, 3, 11, 7]) is None and eleccion([8] * 10) is None
           and eleccion([20, 10, 5]) is None and eleccion([None] * 10) is None)
    mundo = t / "partir-sola"
    memoria = mundo / "memoria"
    memoria.mkdir(parents=True)
    (mundo / "en-vivo").mkdir()
    real = datetime.date.today()
    cuerpo = "".join(f"## {(real - datetime.timedelta(days=d)).isoformat()} — arreglo {d}\n\n- **Problema:** "
                     + "palabra " * 130 + "\n- **Arreglo:** listo.\n\n" for d in range(40))
    registro = memoria / "registro.md"
    registro.write_text(frontmatter("registro", "Registro de arreglos del vivero, una entrada por arreglo", "project")
                        + "# Registro\n\nLo nuevo va arriba.\n\n" + cuerpo, encoding="utf-8", newline="\n")
    de_archivo = memoria / "registro-viejo.md"
    de_archivo.write_text(frontmatter("registro-viejo", "(archivo) Lo de antes del registro del vivero, entrada por entrada",
                                      "project") + "# Registro viejo (archivo)\n\n" + cuerpo, encoding="utf-8", newline="\n")
    archivo_antes = de_archivo.read_bytes()
    (memoria / "MEMORY.md").write_text("# Memoria\n\n- [Registro](registro.md) — una entrada por arreglo\n"
                                       "- [Registro viejo (archivo)](registro-viejo.md) — lo de antes\n", encoding="utf-8",
                                       newline="\n")

    def configurar(**mas):
        (mundo / "config.json").write_text(json.dumps(dict({"usuario": "Ana", "fuentes": [
            {"id": "memoria", "nombre": "Memoria", "color": "#E64980", "raices": [[str(memoria), False, ""]],
             "memoria": True, "foco": True}]}, **mas), ensure_ascii=False), encoding="utf-8", newline="\n")

    def renglones():
        return sorted(r for p in memoria.glob("*.md") for r in p.read_text(encoding="utf-8").split("\n") if r.strip())

    antes = registro.read_bytes()
    todos = renglones()
    viejo = time.time() - 3600
    os.utime(registro, (viejo, viejo))
    os.utime(de_archivo, (viejo, viejo))
    configurar()
    _, salud = cerebro_en(mundo, "--salud", "--todo")
    codigo, salida = cerebro_en(mundo, "--dormir")
    _, que_haria = cerebro_en(mundo, "--por-partir")
    probar("apagado de fábrica: el médico avisa que la memoria está por llenarse, --por-partir dice qué entradas pasaría, "
           "y la pasada de cada día no toca nada",
           codigo == 0 and registro.read_bytes() == antes and len(list(memoria.glob("*.md"))) == 3
           and "del tope de un Read" in salud and "La pasada de cada día" not in salud
           and "pasarían a registro-historia-1.md" in que_haria and "Con «partir_sola» prendido" in que_haria
           and "registro-viejo" not in que_haria,
           (salida[-300:], que_haria))
    configurar(partir_sola=True)
    os.utime(registro, None)
    codigo, salida = cerebro_en(mundo, "--dormir")
    probar("prendido, no toca una memoria que se guardó hace menos de diez minutos (otro chat puede estar escribiéndola) y "
           "dice por qué",
           codigo == 0 and registro.read_bytes() == antes and "No partió sola registro.md" in salida
           and "menos de 10 minutos" in salida, salida[-400:])
    os.utime(registro, (viejo, viejo))
    codigo, salida = cerebro_en(mundo, "--dormir")
    historia = memoria / "registro-historia-1.md"
    quedo = registro.read_text(encoding="utf-8")
    se_fue = historia.read_text(encoding="utf-8") if historia.exists() else ""
    agregados = [r for r in renglones() if r not in todos]
    probar("prendido, la pasada de cada día pasa las entradas más viejas a una nota de historia: la memoria queda cerca de "
           "la mitad del tope, las de los últimos días no se mueven y no se pierde ni un renglón",
           codigo == 0 and "Partió sola registro.md" in salida and 20000 < len(quedo.encode()) < 26000
           and all(f"arreglo {d}\n" in quedo for d in range(4)) and "arreglo 39\n" in se_fue and "arreglo 39\n" not in quedo
           and not [r for r in todos if r not in renglones()] and len(agregados) < 12, (salida[-300:], len(quedo), agregados))
    cabeza = nucleo.separar_frontmatter(se_fue)[0]
    indice = (memoria / "MEMORY.md").read_text(encoding="utf-8")
    probar("la nota de historia nace como archivo, con las fechas de lo que lleva en su description y en el renglón del "
           "índice, y la vigente dice a dónde fue lo viejo",
           nucleo.dato(cabeza, "description").startswith("(archivo) Registro: ") and " entradas viejas, del " in
           nucleo.dato(cabeza, "description") and "](registro-historia-1.md) — del " in indice
           and "pasó a [[registro-historia-1]]." in quedo, (cabeza, indice))
    aviso = dormir.aviso_partidas(str(mundo), "chat0001")
    probar("a cada chat le avisa una sola vez qué memoria partió, a qué nota fue lo viejo y que la relea antes de editarla",
           aviso and "registro.md" in aviso and "registro-historia-1.md" in aviso and "releela" in aviso
           and dormir.aviso_partidas(str(mundo), "chat0001") is None and dormir.aviso_partidas(str(mundo), "chat0002"),
           aviso)
    pedido = json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "¿cómo quedó el registro de arreglos del vivero?",
                         "cwd": str(mundo), "session_id": "chat0003-x"}).encode("utf-8")
    del_hook = [correr_hook("hook_servir.py", pedido, CEREBRO_CONFIG=str(mundo / "config.json")).stdout for _ in range(2)]
    probar("y el hook de cada pedido se lo pasa a Claude, también una sola vez por chat",
           b"sola 1 memoria" in del_hook[0] and b"registro-historia-1.md" in del_hook[0] and b"releela" in del_hook[0]
           and b"sola 1 memoria" not in del_hook[1], del_hook)
    partida = registro.read_bytes()
    codigo, salida = cerebro_en(mundo, "--dormir")
    probar("la pasada siguiente no la vuelve a partir, porque ya está por debajo del tope; y una nota de archivo no se "
           "parte nunca sola, por grande que sea",
           codigo == 0 and registro.read_bytes() == partida and len(list(memoria.glob("*.md"))) == 4
           and de_archivo.read_bytes() == archivo_antes, salida[-300:])
    def crecer(desde_dia, cuantas):
        texto = registro.read_text(encoding="utf-8")
        mas = "".join(f"## {(real - datetime.timedelta(days=d)).isoformat()} — arreglo {d}\n\n- **Problema:** "
                      + "palabra " * 130 + "\n- **Arreglo:** listo.\n\n" for d in range(desde_dia, desde_dia + cuantas))
        rastro = texto.rindex("Lo que estaba acá")
        registro.write_text(texto[:rastro] + mas + texto[rastro:], encoding="utf-8", newline="\n")
        os.utime(registro, (viejo, viejo))

    configurar(partir_sola={"desde": 85, "hasta": 60})
    crecer(60, 18)
    todos = renglones()
    en_historia = se_fue.count("\n## ")
    codigo, salida = cerebro_en(mundo, "--dormir")
    junta = historia.read_text(encoding="utf-8")
    cabeza = nucleo.separar_frontmatter(junta)[0]
    cuantas = re.search(r": (\d+) entradas viejas, del ", nucleo.dato(cabeza, "description"))
    dia_viejo = real - datetime.timedelta(days=77)
    probar("cuando vuelve a llenarse, lo viejo se suma a la última nota de historia mientras tenga lugar, en vez de crear "
           "otra: no nace una nota nueva ni un renglón más en el índice, y no se pierde ni un renglón",
           codigo == 0 and "Partió sola registro.md" in salida and not (memoria / "registro-historia-2.md").exists()
           and "arreglo 77\n" in junta and "arreglo 39\n" in junta and "\n## Entradas del " in junta
           and not [r for r in todos if r not in renglones() and not r.startswith("description: ")
                    and "](registro-historia-1.md)" not in r]
           and (memoria / "MEMORY.md").read_text(encoding="utf-8").count("\n- ") == indice.count("\n- "), salida[-300:])
    probar("la description de esa nota y su renglón del índice pasan a contar todas las entradas y las fechas de punta a "
           "punta",
           cuantas and int(cuantas.group(1)) > en_historia - 1
           and f"del {dia_viejo.day}/{dia_viejo.month}/{dia_viejo.year} al " in nucleo.dato(cabeza, "description")
           and f"](registro-historia-1.md) — del {dia_viejo.day}/{dia_viejo.month}/{dia_viejo.year} al "
           in (memoria / "MEMORY.md").read_text(encoding="utf-8"), (cabeza, en_historia))
    crecer(100, 20)
    codigo, salida = cerebro_en(mundo, "--dormir")
    probar("y cuando en la última ya no entra, abre una nota de historia nueva",
           codigo == 0 and (memoria / "registro-historia-2.md").exists()
           and "arreglo 119\n" in (memoria / "registro-historia-2.md").read_text(encoding="utf-8")
           and historia.read_text(encoding="utf-8") == junta, salida[-300:])
    listado = (memoria / "MEMORY.md").read_text(encoding="utf-8")
    _, salud = cerebro_en(mundo, "--salud", "--todo")
    probar("esa segunda historia no le suma un renglón al índice: el de la primera pasa a juntar las dos, y el médico las "
           "sigue contando como listadas",
           listado.count("\n- ") == indice.count("\n- ")
           and re.search(r"\n- Registro, historias \(archivo\): \[1\]\(registro-historia-1\.md\) del [^;\n]+; "
                         r"\[2\]\(registro-historia-2\.md\) del [^;\n]+\n", listado)
           and "no lista" not in salud and "4 entradas" in salud, (listado, salud[:600]))
    segunda = memoria / "registro-historia-2.md"

    def con_lugar(descripcion, peso):
        nodo = {"id": "h2", "ruta": str(segunda), "titulo": "Registro, historia 2 (archivo)", "descripcion": descripcion}
        falso = types.SimpleNamespace(por_id={"h2": nodo}, por_ruta={nucleo.normalizar(segunda): "h2"})
        return ordenar.historia_con_lugar(falso, registro, peso)[0] is not None

    sola = "(archivo) Registro: 20 entradas viejas, del 1/7/2026 al 20/7/2026; lo vigente está en registro"
    probar("solo le agrega a una nota de historia que hizo ella misma y mientras entre: a una escrita a mano (con otra "
           "description) no la toca, y si lo nuevo no entra tampoco",
           con_lugar(sola, 1000) and not con_lugar("(archivo) Lo de julio, escrito a mano; lo vigente está en registro", 1000)
           and not con_lugar(sola, 45000) and not con_lugar(sola.replace("1/7/2026", "41/7/2026"), 1000))
    llena = memoria / "bitacora.md"
    llena.write_text(frontmatter("bitacora", "Bitácora del vivero, una entrada por arreglo", "project")
                     + "# Bitácora\n\nLo nuevo va arriba.\n\n" + cuerpo + cuerpo, encoding="utf-8", newline="\n")

    def de_la_llena(frase="no entra en un Read"):
        salud = cerebro_en(mundo, "--salud", "--todo")[1]
        return next((r for r in salud.splitlines() if "bitacora.md" in r and frase in r), salud[-600:])
    con_pasada = de_la_llena()
    dormir.guardar_partidas(str(mundo), time.time(), [], [
        {"nota": str(llena), "lleno": 176, "motivo": "no tiene ni un renglón suelto por donde cortarla"},
        {"nota": str(registro), "lleno": 90, "espera": True, "motivo": "se guardó hace menos de 10 minutos"}])
    trabada = de_la_llena()
    llena.write_text(frontmatter("bitacora", "Bitácora del vivero, una entrada por arreglo", "project")
                     + "# Bitácora\n\nLo nuevo va arriba.\n\n" + cuerpo, encoding="utf-8", newline="\n")
    casi_trabada = de_la_llena("del tope de un Read")
    dormir.guardar_partidas(str(mundo), time.time(), [], [])
    casi_sola = de_la_llena("del tope de un Read")
    configurar()
    llena.write_text(frontmatter("bitacora", "Bitácora del vivero, una entrada por arreglo", "project")
                     + "# Bitácora\n\nLo nuevo va arriba.\n\n" + cuerpo + cuerpo, encoding="utf-8", newline="\n")
    sin_pasada = de_la_llena()
    probar("con «partir_sola» prendido, la memoria que ya no entra en un Read queda «para revisar» (así no llega a los "
           "chats como problema nuevo) y dice que la pasada la parte sola, no que la partan a mano",
           con_pasada.startswith("REVISAR ") and "la pasada de cada día la parte sola" in con_pasada
           and "--partir-llenas" in con_pasada and "lo decide" not in con_pasada
           and '--partir "bitacora.md"' not in con_pasada, con_pasada)
    probar("si la última pasada no la pudo partir, vuelve a ser un aviso con el motivo y el comando para hacerlo a mano (y "
           "la que está casi llena tampoco promete que la parte sola, pero sí cuando la pasada puede); apagado, sigue el "
           "aviso de antes",
           trabada.startswith("AVISO ") and "no la pudo partir sola: no tiene ni un renglón suelto" in trabada
           and '--partir "bitacora.md"' in trabada and casi_trabada.startswith("REVISAR ")
           and "no la pudo partir sola" in casi_trabada and "la parte sola y lo avisa" not in casi_trabada
           and "La pasada de cada día la parte sola y lo avisa" in casi_sola and "no la pudo" not in casi_sola
           and sin_pasada.startswith("AVISO ") and "lo decide Ana" in sin_pasada
           and '--partir "bitacora.md"' in sin_pasada, (trabada, casi_trabada, casi_sola, sin_pasada))
    llena.unlink()
    configurar(partir_sola={"desde": 40, "hasta": 90})
    codigo, salida = cerebro_en(mundo, "--salud")
    probar("un partir_sola mal escrito (hasta mayor que desde) se rechaza con un mensaje claro",
           codigo != 0 and "partir_sola" in salida and "Traceback" not in salida, salida[-300:])


def check_pending_stays(t):
    seccion("Lo pendiente no se archiva")
    import datetime
    ordenar = importlib.import_module("ordenar")
    hoy = datetime.date(2026, 10, 10)

    def chosen(marks, heading=""):
        text = "# Registro\n\n" + heading + "".join(
            f"## {(hoy - datetime.timedelta(days=d)).isoformat()} — arreglo {d}\n\n- **Problema:** " + "x" * 900
            + f"\n- {marks.get(d, 'listo')}.\n\n" for d in range(19, -1, -1))
        pieces = ordenar.piezas_de(ordenar.renglones_de(text))
        found = ordenar.elegir_viejas(pieces, len(text.encode()), 1, hoy, 3)
        return found and (found["entradas"], (hoy - found["ultima"]).days)

    words = ("Queda PENDIENTE", "RETOMAR ACÁ", "EN CURSO", "Falta publicar", "Se espera el OK", "- [ ] probar",
             "sin probar", "pending review")
    probar("una entrada que dice pendiente, RETOMAR, EN CURSO, falta, espera o sin marcar no se archiva: la tanda, que va "
           "seguida, sale de un solo lado de ella (el que más alivia)", all(chosen({14: w}) == (10, 4) for w in words),
           [(w, chosen({14: w})) for w in words])
    probar("si la más vieja está pendiente, se queda ella y las que siguen se archivan; y las palabras parecidas no frenan",
           chosen({19: "pendiente"}) == (15, 4) and chosen({14: "salió distinto de lo esperado, todo bien"}) == (16, 4),
           (chosen({19: "pendiente"}), chosen({14: "salió distinto de lo esperado, todo bien"})))


def check_unfinished_words(t):
    seccion("Lo hecho a medias tampoco se archiva")
    ordenar = importlib.import_module("ordenar")
    lines = ["HECHO sin publicar"] + [f"sin {w}" for w in ("aplicar", "verificar", "subir", "arreglar", "instalar",
                                                          "mezclar")] + ["queda por probar", "está por publicar"]
    missed = [x for x in lines if not ordenar.piezas_de([f"- {x}\n"])[0]["open"]]
    probar("«sin publicar», «sin aplicar», «por probar» y parecidas cuentan como pendiente", not missed, missed)
    settled = ["ya no hace falta nada", "no quedan pendientes", "no hay nada pendiente", "quedó sin pendientes",
               "bajó el tiempo de espera", "lista de espera llena", "How to do this", "ya no falta", "nothing pending",
               "se borró TODO el caché"]
    wrong = [x for x in settled if ordenar.piezas_de([f"- {x}\n"])[0]["open"]]
    probar("las negaciones y los usos que no son un estado no cuentan como pendiente", not wrong, wrong)
    tags = ["TODO: revisar", "TODO subir", "to-do: subir", "[TODO] subir"]
    missed = [x for x in tags if not ordenar.piezas_de([f"- {x}\n"])[0]["open"]]
    probar("«TODO» y «to-do:» como marca sí cuentan", not missed, missed)


def check_table_cuts(t):
    seccion("El corte no cae en medio de una tabla")
    ordenar = importlib.import_module("ordenar")
    table = "| Planta | Riego |\n|---|---|\n" + "".join(f"| planta {k} | " + "palabra " * 12 + "|\n" for k in range(400))

    def cut(text):
        lines = ordenar.renglones_de(text)
        found = ordenar.elegir_corte(lines, ordenar.piezas_de(lines), 25000, 40000, 2500)
        return found and ordenar.pelado(lines[found["corte"]])

    probar("una tabla larga no se corta entre dos filas: sin otro lugar no la parte, y con un título después corta ahí",
           cut("# T\n\n" + table) is None and cut("# T\n\n" + table + "\n## Cola\n\n" + "palabra " * 500 + "\n")
           == "## Cola", (cut("# T\n\n" + table), cut("# T\n\n" + table + "\n## Cola\n\n" + "palabra " * 500 + "\n")))


def check_one_line_per_note(t):
    seccion("El índice se queda con un renglón por nota")
    ordenar = importlib.import_module("ordenar")
    index = ("# Memoria\r\n\r\n- [Guía](guia.md) — suelo y riego (RETOMAR ACÁ)\r\n  y la poda del invierno.\r\n"
             "- Jefes: [perro](perro.md); [de a uno](jefes.md)\r\n- [Sola, parte 2](sola-parte-2.md) — sigue de sola\r\n"
             "- [Otra](otra.md) — otra cosa\r\n")
    steps = (("guia.md", "guia-parte-2.md", 2), ("guia-parte-2.md", "guia-parte-3.md", 3),
             ("jefes.md", "jefes-parte-2.md", 2), ("jefes-parte-2.md", "jefes-parte-3.md", 3),
             ("sola-parte-2.md", "sola-parte-3.md", 3), ("sola-parte-3.md", "sola-parte-4.md", 4))
    text = index
    for source, destination, number in steps:
        text = ordenar.cambio_de_indice(text, source, destination, "T", "g", number, True)[0] or text
    before, after = index.split("\r\n"), text.split("\r\n")
    probar("seis partes nuevas no suman ni un renglón: cada una entra como enlace corto en el renglón de su nota (aunque "
           "siga en el de abajo, comparta renglón con otras o solo figure una parte), y los demás no cambian",
           len(after) == len(before) and after[2] == before[2] and after[7] == ""
           and after[3] == "  y la poda del invierno. partes [2](guia-parte-2.md), [3](guia-parte-3.md)"
           and after[4] == before[4] + "; partes de jefes [2](jefes-parte-2.md), [3](jefes-parte-3.md)"
           and after[5] == before[5] + "; partes [3](sola-parte-3.md), [4](sola-parte-4.md)"
           and after[6] == before[6], after)
    ordered = ordenar.cambio_de_indice("- [G](g.md) — x; partes [2](g-parte-2.md), [3](g-parte-3.md)\n",
                                       "g-parte-2.md", "g-parte-4.md", "T", "g", 4, True)[0]
    probar("si vuelve a partirse una parte del medio, la nueva se enlaza a continuación de ella: el renglón queda en el "
           "orden de lectura", ordered == "- [G](g.md) — x; partes [2](g-parte-2.md), [4](g-parte-4.md), "
           "[3](g-parte-3.md)\n", ordered)
    def split(line, source="a.md", destination="a-parte-2.md", number=2):
        return ordenar.cambio_de_indice(line, source, destination, "T", "g", number, True)[0]

    grouped = split("- [A](a.md) — x; y; [B](b.md) — z\n")
    probar("en un renglón que junta varias notas, las partes quedan en el tramo de la suya y no pegadas a la otra",
           grouped == "- [A](a.md) — x; y; partes [2](a-parte-2.md); [B](b.md) — z\n"
           and split(grouped, "a-parte-2.md", "a-parte-3.md", 3)
           == "- [A](a.md) — x; y; partes [2](a-parte-2.md), [3](a-parte-3.md); [B](b.md) — z\n"
           and split("- [A](a.md), [B](b.md)\n") == "- [A](a.md) (partes [2](a-parte-2.md)), [B](b.md)\n",
           (grouped, split("- [A](a.md), [B](b.md)\n")))
    row = split("| [A](a.md) | cosas; más |\n")
    probar("si el índice es una tabla, las partes entran dentro de la celda de la nota",
           row == "| [A](a.md); partes [2](a-parte-2.md) | cosas; más |\n"
           and split(row, "a-parte-2.md", "a-parte-3.md", 3)
           == "| [A](a.md); partes [2](a-parte-2.md), [3](a-parte-3.md) | cosas; más |\n", row)
    folders = "- [Otro](v/a.md) — x\n- [A](a.md) — y\n"
    mine = split(folders)
    theirs = split(folders, "v/a.md", "v/a-parte-2.md")
    probar("dos notas que se llaman igual en carpetas distintas no se cruzan: se compara la ruta, no solo el nombre",
           mine == "- [Otro](v/a.md) — x\n- [A](a.md) — y; partes [2](a-parte-2.md)\n"
           and theirs == "- [Otro](v/a.md) — x; partes [2](v/a-parte-2.md)\n- [A](a.md) — y\n"
           and split("- [Otro](v/a.md) — x\n") is None, (mine, theirs))
    nested = t / "nested-index"
    (nested / "v").mkdir(parents=True)
    (nested / "v" / "a.md").write_text("# A\n\nPara qué.\n\n## B\n\nUno.\n\n## C\n\nDos.\n", encoding="utf-8",
                                       newline="\n")
    (nested / "MEMORY.md").write_text("- [A](v/a.md) — y\n", encoding="utf-8", newline="\n")
    plan = ordenar.planear(nested / "v" / "a.md", "", memoria=True, indice=nested / "MEMORY.md", corte=8)[0]
    written = ordenar.indice_para(plan)[1]
    probar("al partir una nota de una subcarpeta, el índice recibe el enlace con su carpeta",
           written == "- [A](v/a.md) — y; partes [2](v/a-parte-2.md)\n".encode("utf-8"), written)
    probar("no repite una parte que ya está, ni inventa un renglón para una nota que el índice no lista",
           ordenar.cambio_de_indice(text, "guia.md", "guia-parte-3.md", "T", "g", 3, True)[0] is None
           and ordenar.cambio_de_indice(text, "nada.md", "nada-parte-2.md", "T", "g", 2, True)[0] is None)


def check_two_writers(t):
    seccion("Dos procesos escribiendo en la memoria a la vez")
    ordenar = importlib.import_module("ordenar")
    dormir = importlib.import_module("dormir")
    folder = t / "two-writers"
    folder.mkdir()
    note, index = folder / "x.md", folder / "MEMORY.md"

    def reset():
        for path in folder.glob("*.md"):
            path.unlink()
        note.write_text("# X\n\nPara qué.\n\n## A\n\nUno.\n\n## B\n\nDos.\n", encoding="utf-8", newline="\n")
        index.write_text("# Memoria\n\n- [X](x.md) — cosas\n", encoding="utf-8", newline="\n")

    def plan():
        return ordenar.planear(note, "", memoria=True, indice=index, titulo_nota="X", corte=8)[0]

    def lines():
        return sorted(r for p in folder.glob("x*.md") for r in p.read_text(encoding="utf-8").split("\n") if r.strip())

    def index_is_sound():
        names = [m.group(1) for m in ordenar.RE_ENLACE.finditer(index.read_text(encoding="utf-8"))]
        return len(names) == len(set(names)) and all((folder / n).is_file() for n in names)

    reset()
    original = lines()
    first, second = plan(), plan()
    real = ordenar.escribir_atomico
    second_result = []
    waiting = ordenar.LOCK_WAIT
    threads = []

    def interleaved(path, content):
        real(path, content)
        if Path(path).name == "x-parte-2.md" and not threads:
            threads.append(threading.Thread(target=lambda: second_result.append(ordenar.aplicar(second, str(folder)))))
            threads[0].start()
            time.sleep(0.3)

    ordenar.escribir_atomico = interleaved
    try:
        _, _, error = ordenar.aplicar(first, str(folder))
        threads[0].join(30)
    finally:
        ordenar.escribir_atomico = real
    probar("la segunda partición de la misma nota, lanzada en el medio de la primera, espera su turno y no toca nada: la "
           "primera queda entera, el índice no enlaza partes que no existen y cada renglón está una vez",
           error is None and second_result and second_result[0][2] and (folder / "x-parte-2.md").is_file()
           and index_is_sound() and [r for r in original if lines().count(r) != 1] == [], (error, second_result, lines()))
    reset()
    original = lines()
    held = plan()
    lock = importlib.import_module("archivos").tomar_candado(str(folder / ordenar.LOCK_FILE))
    ordenar.LOCK_WAIT = 0.1
    try:
        _, _, busy = ordenar.aplicar(held, str(folder))
    finally:
        ordenar.LOCK_WAIT = waiting
        importlib.import_module("archivos").soltar_candado(lock)
    probar("con el candado tomado por otro proceso no escribe nada y lo dice",
           busy and "otro proceso" in busy and lines() == original and not (folder / "x-parte-2.md").exists(), busy)
    for victim, label in (("x-parte-2.md", "la nota que se parte"), ("x.md", "la nota recién recortada")):
        reset()
        original = lines()
        planned = plan()

        def edit_between(path, content, victim=victim):
            real(path, content)
            if victim == "x-parte-2.md" and Path(path).name == victim:
                with open(note, "a", encoding="utf-8", newline="\n") as f:
                    f.write("Lo agregó un chat.\n")
            if victim == "x.md" and Path(path).name == victim:
                with open(note, "a", encoding="utf-8", newline="\n") as f:
                    f.write("Lo agregó un chat.\n")
                with open(index, "a", encoding="utf-8", newline="\n") as f:
                    f.write("- [Y](y.md)\n")

        ordenar.escribir_atomico = edit_between
        try:
            _, _, error = ordenar.aplicar(planned, str(folder))
        finally:
            ordenar.escribir_atomico = real
        kept = lines()
        probar(f"una edición de un chat sobre {label} en medio del cambio no se pisa, y no se pierde ningún renglón",
               error and "Lo agregó un chat." in kept and not [r for r in original if r not in kept], (error, kept))
    reset()
    planned = plan()
    real_remove = ordenar.os.remove

    def fail_on_source(path, content):
        if Path(path).name == "x.md":
            raise PermissionError("x.md tomado")
        real(path, content)

    def stuck(path):
        if str(path).endswith("x-parte-2.md"):
            raise PermissionError("parte tomada")
        real_remove(path)

    ordenar.escribir_atomico, ordenar.os.remove = fail_on_source, stuck
    try:
        saved, _, error = ordenar.aplicar(planned, str(folder))
    finally:
        ordenar.escribir_atomico, ordenar.os.remove = real, real_remove
    probar("si tampoco puede deshacer, no dice que no tocó nada: nombra lo que quedó y dónde está la copia",
           not saved and "no pude deshacer x-parte-2.md" in error and "respaldos" in error and "no toco nada" not in error
           and (folder / "x-parte-2.md").exists(), error)
    reset()
    original = lines()
    planned = plan()
    real_backup = ordenar.respaldar
    ordenar.respaldar = lambda *a, **k: (_ for _ in ()).throw(PermissionError("disco lleno"))
    try:
        _, _, error = ordenar.aplicar(planned, str(folder))
    except OSError as raised:
        error = f"reventó: {raised}"
    finally:
        ordenar.respaldar = real_backup
    probar("si no puede hacer la copia de respaldo, no revienta ni toca nada",
           error and "copia de respaldo" in error and lines() == original, error)
    place = t / "two-wakes"
    (place / "en-vivo").mkdir(parents=True)
    launched = []
    launcher = dormir.problemas.lanzar_de_fondo
    check = dormir.hace_falta
    barrier = threading.Barrier(2)
    calls = threading.local()

    def both_look_first(folder_, now):
        answer = check(folder_, now)
        if not getattr(calls, "seen", False):
            calls.seen = True
            barrier.wait(10)
        return answer

    dormir.problemas.lanzar_de_fondo = launched.append
    dormir.hace_falta = both_look_first
    try:
        wakes = [threading.Thread(target=dormir.despertar, args=(str(place), "programa.py", time.time()))
                 for _ in range(2)]
        for wake in wakes:
            wake.start()
        for wake in wakes:
            wake.join(30)
    finally:
        dormir.problemas.lanzar_de_fondo = launcher
        dormir.hace_falta = check
    probar("dos pedidos en el mismo instante largan una sola pasada", len(launched) == 1, launched)
    held = importlib.import_module("archivos").tomar_candado(dormir.ruta(nucleo.DATOS, dormir.RUN_LOCK))
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            code = dormir.main_dormir()
    finally:
        importlib.import_module("archivos").soltar_candado(held)
    probar("con una pasada ya corriendo, --dormir no arranca otra (no gasta dos veces)",
           code == 1 and "otra pasada" in buffer.getvalue(), buffer.getvalue())


def revisar_partir_siempre(t):
    seccion("Partir sola aunque no se sepa qué es lo viejo (entradas de estos días y «parte 2»)")
    import datetime
    ordenar = importlib.import_module("ordenar")
    dormir = importlib.import_module("dormir")
    hoy = datetime.date(2026, 10, 10)

    def viejas(dias, frescos):
        texto = "# Registro\n\nLo nuevo va arriba.\n\n" + "".join(
            f"## {(hoy - datetime.timedelta(days=d)).isoformat()} — arreglo {d}\n\n- **Problema:** " + "x" * 900
            + "\n- **Arreglo:** listo.\n\n" for d in dias)
        elegida = ordenar.elegir_viejas(ordenar.piezas_de(ordenar.renglones_de(texto)), len(texto.encode()), 1, hoy, frescos)
        return elegida and (elegida["entradas"], (hoy - elegida["ultima"]).days, (hoy - elegida["primera"]).days)
    probar("las entradas de estos días quedan protegidas; si no hay otra salida puede llevarse las más viejas de ellas, y "
           "siempre deja las tres últimas",
           viejas(list(range(8)), 30) is None and viejas(list(range(8)), None) == (5, 3, 7),
           (viejas(list(range(8)), 30), viejas(list(range(8)), None)))

    def relleno(cuanto):
        return ("palabra " * 12 + "\n") * (cuanto // 97)

    def corte(texto):
        renglones = ordenar.renglones_de(texto)
        elegido = ordenar.elegir_corte(renglones, ordenar.piezas_de(renglones), 25000, 40000, 2500)
        if not elegido:
            return None, 0
        return ordenar.pelado(renglones[elegido["corte"]]), len("".join(renglones[:elegido["corte"]]).encode())

    por_titulos = "# Guía\n\nPara qué sirve.\n\n" + "".join(f"## Tema {k}\n\n{relleno(3600)}\n" for k in range(12))
    renglon, queda = corte(por_titulos)
    probar("una nota sin fechas se corta en dos por un título, cerca de la mitad del tope de una lectura",
           renglon and renglon.startswith("## Tema ") and 20000 < queda < 30000, (renglon, queda))
    por_niveles = ("# Guía\n\n## A\n\n" + relleno(15000) + "\n## B\n\n" + relleno(300) + "\n### b1\n\n" + relleno(9500)
                   + "\n### b2\n\n" + relleno(5000) + "\n### b3\n\n" + relleno(6000) + "\n## C\n\n" + relleno(9000))
    renglon, queda = corte(por_niveles)
    probar("entre un título de sección y un subtítulo que cae más cerca de la mitad, corta por el de sección (no parte una "
           "sección si puede evitarlo)", renglon == "## B", (renglon, queda))
    por_items = "# Lista\n\nPara qué sirve.\n\n## Todo\n\n" + "".join(
        f"- ítem {k}: " + "palabra " * 90 + "\n" for k in range(60))
    renglon, queda = corte(por_items)
    probar("si no hay títulos por donde cortar, corta entre dos ítems",
           renglon and renglon.startswith("- ítem ") and 22000 < queda < 28000, (renglon, queda))
    por_parrafos = "".join("".join(f"Párrafo {k} renglón {j} " + "palabra " * 11 + "\n" for j in range(45)) + "\n"
                           for k in range(9))
    renglon, queda = corte(por_parrafos)
    probar("y si tampoco hay ítems, entre dos párrafos separados por un renglón en blanco (nunca en medio de un párrafo)",
           renglon and re.match(r"Párrafo \d renglón 0 ", renglon) and 20000 < queda < 30000, (renglon, queda))
    renglon, queda = corte("".join(f"renglón {j} " + "palabra " * 12 + "\n" for j in range(400)))
    probar("como último recurso, una nota que es un solo párrafo larguísimo se corta entre dos renglones, cerca de la mitad",
           renglon and re.match(r"renglón \d+ ", renglon) and 20000 < queda < 30000, (renglon, queda))
    con_cola = corte("".join(f"renglón {j} " + "palabra " * 12 + "\n" for j in range(400)) + "\n## Cola\n\n" + relleno(1500))
    probar("no corta dentro de un bloque de código (ni como último recurso), y no saca una parte de migajas: si el único "
           "título dejaría casi todo donde está, corta entre renglones",
           corte("Introducción.\n\n" + relleno(4000) + "\n```text\n" + por_parrafos + "```\n")[0] == "```text"
           and corte("Introducción.\n\n```text\n" + por_parrafos + "```\n")[0] is None
           and corte("```text\n" + por_parrafos + "```\n")[0] is None
           and re.match(r"renglón \d+ ", con_cola[0] or "") and 20000 < con_cola[1] < 30000,
           (corte("Introducción.\n\n" + relleno(4000) + "\n```text\n" + por_parrafos + "```\n"),
            corte("Introducción.\n\n```text\n" + por_parrafos + "```\n"), corte("```text\n" + por_parrafos + "```\n"),
            con_cola))
    renglon, queda = corte("Introducción.\n\n" + relleno(4000) + "\n## Único\n\n- ítem grande: " + "palabra " * 5500 + "\n")
    probar("no deja un título solo al final de la primera parte: el corte no cae justo debajo de un título",
           renglon == "## Único", (renglon, queda))
    casi_nada = corte("Introducción.\n\n## Único\n\n- ítem grande: " + "palabra " * 5500 + "\n")
    probar("si arriba del único corte no queda casi nada, no corta: la parte nueva sería igual de grande y se volvería a "
           "partir sin fin", casi_nada[0] is None, casi_nada)
    carpeta = t / "tomos"
    carpeta.mkdir()
    guia = carpeta / "guia.md"
    guia.write_text(frontmatter("guia", "Guía del vivero (VIGENTE): suelo, riego y poda", "project")
                    + "# Guía\n\nPara qué sirve.\n\n## Suelo\n\n- Arena y turba.\n\n## Riego\n\nDos veces por semana.\n\n"
                      "### Goteo\n\n- Media hora.\n- Con filtro.\n\n## Poda\n\nEn invierno.\n", encoding="utf-8", newline="\n")
    indice = carpeta / "MEMORY.md"
    indice.write_text("# Memoria\n\n- [Guía del vivero (VIGENTE)](guia.md) — suelo, riego y poda\n"
                      "- Guía, historias (archivo): [1](guia-historia-1.md) 2025; [2](guia-historia-2.md) 2026\n"
                      "- [Otra](otra.md) — otra cosa\n", encoding="utf-8", newline="\n")

    def renglon_de(ruta, texto):
        return next(i for i, r in enumerate(ordenar.renglones_de(ordenar.leer(ruta)[2])) if ordenar.pelado(r) == texto)

    def con_texto(ruta):
        return [r for r in ruta.read_text(encoding="utf-8").split("\n") if r.strip()]

    original = con_texto(guia)
    cuantos = len(ordenar.renglones_de(ordenar.leer(guia)[2]))
    malos = [ordenar.planear(guia, "", memoria=True, corte=k)[0] for k in (
        0, 3, renglon_de(guia, "# Guía"), renglon_de(guia, "## Riego") - 1, cuantos, cuantos + 5)]
    probar("un corte que se llevaría la nota entera, que cae en el encabezado, en un renglón en blanco o fuera de la nota "
           "se rechaza", malos == [None] * 6, malos)
    plan, error = ordenar.planear(guia, "", memoria=True, indice=indice, titulo_nota="Guía del vivero (VIGENTE)",
                                  corte=renglon_de(guia, "## Riego"))
    falla = ordenar.aplicar(plan, str(carpeta))[2] if plan else error
    parte = carpeta / "guia-parte-2.md"
    quedo = guia.read_text(encoding="utf-8")
    se_fue = parte.read_text(encoding="utf-8") if parte.exists() else ""
    cabeza = nucleo.separar_frontmatter(se_fue)[0]
    probar("la segunda mitad pasa a una nota «…-parte-2» que no es archivo: su description dice de qué nota sigue y qué "
           "secciones lleva, y adentro dice que es la misma nota",
           not falla and nucleo.dato(cabeza, "description") == "Parte 2 de «Guía del vivero» (sigue de guia): «Riego»; «Poda»"
           and "# Guía del vivero, parte 2\n" in se_fue and "Sigue de [[guia]]. No es archivo" in se_fue
           and "\n## Riego\n" in se_fue and "\n### Goteo\n" in se_fue and "\n## Poda\n" in se_fue, (falla, cabeza, se_fue[:300]))
    probar("la primera parte termina diciendo dónde sigue y con qué secciones, y entre las dos no se pierde ni un renglón",
           re.search(r"\n\nSigue en \[\[guia-parte-2\]\] \(5 piezas\): «Riego»; «Poda»\n$", quedo)
           and "## Riego" not in quedo and "## Suelo" in quedo
           and not [r for r in original if r not in con_texto(guia) + con_texto(parte)], quedo[-200:])
    listado = indice.read_text(encoding="utf-8").split("\n")
    probar("la parte 2 no suma un renglón al índice: se enlaza en el renglón de la nota, sin mezclarla con sus historias "
           "de archivo y sin tocar los demás",
           len(listado) == 6 and listado[2] == "- [Guía del vivero (VIGENTE)](guia.md) — suelo, riego y poda; partes "
           "[2](guia-parte-2.md)" and listado[3].endswith("[2](guia-historia-2.md) 2026")
           and listado[4] == "- [Otra](otra.md) — otra cosa", listado)
    plan, error = ordenar.planear(parte, "", memoria=True, indice=indice, titulo_nota="Guía del vivero, parte 2",
                                  corte=renglon_de(parte, "### Goteo"))
    falla = ordenar.aplicar(plan, str(carpeta))[2] if plan else error
    tercera = carpeta / "guia-parte-3.md"
    se_fue = tercera.read_text(encoding="utf-8") if tercera.exists() else ""
    listado = indice.read_text(encoding="utf-8").split("\n")
    probar("si una parte vuelve a llenarse, lo que sale va a «…-parte-3» (no a «…-parte-2-parte-2»), que dice de qué "
           "sección viene lo primero, y en el índice se suma al mismo renglón",
           not falla and "# Guía del vivero, parte 3\n" in se_fue
           and "Sigue de [[guia-parte-2]]; lo primero es de la sección «Riego»." in se_fue
           and len(listado) == 6 and listado[2].endswith("; partes [2](guia-parte-2.md), [3](guia-parte-3.md)")
           and listado[4].startswith("- [Otra]")
           and not [r for r in original if r not in con_texto(guia) + con_texto(parte) + con_texto(tercera)],
           (falla, se_fue[:300], listado))
    cruzado = ("# Memoria\n\n- [Lanzador](lanzador.md) — la 0.8 se cuenta en [guia](guia.md)\n"
               "- [Guía](guia.md) — suelo, riego y poda\n- [Otra](otra.md) — otra cosa\n")
    con_renglon = (ordenar.cambio_de_indice(cruzado, "guia.md", "guia-historia-1.md", "Guía, historia 1 (archivo)",
                                            "del 1/7/2026 al 5/7/2026", 1)[0] or "").split("\n")
    solo_nombrada = (ordenar.cambio_de_indice(cruzado.replace("- [Guía](guia.md) — suelo, riego y poda\n", ""), "guia.md",
                                              "guia-historia-1.md", "Guía, historia 1 (archivo)", "del 1/7/2026 al 5/7/2026",
                                              1)[0] or "").split("\n")
    probar("el renglón nuevo del índice va debajo del renglón propio de la nota, no debajo de otro que solo la nombra "
           "(así el de una historia cayó en otra sección); si ninguno es el propio, debajo del que la nombra",
           con_renglon[3:5] == ["- [Guía](guia.md) — suelo, riego y poda",
                                "- [Guía, historia 1 (archivo)](guia-historia-1.md) — del 1/7/2026 al 5/7/2026"]
           and solo_nombrada[3:4] == ["- [Guía, historia 1 (archivo)](guia-historia-1.md) — del 1/7/2026 al 5/7/2026"],
           (con_renglon, solo_nombrada))
    con_una = ("# Memoria\n\n- [Guía](guia.md) — suelo, riego y poda\n"
               "- [Guía, historia 1 (archivo)](guia-historia-1.md) — del 1/7/2026 al 5/7/2026\n- [Otra](otra.md) — otra cosa\n")
    las_dos, dicho = ordenar.cambio_de_indice(con_una, "guia.md", "guia-historia-2.md", "Guía, historia 2 (archivo)",
                                              "del 6/7/2026 al 9/7/2026", 2)
    probar("la segunda historia de una nota no le suma un renglón al índice: el de la primera pasa a juntar las dos, con el "
           "gancho de cada una entero",
           las_dos == con_una.replace("- [Guía, historia 1 (archivo)](guia-historia-1.md) — del 1/7/2026 al 5/7/2026\n",
                                      "- Guía, historias (archivo): [1](guia-historia-1.md) del 1/7/2026 al 5/7/2026; "
                                      "[2](guia-historia-2.md) del 6/7/2026 al 9/7/2026\n")
           and "pasa a juntar las historias" in dicho, (las_dos, dicho))
    a_mano = con_una.replace("[Guía, historia 1 (archivo)]", "[Lo viejo de la guía]")
    sin_nombre = ordenar.cambio_de_indice(a_mano, "guia.md", "guia-historia-2.md", "Más cosas viejas", "de julio", 2)[0] or ""
    con_nombre = ordenar.cambio_de_indice(a_mano, "guia.md", "guia-historia-2.md", "Guía, historia 2 (archivo)", "de julio",
                                          2)[0] or ""
    probar("si ni el renglón de la primera ni el título de la nueva dicen de qué nota son historia, no inventa un nombre: "
           "agrega el renglón como antes; con uno de los dos alcanza para juntarlas, y el título escrito a mano queda",
           sin_nombre.count("\n- ") == 4 and "- [Lo viejo de la guía](guia-historia-1.md) — del 1/7/2026" in sin_nombre
           and con_nombre.count("\n- ") == 3 and "- Guía, historias (archivo): [1](guia-historia-1.md) Lo viejo de la guía — "
           "del 1/7/2026 al 5/7/2026; [2](guia-historia-2.md) de julio\n" in con_nombre, (sin_nombre, con_nombre))
    de_otra = ("- [Poda, historia 1 (archivo)](poda-historia-1.md) — lo de 2024\n"
               "- [Poda, historia 2 (archivo)](poda-historia-2.md) — lo de 2025\n")
    solo_la_suya = ordenar.cambio_de_indice(con_una + de_otra, "guia.md", "guia-historia-2.md", "Guía, historia 2 (archivo)",
                                            "de julio", 2)[0] or ""
    probar("al partir una nota solo junta las historias de esa nota: los renglones sueltos de otra quedan como estaban (esos "
           "los junta la pasada de cada día, con su copia y su aviso)",
           solo_la_suya.endswith(de_otra) and "- Guía, historias (archivo): [1](guia-historia-1.md)" in solo_la_suya,
           solo_la_suya)
    pegada = carpeta / "pegada.md"
    pegada.write_text("# Notas\n\nPrimera línea.\nÚltima línea.\n## Final\n\nLo del final.\n", encoding="utf-8", newline="\n")
    lista = carpeta / "lista.md"
    lista.write_text("# Lista\n\n- Uno.\n- Dos.\n- Tres.\n", encoding="utf-8", newline="\n")
    sin_blanco = ordenar.planear(pegada, "", memoria=True, corte=renglon_de(pegada, "## Final"))[0]
    entre_items = ordenar.planear(lista, "", memoria=True, corte=renglon_de(lista, "- Tres."))[0]
    probar("el aviso de dónde sigue queda como párrafo aparte aunque el título cortado viniera pegado al texto, y como "
           "ítem cuando el corte cae entre dos ítems",
           sin_blanco and sin_blanco["bytes_fuente"].decode("utf-8").endswith(
               "Última línea.\n\nSigue en [[pegada-parte-2]] (1 pieza): «Final»\n")
           and entre_items and entre_items["bytes_fuente"].decode("utf-8").endswith(
               "- Dos.\n- Sigue en [[lista-parte-2]] (1 pieza): «Tres.»\n"),
           (sin_blanco and sin_blanco["bytes_fuente"][-120:], entre_items and entre_items["bytes_fuente"][-120:]))
    justa = carpeta / "justa.md"
    justa.write_text("".join(f"renglón {j} " + "palabra " * 12 + "\n" for j in range(400)) + "\nCierre: "
                     + "palabra " * 400 + "\n", encoding="utf-8", newline="\n")
    falso = types.SimpleNamespace(carpeta_de={"j": str(carpeta)}, nodos=[], por_id={}, por_ruta={})
    plan, dicho, error = ordenar.plan_sola(falso, {"id": "j", "ruta": str(justa), "titulo": "Justa"},
                                           justa.stat().st_size / 50000, {"desde": 85, "hasta": 50, "dias_frescos": 3}, hoy)
    probar("si ningún corte alcanza a dejarla holgada, igual hace el que más alivia en vez de no hacer nada",
           plan and dicho.get("tomo") and dicho["primero"].startswith("Cierre: ")
           and len(plan["bytes_fuente"]) > 40000, (dicho, error))
    mundo = t / "partir-siempre"
    memoria = mundo / "memoria"
    memoria.mkdir(parents=True)
    (mundo / "en-vivo").mkdir()
    real = datetime.date.today()

    def paso(dias, k):
        return (f"## {(real - datetime.timedelta(days=dias)).isoformat()} — paso {dias}.{k}\n\n- **Qué:** "
                + "palabra " * 450 + "\n- **Listo.**\n\n")

    frescas = memoria / "frescas.md"
    frescas.write_text(frontmatter("frescas", "Mudanza del vivero, paso a paso", "project")
                       + "# Mudanza\n\nLo nuevo va abajo.\n\n" + paso(40, 0)
                       + "".join(paso(d, k) for d in (2, 1, 0) for k in range(4)), encoding="utf-8", newline="\n")
    sin_fechas = memoria / "sinfechas.md"
    sin_fechas.write_text(frontmatter("sinfechas", "Cómo se cuida cada planta del vivero", "project")
                          + "# Cuidados\n\nUna sección por planta.\n\n"
                          + "".join(f"## Planta {k}\n\n" + "palabra " * 450 + "\n\n" for k in range(12)),
                          encoding="utf-8", newline="\n")
    bloque = memoria / "bloque.md"
    bloque.write_text(frontmatter("bloque", "Inventario del vivero, todo seguido", "project") + "```text\n"
                      + "".join(f"renglón {j} " + "palabra " * 12 + "\n" for j in range(400)) + "```\n",
                      encoding="utf-8", newline="\n")
    (memoria / "MEMORY.md").write_text("# Memoria\n\n- [Mudanza](frescas.md) — paso a paso\n"
                                       "- [Cuidados](sinfechas.md) — una sección por planta\n"
                                       "- [Inventario](bloque.md) — todo seguido\n", encoding="utf-8", newline="\n")

    def configurar(**mas):
        (mundo / "config.json").write_text(json.dumps(dict({"usuario": "Ana", "fuentes": [
            {"id": "memoria", "nombre": "Memoria", "color": "#E64980", "raices": [[str(memoria), False, ""]],
             "memoria": True, "foco": True}]}, **mas), ensure_ascii=False), encoding="utf-8", newline="\n")

    def renglones():
        return sorted(r for p in memoria.glob("*.md") for r in p.read_text(encoding="utf-8").split("\n") if r.strip())

    def del_renglon(salida, nombre):
        return next((r for r in salida.split("\n") if nombre in r), "")

    viejo = time.time() - 3600
    for nota in (frescas, sin_fechas, bloque):
        os.utime(nota, (viejo, viejo))
    todos = renglones()
    configurar()
    codigo, salida = cerebro_en(mundo, "--partir-llenas")
    probar("--partir-llenas con «partir_sola» apagado no toca nada y lo dice",
           codigo == 1 and "apagado" in salida and renglones() == todos and len(list(memoria.glob("*.md"))) == 4, salida)
    configurar(partir_sola=True)
    os.utime(sin_fechas, None)
    codigo, salida = cerebro_en(mundo, "--dormir")
    historia = memoria / "frescas-historia-1.md"
    se_fue = historia.read_text(encoding="utf-8") if historia.exists() else ""
    quedo = frescas.read_text(encoding="utf-8")
    rest = memoria / "frescas-parte-2.md"
    rest_text = rest.read_text(encoding="utf-8") if rest.exists() else ""
    probar("cuando lo viejo no alcanza para aliviar la nota, las entradas de estos días no van a la historia (archivo): "
           "la nota se corta en partes, que siguen vigentes",
           codigo == 0 and "Partió sola frescas.md" in salida and "frescas-parte-2.md" in salida
           and not any(f"paso {d}.{k}\n" in se_fue for d in (2, 1, 0) for k in range(4))
           and all(sum(f"paso {d}.{k}\n" in x for x in (quedo, rest_text)) == 1 for d in (2, 1, 0) for k in range(4))
           and len(quedo.encode()) < 30000, (salida[-600:], len(quedo)))
    probar("la que se estaba editando no la toca todavía y dice que vuelve a probar en media hora, sin mandar a nadie a "
           "partirla a mano; la que es un solo bloque sí queda para partir a mano, con el porqué",
           "menos de 10 minutos; vuelve a probar en media hora" in del_renglon(salida, "sinfechas.md")
           and "A mano" not in del_renglon(salida, "sinfechas.md") and "un solo bloque" in del_renglon(salida, "bloque.md")
           and "A mano" in del_renglon(salida, "bloque.md") and not (memoria / "sinfechas-parte-2.md").exists(),
           salida[-600:])
    ahora = time.time()
    falso = mundo / "armar.py"
    falso.write_text("import sys\nfrom pathlib import Path\nPath(__file__).with_name('lanzado.txt').write_text(sys.argv[1])\n",
                     encoding="utf-8")
    antes_de_tiempo = dormir.falta_partir(str(mundo), ahora + 60) or dormir.despertar(str(mundo), str(falso), ahora + 60)
    lanzo = dormir.despertar(str(mundo), str(falso), ahora + 1801)
    for _ in range(100):
        if (mundo / "lanzado.txt").exists():
            break
        time.sleep(0.1)
    lanzado = (mundo / "lanzado.txt").read_text(encoding="utf-8") if (mundo / "lanzado.txt").exists() else ""
    probar("pasada media hora, el primer pedido larga de fondo solo la partición (no toda la pasada del día); antes, nada",
           not antes_de_tiempo and lanzo and lanzado == "--partir-llenas", (antes_de_tiempo, lanzo, lanzado))
    os.utime(sin_fechas, (viejo, viejo))
    todos = renglones()
    codigo, salida = cerebro_en(mundo, "--partir-llenas")
    parte = memoria / "sinfechas-parte-2.md"
    se_fue = parte.read_text(encoding="utf-8") if parte.exists() else ""
    quedo = sin_fechas.read_text(encoding="utf-8")
    cabeza = nucleo.separar_frontmatter(se_fue)[0]
    en_parte = [k for k in range(12) if f"## Planta {k}\n" in se_fue]
    agregados = [r for r in renglones() if r not in todos]
    probar("la nota sin fechas se parte sola en dos: la primera mitad queda, la segunda pasa a «sinfechas-parte-2», cada "
           "sección entera en una de las dos, y no se pierde ni un renglón",
           codigo == 0 and "Partió sola sinfechas.md" in salida and 20000 < len(quedo.encode()) < 30000
           and en_parte and en_parte == list(range(en_parte[0], 12))
           and [k for k in range(12) if f"## Planta {k}\n" in quedo] == list(range(en_parte[0]))
           and not lost_lines(todos, renglones()) and len(agregados) < 12,
           (salida[-400:], len(quedo), en_parte, agregados))
    probar("esa parte 2 nace como nota común (no archivo), queda en el índice y ya no hay nada esperando para reintentar",
           nucleo.dato(cabeza, "description").startswith("Parte 2 de «Cuidados» (sigue de sinfechas): «Planta ")
           and "- [Cuidados](sinfechas.md) — una sección por planta; partes [2](sinfechas-parte-2.md)\n"
           in (memoria / "MEMORY.md").read_text(encoding="utf-8")
           and not dormir.falta_partir(str(mundo), time.time() + 1801), cabeza)
    aviso = dormir.aviso_partidas(str(mundo), "chat0001") or ""
    registro = mundo / "respaldos" / "partidas.log"
    anotado = registro.read_text(encoding="utf-8").splitlines() if registro.exists() else []
    _, que_haria = cerebro_en(mundo, "--por-partir")
    _, salud = cerebro_en(mundo, "--salud", "--todo")
    probar("cada partición queda escrita en un registro (fecha, nota, qué pasó a dónde y la copia), --por-partir muestra lo "
           "último, y a cada chat le avisa de las dos",
           len(anotado) == 2 and "frescas.md" in anotado[0] and "pasó a frescas-parte-2.md, que no es archivo" in anotado[0]
           and "sinfechas.md" in anotado[1] and "pasó a sinfechas-parte-2.md, que no es archivo" in anotado[1]
           and all("copia de antes en " in r and re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d  ", r) for r in anotado)
           and "Lo último que partió sola" in que_haria and "sinfechas-parte-2.md" in que_haria
           and "frescas-parte-2.md" in aviso and "sinfechas-parte-2.md" in aviso and "releela" in aviso,
           (anotado, que_haria[-400:], aviso))
    probar("de la casi llena que la pasada no pudo partir, el médico no promete que se parte sola: dice por qué no y cómo "
           "partirla a mano; y no se queja de las notas nuevas",
           "no la pudo partir sola: no tiene ni un renglón suelto" in del_renglon(salud, "bloque.md:1")
           and '--partir "bloque.md"' in del_renglon(salud, "bloque.md:1")
           and "--partir-llenas lo hace ahora" not in del_renglon(salud, "bloque.md:1")
           and not any("-parte-2.md" in x for x in salud.split("\n") if not x.startswith("INFO")), salud[-900:])
    partidas = {p.name: p.read_bytes() for p in memoria.glob("*.md")}
    codigo, salida = cerebro_en(mundo, "--partir-llenas")
    probar("volver a correrla no parte nada más: lo que ya quedó por debajo del tope no se toca",
           codigo == 0 and {p.name: p.read_bytes() for p in memoria.glob("*.md")} == partidas
           and len(registro.read_text(encoding="utf-8").splitlines()) == 2, salida[-300:])


def check_more_pending_words(t):
    seccion("Más maneras de decir que algo sigue abierto")
    ordenar = importlib.import_module("ordenar")
    opened = ["no probado", "quedó no probada en el juego", "sin compilar", "sin commitear", "por verificar",
              "por revisar", "por subir", "por aplicar", "por arreglar", "todavía no anda", "aún no se hizo",
              "queda probarlo", "quedan publicarlas", "quedó a medias", "no falta nada más que probarlo",
              "TODO el armario del loader", "TODO la prueba en el VPS"]
    missed = [x for x in opened if not ordenar.piezas_de([f"- {x}\n"])[0]["open"]]
    probar("«no probado», «sin compilar», «por subir», «todavía no», «queda probarlo», «a medias» y «no falta nada más "
           "que…» cuentan como pendiente y no se archivan", not missed, missed)
    settled = ["no falta nada"]
    wrong = [x for x in settled if ordenar.piezas_de([f"- {x}\n"])[0]["open"]]
    probar("«no falta nada» no frena el archivado", not wrong,
           wrong)


def check_history_order(t):
    seccion("Primero se archiva el tramo más viejo que alcance")
    import datetime
    ordenar = importlib.import_module("ordenar")
    today = datetime.date(2026, 10, 10)
    text = "# Registro\n\n" + "".join(
        f"## {(today - datetime.timedelta(days=d)).isoformat()} — paso {d}\n\n- "
        + ("PENDIENTE " if d == 14 else "") + "palabra " * 120 + "\n\n" for d in range(19, -1, -1))
    pieces = ordenar.piezas_de(ordenar.renglones_de(text))
    size = len(text.encode("utf-8"))

    def first_day(**options):
        return (today - ordenar.elegir_viejas(pieces, size, size - 3000, today, 3, **options)["primera"]).days

    def heaviest(**options):
        return (today - ordenar.elegir_viejas(pieces, size, 1, today, 3, **options)["ultima"]).days

    probar("con algo pendiente en el medio, si el tramo más viejo alcanza para dejarla holgada se archiva ese, así cada "
           "historia crece en orden de fechas (antes iba el que más pesaba, que podía ser el más nuevo)",
           first_day(enough=size - 3000) == 19, first_day(enough=size - 3000))
    probar("si ninguno alcanza, sigue yendo el que más alivia", heaviest(enough=1) == 4, heaviest(enough=1))


def check_stuck_rename(t):
    seccion("Un cambio de nombre que no se puede deshacer")
    ordenar = importlib.import_module("ordenar")
    folder = t / "stuck-rename"
    folder.mkdir()
    old, new = folder / "vieja.md", folder / "nueva.md"
    old.write_bytes(b"# V\n")
    plan = {"ruta": old, "nueva": new, "datos": [],
            "cambios": [{"ruta": old, "antes": b"# V\n", "despues": b"# N\n", "propio": True}]}
    real_remove, real_undo = ordenar.os.remove, ordenar.undo

    def taken(path):
        raise PermissionError("tomada")

    ordenar.os.remove, ordenar.undo = taken, lambda written: "otro lo cambió mientras tanto"
    try:
        _, error = ordenar.aplicar_nombre(plan, str(folder))
    finally:
        ordenar.os.remove, ordenar.undo = real_remove, real_undo
    probar("si deshacer se detiene, el mensaje dice que ahora hay dos notas y cómo se llaman",
           bool(error) and "dos notas, vieja.md y nueva.md" in error and old.exists() and new.exists(), error)


def check_spaced_part_link(t):
    seccion("Una parte en una carpeta con espacios")
    ordenar = importlib.import_module("ordenar")

    def split(text, source, destination, number):
        return ordenar.cambio_de_indice(text, f"mi carpeta/{source}", f"mi carpeta/{destination}", "T", "g", number, True)[0]

    first = split("- [G](<mi carpeta/g.md>) — riego\n", "g.md", "g-parte-2.md", 2)
    second = split(first or "", "g-parte-2.md", "g-parte-3.md", 3)
    probar("el enlace de cada parte sale entre <> y se vuelve a reconocer en la partición siguiente (antes salía sin "
           "ellos y el enlace quedaba cortado en el espacio)",
           first == "- [G](<mi carpeta/g.md>) — riego; partes [2](<mi carpeta/g-parte-2.md>)\n"
           and second == first.rstrip() + ", [3](<mi carpeta/g-parte-3.md>)\n"
           and split(second or "", "g.md", "g-parte-3.md", 3) is None, (first, second))


def check_reload_only_when_needed(t):
    seccion("La pasada solo vuelve a leer las notas si hace falta")
    ordenar = importlib.import_module("ordenar")
    folder = t / "reload"
    folder.mkdir()
    source, part = folder / "a.md", folder / "a-parte-2.md"
    saved = ordenar.casi_llenas, ordenar.plan_sola, ordenar.aplicar, ordenar.anotar
    counts = []
    try:
        for size in (100, 80000):
            source.write_bytes(b"x\n")
            part.write_bytes(b"x" * size)
            os.utime(source, (time.time() - 3600,) * 2)
            node = {"ruta": str(source)}
            plan = {"ruta": source, "destino": part, "antes_fuente": b"x\n", "bytes_fuente": b"x\n",
                    "bytes_destino": b"x" * size}
            ordenar.casi_llenas = lambda brain, level: [(node, 1.0)] if brain else []
            ordenar.plan_sola = lambda *a: (plan, {}, None)
            ordenar.aplicar = lambda *a: (folder, "", None)
            ordenar.anotar = lambda *a: None
            reloads = []
            ordenar.partir_solas(True, str(folder), {"desde": 85}, recargar=lambda: reloads.append(1))
            counts.append(len(reloads))
    finally:
        ordenar.casi_llenas, ordenar.plan_sola, ordenar.aplicar, ordenar.anotar = saved
    probar("si lo que escribió quedó holgado no vuelve a cargar todas las notas (antes cargaba las miles otra vez para "
           "no encontrar nada); si algo sigue lleno, sí", counts == [0, 1], counts)


def check_qualified_settled(t):
    seccion("Un «no queda nada» con condición sigue pendiente")
    ordenar = importlib.import_module("ordenar")
    lines = ["Pendiente: nada más que probarlo", "Pendientes: ninguno salvo publicar",
             "No queda nada por probar salvo el loader", "No hay nada por publicar hasta que compile",
             "Sin nada por publicar todavía", "No falta nada, pero hay que probarlo",
             "Pendientes: ninguno excepto subirlo", "nada por revisar, menos el índice",
             "Pendiente: nada, solo probarlo", "Pendientes: nada, a excepción de la web",
             "Pendientes: ninguno fuera de publicar", "Pendientes: ninguno aparte de publicar",
             "Pendientes: ninguno, aunque no lo probé", "Pendientes: ninguno (solo probar en el VPS)",
             "Salvo el loader, no queda nada por probar", "Pero no queda nada por probar en la web",
             "Ya no espera al árabe, ahora al dueño", "No falta nada, solo publicarlo",
             "No queda nada pendiente, solo publicar", "No falta nada sino probar",
             "Excepto publicar, no queda nada pendiente", "Menos la web, no falta nada",
             "Sin pendientes de código; en el juego no se probó", "Casi sin pendientes",
             "No queda pendiente la web, sí el juego", "Ya no falta mucho", "Nothing pending except publishing",
             "No falta nada,", "Pendientes: ninguno.", "Pendientes: ninguno. Por confirmar en el juego."]
    missed = [x for x in lines if not ordenar.piezas_de([f"- {x}\n"])[0]["open"]]
    probar("una negación no resuelve nada si en la oración sigue algo o hay un «salvo», «solo», «aunque», «casi» o "
           "parecido (antes esas entradas se podían archivar)", not missed, missed)
    done = ["No queda nada pendiente.", "Sin pendientes.", "No falta nada.",
            "Solo se publicó. No falta nada.", "- (sin pendientes)", "| Sin pendientes |"]
    wrong = [x for x in done if ordenar.piezas_de([f"- {x}\n"])[0]["open"]]
    probar("la negación que cierra su oración sí da por resuelto", not wrong, wrong)


def check_except_forms(t):
    seccion("«Salvo probarlo», «resta probar» y «no se probó»")
    ordenar = importlib.import_module("ordenar")
    lines = ["Listo, salvo probarlo", "Listo salvo la prueba en el juego", "Hecho, resta probar", "No se probó",
             "Todo bien, excepto publicarlo", "Restan dos cosas por confirmar", "No lo probé"]
    missed = [x for x in lines if not ordenar.piezas_de([f"- {x}\n"])[0]["open"]]
    probar("cuentan como pendiente y no se archivan", not missed, missed)
    other = "Salvo un detalle de color, quedó igual"
    probar("un «salvo» sin nada que probar o publicar detrás no frena", not ordenar.piezas_de([f"- {other}\n"])[0]["open"])


PENDING_FRAGMENTS = (
    "pendiente", "pendientes", "Pendientes:", "falta", "faltan", "espera", "esperando", "retomar", "en curso", "pending",
    "waiting", "in progress", "untested", "not tested", "sin probar", "sin publicar", "sin compilar", "por hacer",
    "por probar", "por publicar", "por confirmar", "[ ]", "to-do:", "TODO", "TODO:", "[TODO]", "no probado",
    "todavía no", "a medias", "queda", "quedan", "probar", "publicar", "resta", "needs testing", "no lo compilé")
SETTLED_FRAGMENTS = (
    "sin pendientes", "no falta nada", "ya no falta", "ya no faltan", "no queda nada pendiente", "no quedan pendientes",
    "no hay nada pendiente", "nada por hacer", "ningún pendiente", "cero pendientes", "no hace falta", "ya no hace falta",
    "nothing pending", "none is pending", "no longer pending", "tiempo de espera", "lista de espera", "sala de espera",
    "Pendientes: ninguno.", "pendiente: nada", "TODO en master", "- TODO el equipo", "nada a medias", "nada por probar",
    "ya no espera", "ya no se espera", "ya no hace falta nada")
OTHER_FRAGMENTS = (
    "nada", "ninguno", "no", "ya", "sin", "salvo", "excepto", "menos", "fuera del", "aparte de", "aunque", "pero", "solo",
    "sólo", "sino", "casi", "sí", "si", "ahora", "mucho", "aún", "hasta que", "except", "but", "only", "cuando",
    "después de", "hay que", "el resto", "listo", "quedó", "el loader", "en el juego", "p. ej.", "más que", "lo demás",
    "se", "probó", "hecho", "done", "el", "de", "la web")
LINE_STARTS = ("", "", "", "- ", "- ", "* ", "1. ", "## ", "### ", "> ", "| ", "- [ ] ", "- [x] ", "  ", "```")
JOINTS = (" ", " ", " ", ", ", ". ", "; ", ": ", " (", ") ", "", " — ", "\n", "\n\n", "! ", "? ", "... ")
LINE_ENDS = ("", "", ".", ".", "!", "?", "…", ",", ":", ")", ".)", "**", " |")


def random_entry(rng):
    pools = (SETTLED_FRAGMENTS,) if rng.random() < 0.5 else (PENDING_FRAGMENTS, SETTLED_FRAGMENTS, OTHER_FRAGMENTS)
    lines = []
    for _ in range(rng.choice((1, 1, 1, 2, 3))):
        text = rng.choice(LINE_STARTS)
        for k in range(rng.choice((1, 1, 2, 2, 3, 5))):
            pool = pools[0] if len(pools) == 1 and rng.random() < 0.85 else rng.choice(
                (PENDING_FRAGMENTS, SETTLED_FRAGMENTS, OTHER_FRAGMENTS))
            text += (rng.choice(JOINTS) if k else "") + rng.choice(pool)
        text += rng.choice(LINE_ENDS)
        change = rng.random()
        if change < 0.08:
            text = text.upper()
        elif change < 0.2:
            text = text[:1].upper() + text[1:]
        if rng.random() < 0.1:
            text = text.translate(str.maketrans("áéíóúÁÉÍÓÚ", "aeiouAEIOU"))
        lines.append(text + ("\r\n" if rng.random() < 0.05 else "\n"))
    return "".join(lines)


def check_never_more_settled(t):
    seccion("Lo que la versión de referencia tenía pendiente sigue pendiente")
    import random
    ordenar = importlib.import_module("ordenar")
    reference = importlib.import_module("humo.reference_pending")
    rng = random.Random(20261225)
    entries, settled, violations = 20000, 0, []
    started = time.perf_counter()
    for _ in range(entries):
        lines = ordenar.renglones_de(random_entry(rng))
        for piece in ordenar.piezas_de(lines):
            block = lines[piece["desde"]:piece["hasta"]]
            if not piece["open"]:
                settled += 1
                if any(map(reference.is_pending, block)):
                    violations.append(block)
            title = piece["titulo"]
            if reference.is_pending(title) and not ordenar.is_pending(title):
                violations.append([title])
    elapsed = time.perf_counter() - started
    probar(f"{entries} entradas al azar, {settled} dadas por resueltas: ninguna que la referencia tuviera pendiente "
           f"({len(violations)} violaciones, {elapsed:.1f} s)",
           not violations and settled > 1000 and elapsed < 10, violations[:5])


def check_long_line_speed(t):
    seccion("Un renglón enorme se decide enseguida")
    ordenar = importlib.import_module("ordenar")
    times = []
    for unit in ("sin pendientes. ", "sin pendientes ", "no falta nada. ", "tiempo de espera "):
        line = unit * (200_000 // len(unit) + 1)
        started = time.perf_counter()
        ordenar.is_pending(line)
        times.append(round(time.perf_counter() - started, 3))
    probar("200 KB de «sin pendientes» con y sin puntos tardan menos de 0,5 s cada uno", max(times) < 0.5, times)


def check_stricter_words_and_split_sentences(t):
    seccion("Más reservas y oraciones partidas en dos renglones")
    ordenar = importlib.import_module("ordenar")
    lines = [f"{x}, no falta nada." for x in ("Fuera del loader", "Aparte del loader", "A excepción del loader",
                                              "Exceptuando la web", "Quitando la web", "Descontando la web", "Si compila",
                                              "Cuando compile", "Una vez instalado", "Después de instalar",
                                              "Hay que mirarlo", "La meta", "El objetivo", "No está instalado",
                                              "No quedó bien", "Lo demás", "El resto", "Por ahora", "De momento")]
    lines += ["por confirmar", "por instalar", "por compilar", "por commitear", "por mirar", "queda por ver", "resta verlo",
              "quedan pruebas", "nunca se probó", "no está compilado", "no lo compilé", "needs testing"]
    missed = [x for x in lines if not ordenar.piezas_de([f"- {x}\n"])[0]["open"]]
    probar("las reservas y formas nuevas dejan la entrada pendiente", not missed, missed)
    split = [["- Sin pendientes\n", "  en el código.\n"], ["- Probé el loader y\n", "  no falta nada.\n"]]
    missed = [x for x in split if not ordenar.piezas_de(x)[0]["open"]]
    probar("una negación con la oración partida en dos renglones no resuelve", not missed, missed)
    whole = [["- Se publicó.\n", "  No falta nada.\n"], ["- No falta nada.\n", "\n"], ["## Riego\n", "Sin pendientes.\n"],
             ["- **Sin pendientes.**\n", "  Se publicó.\n"]]
    wrong = [x for x in whole if ordenar.piezas_de(x)[0]["open"]]
    probar("con las oraciones enteras sigue resolviendo", not wrong, wrong)


def check_spaced_round_trip(t):
    seccion("Archivar una nota con espacios en el nombre, ida y vuelta")
    ordenar = importlib.import_module("ordenar")
    folder = t / "carpeta con espacios"
    folder.mkdir()
    note, index = folder / "mi nota.md", folder / "MEMORY.md"
    note.write_text("# Mi nota\n\n" + "".join(f"## Entrada {k}\n\n" + "palabra " * 40 + "\n\n" for k in range(8)),
                    encoding="utf-8", newline="\n")
    index.write_text("# Memoria\n\n- [Mi nota](<mi nota.md>) — el riego\n", encoding="utf-8", newline="\n")
    errors = []
    for number in (1, 2):
        plan, error = ordenar.planear(note, "3", indice=index, titulo_nota="Mi nota", gancho=f"tanda {number}")
        errors.append(error or ordenar.aplicar(plan, str(t / "datos con espacios"))[2])
    broken, count = [], 0
    for path in folder.glob("*.md"):
        text = path.read_text(encoding="utf-8")
        found = [m.group(1) for m in ordenar.RE_ENLACE.finditer(text)]
        count += len(found)
        if len(found) != text.count("](") or not all((folder / x).is_file() for x in found):
            broken.append((path.name, text[:300]))
    written = index.read_text(encoding="utf-8")
    probar("el índice y las notas quedan con enlaces que ordenar reconoce y que llevan a un archivo que existe",
           not any(errors) and not broken and count >= 6 and written.count("historia-") >= 2, (errors, broken, written))
    loose = "".join(f"- [Mi nota, historia {k} (archivo)](<mi nota-historia-{k}.md>) — tanda {k}\n" for k in (1, 2))
    joined = ordenar.juntar_historias(loose)[0]
    probar("juntar historias deja cada enlace entre <>",
           joined.count("](<mi nota-historia-") == 2 and len(joined.strip().split("\n")) == 1, joined)


SLOW_LINK_UNITS = ("[a](<x.md ", "[a](<x ", "[a](<./ ", "[a](< ", "[a](", "](<", "<", "[", "[a](x.md ", "[a](x.md", "x.md", ".md")


def check_link_patterns_speed(t):
    seccion("Los enlaces sin cerrar no traban a nadie")
    ordenar = importlib.import_module("ordenar")
    medico_mod = importlib.import_module("medico")
    patterns = {"RE_ENLACE": ordenar.RE_ENLACE, "RE_WHOLE_LINK": ordenar.RE_WHOLE_LINK,
                "RE_MARKDOWN_LINK": ordenar.RE_MARKDOWN_LINK, "RE_RENGLON_DE_UNA": ordenar.RE_RENGLON_DE_UNA,
                "RE_ENLACE_A_NOTA": medico_mod.RE_ENLACE_A_NOTA}
    slow, worst = [], 0.0
    for unit in SLOW_LINK_UNITS:
        for head in ("", "- ", "[a](", "[a](<"):
            text = head + unit * (200_000 // len(unit) + 1)
            for name, pattern in patterns.items():
                started = time.perf_counter()
                list(pattern.finditer(text))
                elapsed = time.perf_counter() - started
                worst = max(worst, elapsed)
                if elapsed >= 0.5:
                    slow.append((name, unit, round(elapsed, 2)))
                if slow:
                    break
            if slow:
                break
        if slow:
            break
    probar(f"200 KB de cada patrón, en menos de 0,5 s cada expresión (peor {worst:.3f} s)", not slow, slow)


def check_link_patterns_equivalence(t):
    seccion("Las expresiones de enlaces reconocen lo mismo que antes")
    import random
    ordenar = importlib.import_module("ordenar")
    medico_mod = importlib.import_module("medico")
    target = r"((?:(?<=<)|(?<=<\./))[^>#\n]+?\.md|[^)>#\s]+\.md)"
    before = [re.compile(rf"\[[^\]\n]*\]\(\s*<?(?:\./)?{target}[)#>\s]", re.I),
              re.compile(rf"\[[^\]\n]*\]\(\s*<?(?:\./)?{target}[^)\n]*\)", re.I)]
    after = [ordenar.RE_ENLACE, ordenar.RE_WHOLE_LINK]
    names = ("x.md", "mi nota.md", "carpeta/a-parte-2.md", "a.b.md", "Ñandú.MD", "v[1].md", "a-historia-3.md", "x(2.md")
    labels = ("a", "", "Mi nota", "2", "parte de x", "a, b; c")
    words = ("riego", "— el gancho", "(archivo)", "| celda |", "partes", ";", ",", "x.md", "(ver)")
    garbage = ("[", "](", "<", ">", "[a](<x ", "[a](", "](<", ")", "[[x]]", "[b](<./ ")

    def link():
        name = random_.choice(names)
        dest = random_.choice(("", "", "./")) + name + random_.choice(("", "", "#parte"))
        if " " in name or random_.random() < 0.3:
            dest = f"<{dest}>"
        title = random_.choice(("", "", ' "t"'))
        return f"[{random_.choice(labels)}]({dest}{title})"

    random_ = random.Random(20261225)
    different, lost, checked = [], [], 0
    for _ in range(20000):
        parts = [link() if random_.random() < 0.6 else random_.choice(words) for _ in range(random_.randint(1, 5))]
        clean = " ".join(parts)
        for old, new in zip(before, after):
            expected = [(m.span(), m.group(1)) for m in old.finditer(clean)]
            checked += len(expected)
            got = [(m.span(), m.group(1)) for m in new.finditer(clean)]
            if expected != got:
                different.append((clean, expected, got))
        well_formed = link()
        dirty = f"{random_.choice(garbage)} {well_formed} {random_.choice(garbage)}"
        name = before[0].search(well_formed)
        for pattern in (ordenar.RE_ENLACE, medico_mod.RE_ENLACE_A_NOTA):
            if name and "(2" not in well_formed:
                found = [m.group(1 if pattern is ordenar.RE_ENLACE else 2) for m in pattern.finditer(dirty)]
                if name.group(1) not in found:
                    lost.append((pattern.pattern[:30], dirty, found))
    probar(f"en 20.000 renglones bien formados dan los mismos enlaces que las de antes ({checked} enlaces)",
           not different and checked > 30000, different[:3])
    probar("un enlace bien formado rodeado de basura se sigue reconociendo", not lost, lost[:3])


def check_parenthesis_link(t):
    seccion("Una nota con paréntesis en el nombre")
    ordenar = importlib.import_module("ordenar")
    written = ordenar.cambio_de_indice("- [N](<nota(1).md>) — riego\n", "nota(1).md", "nota(1)-historia-1.md", "N, historia 1",
                                       "g", 1)[0] or ""
    names = [m.group(1) for m in ordenar.RE_ENLACE.finditer(written)]
    probar("su enlace sale entre <> y se vuelve a reconocer (antes quedaba sin ellos y ningún lector lo veía)",
           names == ["nota(1).md", "nota(1)-historia-1.md"] and "](<nota(1)-historia-1.md>)" in written
           and ordenar.enlace_a("a(2).md") == "[a(2).md](<a(2).md>)" and ordenar.enlace_a("a.md") == "[a.md](a.md)", written)
    cleaned = ordenar.limpiar("Ver [la nota](<nota(1).md>) y [otra](b.md)")
    probar("al limpiar un título no quedan restos del enlace", cleaned == "Ver la nota y otra", cleaned)
