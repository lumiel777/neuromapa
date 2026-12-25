from humo.base import *


def check_chat_import_budget(t):
    seccion("La primera lectura de las charlas respeta su tiempo")
    home, folder = t / "budget-home", t / "budget-live"
    project = home / "projects" / "D--budget"
    project.mkdir(parents=True)
    folder.mkdir()
    now = time.time()

    def stamp(seconds):
        return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(now - 86400 + seconds))

    def chat(number, lines):
        rows = [{"type": "assistant", "timestamp": stamp(i), "sessionId": f"b{number:07d}", "cwd": str(t),
                 "message": {"content": [{"type": "tool_use", "name": "Read",
                                          "input": {"file_path": str(t / "memoria" / f"budget-{i % 7}.md")}}]}}
                for i in range(lines)]
        (project / f"chat-{number:02d}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    chat(0, 1000)
    for number in range(1, 30):
        chat(number, 60)
    memory = aprender.Memoria()
    aprender.importar_charlas(memory, folder, now, 0, home)
    first = (memory.charlas["listo"], memory.charlas["eventos"], len(memory.charlas["posiciones"]))
    rounds = 1
    while not memory.charlas["listo"] and rounds < 200:
        memory = aprender.Memoria(memory.datos())
        aprender.importar_charlas(memory, folder, now, 0, home)
        rounds += 1
    whole = aprender.Memoria()
    aprender.importar_charlas(whole, folder, now, None, home)
    probar("sin tiempo de sobra, una pasada lee solo un tramo (antes una carpeta de charlas de menos de 2000 renglones "
           "se leía entera sin mirar el reloj y el hook de Stop moría sin guardar)",
           not first[0] and 0 < first[1] <= 100 and first[2] == 1, first)
    probar("lo leído queda guardado y las pasadas siguientes siguen desde ahí, hasta leer lo mismo que de una sola vez",
           memory.charlas["listo"] and memory.charlas["eventos"] == whole.charlas["eventos"] == 2740 and rounds > 29,
           (rounds, memory.charlas["eventos"], whole.charlas["eventos"]))


def check_compact_learned_file(t):
    seccion("Lo aprendido: sin imágenes ni binarios, guardado compacto")
    folder = t / "compact-data" / "en-vivo"
    folder.mkdir(parents=True)
    note, other, code, image = "d:/p/nota.md", "d:/p/otra.md", "d:/p/app.py", "d:/p/captura.png"
    paths = {note: "D:\\p\\Nota.md", other: "D:\\p\\Otra.md", code: "D:\\p\\App.py", image: "D:\\p\\captura.png"}
    now = time.time()
    links = {note: {code: 4.0, image: 9.0, other: 2.5}, code: {note: 4.0}, other: {note: 2.0}, image: {note: 9.0}}
    old = {"version": 3, "hecho": now - 60, "hasta": now - 3600, "lazos": links,
           "veces": {note: 5.0, code: 4.0, other: 3.0, image: 9.0}, "rutas": paths,
           "viejo": {"lazos": {code: {other: 3.0}, other: {code: 3.0}}, "veces": {code: 3.0, other: 3.0}},
           "charlas": {"listo": True, "hasta": 1.0, "posiciones": {}, "eventos": 0}}
    target = folder / aprender.ARCHIVO
    target.write_text(json.dumps(old), encoding="utf-8")
    loaded = aprender.cargar(folder)
    expected = {note: {code: 4.0, other: 2.5}, code: {note: 4.0}, other: {note: 2.0}}
    probar("un aprendido.json de la versión anterior se sigue leyendo entero, sin las imágenes (nunca se sirven)",
           loaded is not None and loaded.lazos == expected and image not in loaded.veces
           and loaded.viejo.lazos == {code: {other: 3.0}, other: {code: 3.0}}, loaded and loaded.lazos)
    event = {"t": round(now - 600, 3), "s": "cccc1111", "e": "post", "k": "leer", "fs": [paths[image], paths[note]]}
    (folder / "eventos.jsonl").write_bytes(json.dumps(event).encode("utf-8") + b"\r\n")
    memory = aprender.consolidar(folder, ahora=now, segundos=None)[0]
    saved = json.loads(target.read_text(encoding="utf-8"))
    probar("al guardarlo queda cada archivo escrito una vez y las uniones con números, sin las imágenes",
           saved["version"] == aprender.VERSION and "lazos" not in saved and "rutas" not in saved
           and sorted(saved["files"]) == sorted([note, other, code]) and len(saved["links"]["both"]) == 3
           and len(saved["links"]["one"]) == 6, saved)
    again = aprender.Memoria(saved)
    probar("lo guardado compacto se lee igual que lo que había en la memoria, también las uniones de un solo lado",
           all(again.datos()[k] == memory.datos()[k] for k in ("lazos", "veces", "viejo", "rutas"))
           and again.lazos[note][other] != again.lazos[other][note] and again.rutas[note] == paths[note]
           and image not in again.lazos.get(note, {}), (again.lazos, memory.lazos))
    copies = list((folder.parent / "respaldos" / "estado" / aprender.ARCHIVO).glob(f"*-{aprender.ARCHIVO}"))
    probar("antes de pasarlo al formato nuevo queda una copia del viejo",
           len(copies) == 1 and json.loads(copies[0].read_text(encoding="utf-8")) == old, copies)
    broken = aprender.Memoria({"version": aprender.VERSION, "files": [note, 7, code], "links": {"both": [0, 9, 1.0, 0, 1, 2.0,
                                                                                                    "0", 2, 1.0, 0, 2, "x"]},
                               "counts": [0, "x", 5, 1.0], "paths": [9, "x", 0], "viejo": []})
    probar("un archivo compacto con datos raros no tira nada: se descarta lo raro",
           broken.lazos == {} and broken.veces == {} and broken.rutas == {}, (broken.lazos, broken.veces, broken.rutas))


def check_huge_signature(t):
    seccion("Una firma con una hora de miles de cifras")
    import firmas
    try:
        rejected = firmas.pedido_valido("clave", "/x", "1" * 5000 + ":abc") is False
    except ValueError:
        rejected = False
    probar("se rechaza como cualquier firma mala (antes int() fallaba y la conexión se cortaba con una traza en la "
           "consola)", rejected)


def check_orphan_pending(t):
    seccion("Restos a medias en en-vivo\\pendientes")
    folder = Path(hook_evento.PENDIENTES)
    folder.mkdir(parents=True, exist_ok=True)
    old = [folder / "1-1-aaaa.jsonl.escribiendo", folder / "1-2-bbbb.jsonl"]
    fresh = folder / "1-3-cccc.jsonl.escribiendo"
    for path in (*old, fresh):
        path.write_bytes(b'{"t":1')
    for path in old:
        os.utime(path, (time.time() - 3600,) * 2)
    hook_evento.escribir_evento({"t": round(time.time(), 3), "s": "resto001", "e": "post", "h": "Read", "k": "leer"})
    left = sorted(os.listdir(folder))
    probar("lo que quedó a medias hace rato se borra al escribir el siguiente evento (antes quedaba para siempre y "
           "contaba para el tope de 500); lo recién empezado no se toca", left == [fresh.name], left)
    fresh.unlink()


def check_odd_event_name(t):
    seccion("Un nombre de evento que no es texto")
    try:
        skipped = hook_evento.se_anota({"hook_event_name": {"a": 1}}) is False
    except TypeError:
        skipped = False
    probar("no se anota ni deja una falla en el registro de fallas (antes, TypeError)", skipped)


@contextlib.contextmanager
def local_server():
    web = servidor.Servidor(("127.0.0.1", 0), servidor.Manejador)
    thread = threading.Thread(target=web.serve_forever, daemon=True)
    thread.start()
    try:
        yield web.server_address[1]
    finally:
        web.shutdown()
        web.server_close()
        thread.join(5)


def ask(port, path, headers):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.request("GET", path, headers=dict(headers, Host=f"127.0.0.1:{port}"))
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def check_signature_reuse(t):
    seccion("Un pedido firmado repetido")
    import firmas
    with local_server() as port:
        path = "/entrada"
        signed = {"X-Cerebro-Firma": firmas.del_pedido(servidor.clave(), path)}
        answers = [ask(port, path, signed)[0], ask(port, path, signed)[0]]
        entries = [servidor.pedir_entrada(port), servidor.pedir_entrada(port)]
    probar("la misma firma no sirve dos veces para pedir una entrada (antes se podía repetir durante 60 s)",
           answers == [200, 403], answers)
    probar("dos pedidos legítimos en el mismo segundo llevan firmas distintas y los dos entran",
           all(entries) and entries[0] != entries[1], len([e for e in entries if e]))


def check_idle_connection(t):
    seccion("Una conexión que se queda callada")
    limit = servidor.Manejador.timeout
    closed = False
    if limit:
        servidor.Manejador.timeout = 0.5
        try:
            with local_server() as port:
                with socket.create_connection(("127.0.0.1", port), timeout=5) as half:
                    half.sendall(b"GET /hola")
                    try:
                        closed = half.recv(100) == b""
                    except ConnectionError:
                        closed = True
                    except TimeoutError:
                        closed = False
        finally:
            servidor.Manejador.timeout = limit
    probar("el servidor le pone tope de tiempo y la cierra (antes ocupaba un hilo hasta que el otro lado se fuera)",
           bool(limit) and limit <= 60 and closed, (limit, closed))


def check_orphan_temps(t):
    seccion("Temporales que dejó una escritura cortada")
    folder = Path(servidor.EN_VIVO)
    folder.mkdir(parents=True, exist_ok=True)
    old, fresh, other = (folder / ".aprendido.json.o3rl4_93.tmp", folder / ".uso.json.abcd1234.tmp",
                         folder / "apuntes.tmp")
    for path in (old, fresh, other):
        path.write_bytes(b"")
    for path in (old, other):
        os.utime(path, (time.time() - 3 * 86400,) * 2)
    servidor.ordenar_registros()
    left = [p.exists() for p in (old, fresh, other)]
    probar("al ordenar los registros se borran los temporales de la escritura segura de más de un día; uno reciente o un "
           ".tmp de otro nombre se queda (antes quedaban para siempre)", left == [False, True, True], left)
    fresh.unlink(missing_ok=True)
    other.unlink(missing_ok=True)


def check_prune_in_hook(t):
    seccion("La poda de los registros, cortada por tiempo y con candado entre procesos")
    import archivos
    folder = t / "prune-live"
    folder.mkdir()
    for day in (1, 2, 3):
        (folder / f"eventos-2026010{day}-120000.jsonl").write_bytes(
            json.dumps({"t": 1767268800 + day * 86400, "s": "poda0001", "e": "post", "k": "leer"}).encode("utf-8")
            + b"\r\n")
    previous, servidor.EN_VIVO = servidor.EN_VIVO, folder
    now = time.mktime((2026, 1, 5, 12, 0, 0, 0, 0, -1))
    try:
        held = archivos.tomar_candado(folder / "resumen.lock")
        try:
            busy = servidor.ordenar_registros(now)
        finally:
            archivos.soltar_candado(held)
        partial = servidor.ordenar_registros(now, 0)
        saved = len(servidor.cargar_resumen()["archivos"])
        rest = servidor.ordenar_registros(now)
    finally:
        servidor.EN_VIVO = previous
    if archivos.hay_candados():
        probar("si otro proceso está ordenando, no se ordena a la vez (antes el candado valía solo dentro del proceso)",
               busy is None, busy and busy["nuevos"])
    else:
        saltear("el candado entre procesos de la poda: este sistema no tiene candados de archivo, salteado")
    probar("sin tiempo, resume un registro, lo deja guardado y la vez siguiente hace el resto (antes, si el hook moría a "
           "los 5 s, no guardaba nada y repetía todo)",
           bool(partial) and partial["nuevos"] <= 1 and saved >= 1 and len(rest["resumen"]["archivos"]) == 3,
           (partial and partial["nuevos"], saved))


def check_long_query(t):
    seccion("Una consulta larga al servidor")
    import hook_servir

    class Echo:
        secciones = []

        def buscar(self, query, count, groups):
            return {"received": len(query)}

    previous = servidor.indice["actual"]
    servidor.indice["actual"] = Echo()
    try:
        with local_server() as port:
            status, body = ask(port, "/buscar?q=" + "a" * (hook_servir.REQUEST_SPAN + 1),
                               {"X-Cerebro-Clave": servidor.clave()})
            huge = ask(port, "/buscar?q=" + "a" * 70000, {"X-Cerebro-Clave": servidor.clave()})[0]
    finally:
        servidor.indice["actual"] = previous
    received = json.loads(body).get("received") if status == 200 else None
    probar("llega entera hasta el largo que el hook puede armar (antes se cortaba a 300 caracteres), y un pedido HTTP "
           "desmedido se rechaza", received == hook_servir.REQUEST_SPAN + 1 and huge == 414, (status, received, huge))


def check_server_notice_line(t):
    seccion("Una pregunta en el mismo renglón que el aviso de MCP")
    import hook_servir
    question = "¿cómo se arregla el riego del vivero?"
    short = "An MCP server did not start: `MCP_EXAMPLE`. Its tools are unavailable."
    full = ("An MCP server did not start: `MCP_EXAMPLE`. Its tools are unavailable unless you can find them. This is a "
            "failure to start, not a missing capability. If the user's request depends on that server, tell them that it "
            "did not start.")
    cleaned = [hook_servir.clean_request(f"{notice} {question}") for notice in (short, full)]
    alone = [hook_servir.clean_request(f"{notice}\n{question}") for notice in (short, full)]
    spaced = full.replace("`MCP_EXAMPLE`", "`claude.ai Example Calendar`")
    cleaned += [hook_servir.clean_request(f"{spaced} {question}"), hook_servir.clean_request(f"{spaced}\n{question}")]
    cleaned += [hook_servir.clean_request(f"{full} {spaced} {question}"),
                hook_servir.clean_request(f"{short}{short}{short}\n{question}")]
    own = "An MCP server did not start: el mío, ¿cómo lo arreglo?"
    probar("se va el aviso y queda la pregunta (antes se borraba el renglón entero); una frase propia que empieza igual "
           "no se toca",
           cleaned == [question] * 6 and alone == [question] * 2 and hook_servir.clean_request(own) == own,
           (cleaned, alone, hook_servir.clean_request(own)))


def check_single_use_queries(t):
    seccion("La firma de /sobre y /buscar tampoco sirve dos veces")
    import firmas
    import hook_servir

    class Echo:
        secciones = []

        def buscar(self, query, count, groups):
            return {"received": len(query)}

        def sobre(self, query, groups, memoria=None):
            return {"leerPrimero": []}

    previous = servidor.indice["actual"]
    servidor.indice["actual"] = Echo()
    note = Path(servidor.EN_VIVO) / "servidor.json"
    kept = note.read_bytes() if note.is_file() else None
    try:
        with local_server() as port:
            repeated = []
            for path in ("/buscar?q=riego", "/sobre?q=riego"):
                signed = {"X-Cerebro-Firma": firmas.del_pedido(servidor.clave(), path)}
                repeated += [ask(port, path, signed)[0], ask(port, path, signed)[0]]
            note.parent.mkdir(parents=True, exist_ok=True)
            note.write_text(json.dumps({"puerto": port, "pid": os.getpid()}), encoding="utf-8")
            data = str(Path(servidor.EN_VIVO).parent)
            twice = [hook_servir.del_servidor(data, "riego"), hook_servir.del_servidor(data, "riego")]
    finally:
        servidor.indice["actual"] = previous
        if kept is None:
            note.unlink(missing_ok=True)
        else:
            note.write_bytes(kept)
    probar("repetir la misma firma da 403 (antes servía durante 60 s)", repeated == [200, 403, 200, 403], repeated)
    probar("el hook que pregunta dos veces lo mismo en el mismo segundo recibe respuesta las dos veces",
           all(answer is not None for answer in twice), [answer is not None for answer in twice])


def check_slow_index_budget(t):
    seccion("Sin servidor y con un índice que tarda, el hook se rinde a tiempo")
    import buscador
    import hook_servir
    release, searches, rebuilds = threading.Event(), [], []

    class Slow:
        def sobre(self, query, groups, memoria=None):
            searches.append(query)
            time.sleep(0.6)
            return {"leerPrimero": [], "decisiones": [], "comprobar": [], "grupos": []}

    def stuck(**options):
        release.wait(20)

    saved = buscador.desde_disco, buscador.rearmar_de_fondo, hook_servir.DISK_BUDGET
    long_request = " ".join(f"La planta número {word} del vivero necesita riego nuevo cada mañana."
                            for word in ("uno", "dos", "tres", "cuatro", "cinco", "seis")) * 3
    project = str(t / "proyecto")
    try:
        buscador.desde_disco, buscador.rearmar_de_fondo = stuck, lambda path: rebuilds.append(path)
        hook_servir.DISK_BUDGET = 0.4
        start = time.monotonic()
        nothing = hook_servir.contexto(long_request, project, servidor=False)
        waited = time.monotonic() - start
        release.set()
        buscador.desde_disco = lambda **options: Slow()
        hook_servir.DISK_BUDGET = 0.4
        hook_servir.contexto(long_request, project, servidor=False)
    finally:
        release.set()
        buscador.desde_disco, buscador.rearmar_de_fondo, hook_servir.DISK_BUDGET = saved
    probar("si cargar el índice pasa el tiempo, sale sin pista y deja pedido el rearmado (antes el hook pasaba sus 10 s "
           "y se perdían también los otros avisos)", nothing is None and waited < 5 and len(rebuilds) == 1,
           (nothing, round(waited, 1), len(rebuilds)))
    probar("pasado el tiempo no sigue buscando frase por frase", len(searches) == 1, len(searches))


def check_light_hook_imports(t):
    seccion("El hook de cada herramienta no carga lo que no usa")
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import hook_evento; "
            "print(' '.join(m for m in ('tempfile', 'shutil') if m in sys.modules))")
    result = subprocess.run([sys.executable, "-I", "-S", "-c", code, str(CARPETA)], capture_output=True, text=True,
                            timeout=60)
    probar("al cargar no trae tempfile ni shutil (solo los usa quien escribe un archivo): unos 14 ms menos en cada uno de "
           "los dos arranques por herramienta", result.returncode == 0 and not result.stdout.strip(),
           (result.stdout, result.stderr[-300:]))


def check_slow_index_old_fact(t):
    seccion("Editar una nota con un índice que tarda no se lleva los otros avisos")
    import buscador
    import hook_choques
    import hooks_comun
    import cerebro as nucleo
    release, rebuilds = threading.Event(), []
    saved = (buscador.desde_disco, buscador.rearmar_de_fondo, hook_choques.OLD_FACT_BUDGET, nucleo.dentro_de_fuentes,
             hooks_comun.contexto_automatico)
    edit = {"hook_event_name": "PostToolUse", "tool_name": "Edit",
            "tool_input": {"file_path": str(t / "memoria" / "riego.md"), "old_string": "el tanque tiene 500 litros",
                           "new_string": "el tanque tiene 800 litros"}}
    try:
        buscador.desde_disco = lambda **options: release.wait(20)
        buscador.rearmar_de_fondo = lambda path: rebuilds.append(path)
        hook_choques.OLD_FACT_BUDGET = 0.3
        nucleo.dentro_de_fuentes = lambda path: True
        hooks_comun.contexto_automatico = lambda: True
        start = time.monotonic()
        notice = hook_choques.aviso_dato_viejo(edit)
        waited = time.monotonic() - start
    finally:
        release.set()
        (buscador.desde_disco, buscador.rearmar_de_fondo, hook_choques.OLD_FACT_BUDGET, nucleo.dentro_de_fuentes,
         hooks_comun.contexto_automatico) = saved
    probar("el aviso de dato viejo se rinde a tiempo y deja pedido el rearmado (antes el hook pasaba sus 5 s y se perdía "
           "lo que venía después)", notice is None and waited < 5 and len(rebuilds) == 1, (notice, waited, len(rebuilds)))
