from humo.base import *


def revisar_choques(t):
    seccion("Choques entre chats (dos chats o agentes editan el mismo archivo)")
    import choques
    ahora = time.time()
    archivo = str(t / "proyecto" / "codigo" / "Login.cs")

    def edicion(segundos, sesion, agente="", ruta=archivo):
        ev = {"t": round(ahora - segundos, 3), "s": sesion, "e": "post", "h": "Edit", "k": "editar", "f": ruta,
              "c": str(t / "proyecto")}
        if agente:
            ev["a"] = agente
        return json.dumps(ev, separators=(",", ":")).encode("utf-8")

    lineas = [edicion(600, "aaaa0001"), edicion(300, "bbbb0002"), edicion(200, "bbbb0002"),
              edicion(3000, "cccc0003", ruta=str(t / "otro.cs")), edicion(1500, "dddd0004", ruta=str(t / "otro.cs"))]
    hallados = choques.hallar(choques.ediciones_de(lineas, ahora - 7200))
    probar("dos chats en el mismo archivo con 5 min de diferencia es un choque; con 25 min, no",
           len(hallados) == 1 and len(hallados[0]["actores"]) == 2 and hallados[0]["ruta"] == archivo,
           [(c["ruta"], len(c["actores"])) for c in hallados])
    texto = "\n".join(choques.texto(hallados, 2))
    probar("--choques dice el archivo, cada chat y cuántas veces editó",
           "Login.cs" in texto and "(aaaa0001): 1 edición" in texto and "(bbbb0002): 2 ediciones" in texto, texto[:400])
    registro = t / "en-vivo" / "eventos.jsonl"
    with open(registro, "ab") as f:
        f.write(b"\n".join(lineas[:1]) + b"\r\n")
    entrada = {"hook_event_name": "PostToolUse", "tool_name": "Edit", "session_id": "bbbb0002-otra-sesion",
               "tool_input": {"file_path": archivo}, "cwd": str(t / "proyecto")}
    for caso, sesion, espera in (("otro chat lo editó hace 10 min", "bbbb0002-otra-sesion", True),
                                 ("lo editó el mismo chat", "aaaa0001-la-misma", False),
                                 ("sin session_id no sabe cuál es el propio (antes se tomaba a sí mismo por otro chat)", "",
                                  False)):
        entrada["session_id"] = sesion
        r = correr_hook("hook_choques.py", json.dumps(entrada).encode("utf-8"), CEREBRO_CONFIG=str(t / "config.json"))
        try:
            agregado = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""
        except (ValueError, KeyError, TypeError):
            agregado = None
        bien = r.returncode == 0 and ((agregado and "también lo editó" in agregado and "aaaa0001" in agregado) if espera
                                      else r.stdout == b"")
        probar(f'hook_choques.py: {caso}{" → avisa" if espera else " → no dice nada"}', bien, (r.stdout[:300], r.stderr[:200]))
    import hook_choques
    raro = str(t / "proyecto" / "codigo" / "Raro.cs")
    with open(registro, "ab") as f:
        f.write(edicion(60, "eeee0005", ruta=raro) + b"\r\n")
    propio = hook_choques.aviso({"hook_event_name": "PostToolUse", "tool_name": "Edit", "session_id": "eeee0005-x",
                                 "agent_id": "agente/raro con espacios " + "x" * 50, "tool_input": {"file_path": raro}})
    probar("hook_choques.py: un agente con un id raro no se toma a sí mismo por otro (lo compara como lo guarda el "
           "registro)", propio is None, propio)
    nota = str(t / "memoria" / "arreglo-login.md")
    vieja = str(t / "no-existe" / "plan-viejo.md")
    base = {"hook_event_name": "PostToolUse", "session_id": "eeee0005-sola", "cwd": str(t / "proyecto")}

    def aviso_al_escribir(herramienta, entrada_herramienta):
        pedido = json.dumps(dict(base, tool_name=herramienta, tool_input=entrada_herramienta)).encode("utf-8")
        r = correr_hook("hook_choques.py", pedido, CEREBRO_CONFIG=str(t / "config.json"))
        try:
            return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""
        except (ValueError, KeyError, TypeError):
            return None

    rota = aviso_al_escribir("Edit", {"file_path": nota, "old_string": "x", "new_string": f"Ver `{vieja}` para el detalle."})
    rota = rota or ""
    probar("hook_choques.py: escribir en una nota una ruta que no existe → avisa en el momento",
           "plan-viejo.md" in rota and "no existe" in rota and "arreglo-login.md" in rota, rota)
    varias = aviso_al_escribir("MultiEdit", {"file_path": nota, "edits": [{"old_string": "a", "new_string": f"`{vieja}`"}]})
    varias = varias or ""
    probar("hook_choques.py: con MultiEdit también", "plan-viejo.md" in varias, varias)
    probar("hook_choques.py: si la ruta ya estaba antes de la edición, no dice nada",
           aviso_al_escribir("Edit", {"file_path": nota, "old_string": f"Ver `{vieja}`.",
                                      "new_string": f"Ver `{vieja}` y listo."}) == "")
    probar("hook_choques.py: si el renglón dice que se borró, no dice nada",
           aviso_al_escribir("Write", {"file_path": nota, "content": f"`{vieja}` (se borró el 30/9)."}) == "")
    probar("hook_choques.py: una ruta que existe, o un archivo que no es nota, no dice nada",
           aviso_al_escribir("Write", {"file_path": nota, "content": f"Ver `{nota}`."}) == ""
           and aviso_al_escribir("Write", {"file_path": str(t / "proyecto" / "codigo" / "x.py"), "content": f"`{vieja}`"}) == "")
    nueva = t / "memoria" / "enlaces-de-prueba.md"
    textos = {"roto": "Ver [[otra-que-no-existe]] y [la guía](guia-perdida.md).", "sano": "Ver [[arreglo-login]]."}
    dichos = {}
    try:
        for clave, texto in textos.items():
            nueva.write_text(f"---\nname: enlaces\ndescription: prueba\n---\n{texto}\n", encoding="utf-8")
            dichos[clave] = aviso_al_escribir("Write", {"file_path": str(nueva), "content": texto}) or ""
    finally:
        nueva.unlink()
    roto = dichos["roto"]
    probar("hook_choques.py: un enlace [[…]] o [texto](nota.md) a una nota que no existe → avisa en el momento; uno sano, no",
           "otra-que-no-existe" in roto and "guia-perdida.md" in roto and "enlaces a notas" in roto and dichos["sano"] == "",
           dichos)
    indice = t / "memoria" / "MEMORY.md"
    intacto = indice.read_bytes()
    largo = "- [Login](arreglo-login.md) — " + "el estado de hoy y todo el detalle del arreglo, " * 6 + "PROBADO ayer"
    de_dos = "- Login, historias (archivo): [1](arreglo-login.md) " + "x" * 150 + "; [2](arreglo-login-bis.md) " + "y" * 150
    corto = "- [Perfil](perfil-ana.md) — quién es Ana y cómo trabaja"
    otro_largo = "- [Regla](regla-sin-comentarios.md) — " + "sin comentarios en el código, " * 9
    ajeno = t / "proyecto" / "MEMORY.md"
    try:
        indice.write_bytes(("# Memoria\r\n\r\n" + "\r\n".join([corto, largo, de_dos, otro_largo]) + "\r\n").encode("utf-8"))
        sin_enlace = "- " + "un renglón largo de un archivo que no es el índice de la memoria, " * 5
        ajeno.write_text(sin_enlace + "\n", encoding="utf-8", newline="\n")
        del_largo = aviso_al_escribir("Edit", {"file_path": str(indice), "old_string": "x", "new_string": largo}) or ""
        de_adentro = aviso_al_escribir("Edit", {"file_path": str(indice), "old_string": "x",
                                                "new_string": "PROBADO ayer"}) or ""
        del_corto = aviso_al_escribir("MultiEdit", {"file_path": str(indice), "edits": [
            {"old_string": "x", "new_string": corto + "\n"}, {"old_string": "y", "new_string": de_dos}]})
        repetido = aviso_al_escribir("Edit", {"file_path": str(indice), "old_string": "x", "new_string": "el"})
        entero = aviso_al_escribir("Write", {"file_path": str(indice), "content": "lo que sea"}) or ""
        de_afuera = aviso_al_escribir("Edit", {"file_path": str(ajeno), "old_string": "x", "new_string": sin_enlace})
    finally:
        indice.write_bytes(intacto)
        ajeno.unlink()
    probar("hook_choques.py: dejar en el índice un renglón de más de 220 letras para una sola nota → avisa en el momento, "
           "con cuántas letras tiene y en qué renglón, aunque la edición haya tocado solo un pedazo",
           f"un renglón de {len(largo)} letras (el 4)" in del_largo and "MEMORY.md" in del_largo
           and "hasta unas 200 letras" in del_largo and f"un renglón de {len(largo)} letras (el 4)" in de_adentro,
           (del_largo, de_adentro))
    probar("hook_choques.py: no avisa por un renglón largo que esa edición no tocó, ni por el que junta varias notas, ni "
           "cuando lo escrito está en tantos renglones que no se sabe cuál fue, ni en un MEMORY.md que no es de la memoria",
           del_corto == "" and repetido == "" and de_afuera == "", (del_corto, repetido, de_afuera))
    probar("hook_choques.py: si el índice se escribió entero, nombra todos los renglones largos, del más largo al más corto",
           f"2 renglones largos: el 4 ({len(largo)} letras), el 6 ({len(otro_largo)} letras)" in entero, entero)
    revisar_dato_viejo(t, aviso_al_escribir)


def revisar_dato_viejo(t, aviso_al_escribir):
    import buscador
    import hook_choques
    memoria = t / "memoria"
    notas_de_prueba = {
        "dato-a.md": "# Medición\n\nLa justa sale en 92 de 111 preguntas, con el corrector prendido.\n",
        "dato-b.md": "# Resumen\n\nUna línea.\nEn el examen la justa sale en 92 de 111.\n",
        "dato-c.md": "# Historia (archivo)\n\nEl 3/10 la justa sale en 92 de 111.\n",
        "dato-d.md": "# Avance\n\nQuedó hecho el 3/10 a la tarde, y arrancó la fase 1 de la web.\n",
    }
    for nombre, texto in notas_de_prueba.items():
        (memoria / nombre).write_text(frontmatter(nombre[:-3], "prueba del dato viejo", "project") + texto,
                                      encoding="utf-8")
    guardado = buscador.ruta_del_indice()
    try:
        guardado.unlink(missing_ok=True)
        buscador.desde_disco()
        a, b = str(memoria / "dato-a.md"), memoria / "dato-b.md"
        (memoria / "dato-a.md").write_text(notas_de_prueba["dato-a.md"].replace("92 de", "93 de"), encoding="utf-8")
        cambio = {"file_path": a, "old_string": "La justa sale en 92 de 111", "new_string": "La justa sale en 93 de 111"}
        dicho = aviso_al_escribir("Edit", cambio) or ""
        probar("hook_choques.py: si una edición cambia un dato (92 → 93) y otra nota todavía dice el de antes, avisa en el "
               "momento con la nota y la línea (no la nota editada ni una de historia)",
               "dato-b.md:" in dicho and "«sale en 92 de»" in dicho and "dato-a.md:" not in dicho and "dato-c.md" not in dicho,
               dicho)
        linea = next((i for i, r in enumerate(b.read_text(encoding="utf-8").split("\n"), 1) if "92 de" in r), None)
        probar("hook_choques.py: la línea que da es la de verdad en el archivo", f"dato-b.md:{linea} " in dicho, (linea, dicho))
        probar("hook_choques.py: con MultiEdit también",
               "dato-b.md" in (aviso_al_escribir("MultiEdit", {"file_path": a, "edits": [
                   {"old_string": cambio["old_string"], "new_string": cambio["new_string"]}]}) or ""))
        b.write_text(b.read_text(encoding="utf-8").replace("92 de", "93 de"), encoding="utf-8")
        probar("hook_choques.py: si la otra nota ya se corrigió, no avisa aunque el índice guardado todavía diga lo de antes "
               "(se confirma en el archivo)", aviso_al_escribir("Edit", cambio) == "")
        b.write_text(b.read_text(encoding="utf-8").replace("93 de", "92 de"), encoding="utf-8")
        reescrita = {"file_path": a, "old_string": "La justa sale en 92 de 111", "new_string": "Ya no se mide así"}
        fecha = {"file_path": a, "old_string": "hecho el 3/10 a la tarde", "new_string": "hecho el 4/10 a la tarde"}
        chico = {"file_path": a, "old_string": "arrancó la fase 1 del plan", "new_string": "arrancó la fase 2 del plan"}
        probar("hook_choques.py: no avisa si la frase se reescribió entera (no es el mismo dato cambiado), si cambió una "
               "fecha, ni si un número de una o dos cifras sigue con otra palabra («la fase 1 del plan» no es «la fase 1 "
               "de la web»)",
               all(aviso_al_escribir("Edit", c) == "" for c in (reescrita, fecha, chico)))
        base = {"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": cambio}
        probar("hook_choques.py: con Write (no se sabe qué había antes), desde un agente, o en un .md que no es nota, no avisa",
               hook_choques.aviso_dato_viejo(dict(base, tool_name="Write")) is None
               and hook_choques.aviso_dato_viejo(dict(base, agent_id="agente-1")) is None
               and hook_choques.aviso_dato_viejo(dict(base, tool_input=dict(cambio, file_path=str(t / "fuera.md")))) is None)
    finally:
        for nombre in notas_de_prueba:
            (memoria / nombre).unlink(missing_ok=True)
        guardado.unlink(missing_ok=True)


def revisar_recuerdo(t):
    seccion("Aviso al editar código (la nota que suele ir con ese archivo)")
    c = aprender.clave
    carpeta = aprender.en_vivo()
    codigo = str(t / "proyecto" / "codigo" / "Sesion.cs")
    nota = str(t / "memoria" / "arreglo-login.md")
    floja = str(t / "memoria" / "suelta.md")
    extenso = str(t / "proyecto" / ("x" * 150) / ("y" * 150) / "Largo.cs")
    perfil = str(t / "memoria" / "perfil-ana.md")
    plano = str(t / "proyecto" / "pendientes.txt")
    guardado = carpeta / aprender.ARCHIVO
    previo = guardado.read_bytes() if guardado.is_file() else None
    registro = carpeta / "eventos.jsonl"
    largo = registro.stat().st_size if registro.is_file() else 0
    guardado.write_text(json.dumps({"version": aprender.VERSION, "hecho": time.time(),
                                    "lazos": {c(codigo): {c(nota): 4.0, c(floja): 3.0}, c(nota): {c(codigo): 4.0, c(plano): 4.0},
                                              c(floja): {c(codigo): 3.0}, c(extenso): {c(perfil): 4.0},
                                              c(perfil): {c(extenso): 4.0}, c(plano): {c(nota): 4.0}},
                                    "veces": {c(codigo): 7.0, c(nota): 4.0, c(floja): 3.0, c(extenso): 4.0, c(perfil): 4.0,
                                              c(plano): 4.0},
                                    "rutas": {c(codigo): codigo, c(nota): nota, c(floja): floja, c(extenso): extenso,
                                              c(perfil): perfil, c(plano): plano}}),
                        encoding="utf-8")

    def anotar(**ev):
        with open(registro, "ab") as f:
            f.write(json.dumps(dict(ev, t=round(time.time(), 3)), separators=(",", ":")).encode("utf-8") + b"\r\n")

    def editar(sesion, ruta=codigo, **extra):
        entrada = dict({"hook_event_name": "PostToolUse", "tool_name": "Edit", "session_id": sesion,
                        "cwd": str(t / "proyecto"), "tool_input": {"file_path": ruta, "old_string": "a", "new_string": "b"}},
                       **extra)
        r = correr_hook("hook_choques.py", json.dumps(entrada).encode("utf-8"), CEREBRO_CONFIG=str(t / "config.json"),
                        CLAUDE_PLUGIN_DATA="")
        try:
            return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""
        except (ValueError, KeyError, TypeError):
            return None

    try:
        primera = editar("ffff0006-primera") or ""
        with open(registro, "rb") as f:
            f.seek(largo)
            nuevos = [json.loads(x) for x in f.read().splitlines() if x.strip()]
        recuerdos = [e for e in nuevos if e.get("e") == "recuerda"]
        probar("al editar un archivo de código, le dice a Claude qué nota suele ir con él (de lo aprendido) y lo anota en "
               "el registro solo con rutas",
               "arreglo-login.md" in primera and "Sesion.cs" in primera and len(recuerdos) == 1
               and set(recuerdos[0]) <= {"t", "s", "e", "h", "k", "c", "f", "fs", "z"} and recuerdos[0].get("fs") == [nota]
               and recuerdos[0].get("f") == codigo, (primera, recuerdos))
        probar("en el mismo chat, la segunda edición del mismo archivo ya no avisa", editar("ffff0006-primera") == "")
        rotado = carpeta / "eventos-20200101-000000.jsonl"
        registro.rename(rotado)
        registro.write_bytes(b"")
        try:
            probar("aunque el registro rote, no repite el aviso en el mismo chat (antes buscaba solo en el registro nuevo)",
                   editar("ffff0006-primera") == "")
        finally:
            registro.write_bytes(rotado.read_bytes() + registro.read_bytes())
            rotado.unlink()
        anotar(s="iiii0009", a="agente7", e="post", h="Read", k="leer", f=nota)
        probar("si la nota la leyó un agente y no el chat, igual se la recuerda al chat",
               "arreglo-login.md" in (editar("iiii0009-chat") or ""))
        probar("con una ruta de más de 300 letras avisa una sola vez (antes, en cada edición)",
               "perfil-ana.md" in (editar("jjjj0010-largo", ruta=extenso) or "")
               and editar("jjjj0010-largo", ruta=extenso) == "")
        anotar(s="gggg0007", e="post", h="Read", k="leer", f=nota)
        probar("si el chat ya leyó la nota más unida al archivo, no avisa (tampoco baja a una más floja)",
               editar("gggg0007-leyo") == "")
        probar("un agente no recibe el aviso, y editar una nota tampoco avisa",
               editar("hhhh0008-x", agent_id="a1", agent_type="Explore") == "" and editar("hhhh0008-x", ruta=nota) == "")
        probar("editar un archivo que no es código (un .txt) no avisa, aunque lo aprendido lo una a una nota",
               editar("kkkk0011-txt", ruta=plano) == "")
        anotar(s="ffff0006", e="compacta", h="", k="compacta")
        probar("después de comprimir la memoria vuelve a avisar (Claude ya no lo tiene presente)",
               "arreglo-login.md" in (editar("ffff0006-primera") or ""))
    finally:
        if previo is None:
            guardado.unlink(missing_ok=True)
        else:
            guardado.write_bytes(previo)
        with open(registro, "r+b") as f:
            f.truncate(largo)
    medidor = consultas.Medidor()
    base = time.time() - 600
    for ev in ({"t": base, "s": "ffff0006", "e": "recuerda", "k": "recuerda", "f": codigo, "fs": [nota]},
               {"t": base + 5, "s": "ffff0006", "e": "recuerda", "k": "recuerda", "f": codigo, "fs": [str(t / "otra.md")]},
               {"t": base + 60, "s": "ffff0006", "e": "post", "k": "leer", "f": nota}):
        medidor.anotar(ev)
    r = medidor.resumen()
    linea = consultas.linea_recuerdos(r)
    probar("--salud cuenta cuántas notas recordó al editar y cuántas se leyeron después",
           r["recordadas"] == 2 and r["recordadasLeidas"] == 1 and "le recordó 2 notas" in linea and "1 (50 %)" in linea,
           (r, linea))
    probar("si en esas horas solo hubo notas recordadas, --salud no dice que el hook no anotó nada (antes se contradecía)",
           "no anotó nada" not in consultas.linea_consultas(r), consultas.linea_consultas(r))


def revisar_guardar(t):
    seccion("Recordar guardar (al compactar y al terminar sin anotar nada)")
    registro = aprender.en_vivo() / "eventos.jsonl"
    largo = registro.stat().st_size if registro.is_file() else 0
    nota = str(t / "memoria" / "arreglo-login.md")
    ahora = time.time()

    def anotar(**ev):
        with open(registro, "ab") as f:
            f.write(json.dumps(dict({"t": round(time.time(), 3)}, **ev), separators=(",", ":")).encode("utf-8") + b"\r\n")

    def editar(sesion, cuantos, extension="cs", desde=0, cuando=None, carpeta="proyecto"):
        for i in range(cuantos):
            anotar(s=sesion, e="post", h="Edit", k="editar", f=str(t / carpeta / f"archivo{desde + i}.{extension}"),
                   **({"t": round(cuando, 3)} if cuando else {}))

    def correr(evento, sesion, **entorno):
        entrada = {"hook_event_name": evento, "session_id": sesion + "-x", "cwd": str(t / "proyecto")}
        if evento == "SessionStart":
            entrada["source"] = entorno.pop("fuente", "compact")
        r = correr_hook("hook_guardar.py", json.dumps(entrada).encode("utf-8"),
                        CEREBRO_CONFIG=str(t / "config.json"), **dict({"CLAUDE_PLUGIN_DATA": ""}, **entorno))
        try:
            return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""
        except (ValueError, KeyError, TypeError):
            return None

    def recordatorios(sesion):
        with open(registro, "rb") as f:
            f.seek(largo)
            return [e for e in map(json.loads, (x for x in f.read().splitlines() if x.strip()))
                    if e.get("e") == "guarda" and e.get("s") == sesion]

    try:
        compactada = correr("SessionStart", "gu000001")
        anotados = recordatorios("gu000001")
        probar("al volver de compactar, le dice a Claude que pase a la memoria lo decidido y lo anota sin texto del chat",
               "se acaba de compactar" in (compactada or "") and len(anotados) == 1 and anotados[0].get("p") == "compact"
               and set(anotados[0]) <= {"t", "s", "e", "h", "k", "p", "c", "z"}, (compactada, anotados))
        probar("al abrir o retomar una charla no dice nada", correr("SessionStart", "gu000002", fuente="startup") == ""
               and correr("SessionStart", "gu000002", fuente="resume") == "")
        probar("al terminar sin haber cambiado nada no dice nada", correr("Stop", "gu000003") == "")
        editar("gu000004", 5)
        fin = correr("Stop", "gu000004")
        anotados = recordatorios("gu000004")
        probar("al terminar después de cambiar 5 archivos sin tocar la memoria, le recuerda guardar y lo anota con la cuenta",
               "se cambiaron 5 archivos" in (fin or "") and "todavía no se escribió nada" in (fin or "")
               and len(anotados) == 1 and anotados[0].get("p") == "fin" and anotados[0].get("n") == 5, (fin, anotados))
        editar("gu000004", 5, desde=10)
        probar("recién recordado no vuelve a recordar enseguida, aunque siga cambiando archivos",
               correr("Stop", "gu000004") == "")
        editar("gu000005", 4)
        probar("con menos de 5 archivos y sin commit no molesta", correr("Stop", "gu000005") == "")
        anotar(s="gu000005", e="post", h="Bash", k="ejecutar", b="commit")
        probar("con un commit alcanza un solo archivo cambiado, y lo cuenta",
               "y se hizo 1 commit" in (correr("Stop", "gu000005") or ""))
        editar("gu000006", 6, cuando=ahora - 120)
        anotar(s="gu000006", e="post", h="Edit", k="editar", f=nota, t=round(ahora - 60, 3))
        anotar(s="gu000006", e="post", h="Bash", k="ejecutar", b="commit", t=round(ahora - 30, 3))
        probar("si escribió en la memoria después de cambiar los archivos, no dice nada (aunque haga el commit después)",
               correr("Stop", "gu000006") == "")
        editar("gu000006", 5, desde=20)
        despues = correr("Stop", "gu000006") or ""
        probar("lo que cambia después de escribir en la memoria vuelve a contar, y lo dice así",
               "desde la última vez que esta charla escribió en la memoria se cambiaron 5 archivos" in despues, despues)
        editar("gu000012", 6)
        anotar(s="gu000012", e="post", h="Write", k="crear", f=str(t / "memoria-por-junction" / "arreglo-login.md"))
        probar("escribir la memoria por un junction también cuenta como haberla escrito", correr("Stop", "gu000012") == "")
        editar("gu000007", 6, "txt", desde=10)
        editar("gu000007", 6, "md", carpeta="afuera")
        probar("los textos sueltos y los .md (aunque no sean notas del mapa) no cuentan como archivos cambiados",
               correr("Stop", "gu000007") == "")
        editar("gu000013", 5, cuando=ahora - 1800)
        anotar(s="gu000013", e="guarda", k="guarda", p="fin", t=round(ahora - 1200, 3))
        editar("gu000013", 2, desde=10)
        probar("lo cambiado antes del último recordatorio ya no cuenta", correr("Stop", "gu000013") == "")
        anotar(s="gu000008", e="guarda", k="guarda", p="fin", t=round(ahora - 600, 3))
        editar("gu000008", 5)
        anotar(s="gu000009", e="guarda", k="guarda", p="fin", t=round(ahora - 1200, 3))
        editar("gu000009", 5)
        probar("después de un recordatorio espera 15 minutos antes del siguiente",
               correr("Stop", "gu000008") == "" and "se cambiaron 5 archivos" in (correr("Stop", "gu000009") or ""))
        editar("gu000010", 5)
        probar("con el contexto automático del plugin apagado no recuerda nada",
               correr("Stop", "gu000010", CLAUDE_PLUGIN_DATA=str(t), CLAUDE_PLUGIN_OPTION_SERVIR_CONTEXTO="") == ""
               and correr("SessionStart", "gu000010", CLAUDE_PLUGIN_DATA=str(t),
                          CLAUDE_PLUGIN_OPTION_SERVIR_CONTEXTO="") == "")
        evento = hook_evento.recordatorio("gu000011", "C:/x", "otra cosa", True)
        probar("el evento del recordatorio solo lleva el motivo conocido y una cuenta entera",
               evento["p"] == "fin" and "n" not in evento and hook_evento.recordatorio("a", "", "compact", 7)["n"] == 7,
               evento)
    finally:
        with open(registro, "r+b") as f:
            f.truncate(largo)
