from humo.base import *


def check_init_wizard(t):
    seccion("neuromapa init arma el config.json sin editar JSON")
    import init_wizard
    root = t / "init"
    repo = root / "mi-proyecto"
    repo.mkdir(parents=True)
    has_git = crear_repo(repo)
    claude_home = root / "claude"
    claude_home.mkdir()

    def env_for(path):
        return {"CEREBRO_CONFIG": str(path), "CLAUDE_CONFIG_DIR": str(claude_home)}

    def run_init(path, *options, folder=repo):
        return subprocess.run([sys.executable, str(CARPETA / "neuromapa.py"), "init", *options], cwd=folder, input="",
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                              env=dict(os.environ, PYTHONIOENCODING="utf-8", **env_for(path)))

    def read_json(path):
        return json.loads(Path(path).read_text(encoding="utf-8"))

    def backups_of(path):
        folder = Path(path).parent / "respaldos" / "estado" / "config.json"
        return sorted(folder.glob("*-config.json")) if folder.is_dir() else []

    def run_inline(path, answers, arguments=(), folder=repo):
        os.environ.update(env_for(path))
        replies = iter(answers)
        output = io.StringIO()

        def reply(text):
            output.write(text + "\n")
            answer = next(replies)
            if answer is KeyboardInterrupt:
                raise KeyboardInterrupt
            return answer

        with contextlib.redirect_stdout(output):
            code = init_wizard.run(list(arguments), input_fn=reply, interactive=True, folder=folder)
        return code, output.getvalue()

    if not has_git:
        saltear("neuromapa init con git: no se pudo crear un repositorio de prueba")
        return
    fresh = root / "datos-nueva" / "config.json"
    r = run_init(fresh, "--auto")
    data = read_json(fresh) if fresh.is_file() else {}
    try:
        loaded = configuracion.cargar(fresh)
    except configuracion.ConfigInvalida as error:
        loaded = {"error": str(error)}
    check = subprocess.run([sys.executable, str(CARPETA / "neuromapa.py"), "chequeo"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120, cwd=repo,
                           env=dict(os.environ, PYTHONIOENCODING="utf-8", **env_for(fresh))).stdout
    config_lines = [x for x in check.split("\n") if "onfiguraci" in x]
    probar("--auto en una carpeta con git crea un config.json que cargar acepta, con el proyecto y SIN freno (no se "
           "activa solo), y el chequeo no marca la configuración",
           r.returncode == 0 and [p["alias"] for p in loaded.get("proyectos", [])] == ["mi-proyecto"]
           and "freno" not in data and loaded.get("freno") is None
           and config_lines and not any("FALTA" in x or "ojo" in x for x in config_lines),
           (r.returncode, r.stderr[-300:], r.stdout[-300:], data, config_lines))
    probar("al terminar dice qué quedó y cómo verlo todo con el chequeo",
           "mi-proyecto" in r.stdout and "chequeo" in r.stdout, r.stdout)

    r2 = run_init(fresh, "--auto")
    probar("correrlo dos veces no duplica el proyecto, no reescribe, no hace otro respaldo y dice que no hacía falta nada",
           r2.returncode == 0 and len(read_json(fresh)["proyectos"]) == 1 and read_json(fresh) == data
           and "no hacía falta cambiar nada" in r2.stdout and not backups_of(fresh), (r2.stdout, r2.stderr))

    own = root / "datos-propia" / "config.json"
    own.parent.mkdir()
    previous = {"usuario": "Ana", "proyectos": [{"raiz": str(root / "otro"), "alias": "otro"}],
                "aprender": False, "freno": {"tokens_de_agentes_por_hora": 777, "workflow_siempre": True},
                "_nota": "mía"}
    own.write_text(json.dumps(previous, ensure_ascii=False), encoding="utf-8")
    r3 = run_init(own, "--si")
    merged = read_json(own)
    copies = backups_of(own)
    probar("con un config.json previo conserva sus claves propias (usuario, aprender, el freno y una nota), suma el "
           "proyecto, deja un respaldo con el contenido anterior y --si es lo mismo que --auto",
           r3.returncode == 0 and merged["usuario"] == "Ana" and merged["aprender"] is False
           and merged["_nota"] == "mía" and merged["freno"] == previous["freno"]
           and [p["alias"] for p in merged["proyectos"]] == ["otro", "mi-proyecto"]
           and len(copies) == 1 and json.loads(copies[0].read_text(encoding="utf-8")) == previous,
           (r3.returncode, r3.stderr[-300:], merged, copies))

    forced = run_init(own, "--forzar", "--auto")
    after = read_json(own)
    probar("--forzar empieza de cero (sin las claves de antes) pero antes deja otro respaldo",
           forced.returncode == 0 and "usuario" not in after
           and [p["alias"] for p in after["proyectos"]] == ["mi-proyecto"] and len(backups_of(own)) >= 1,
           (forced.stderr[-300:], after))

    broken = root / "datos-rota" / "config.json"
    broken.parent.mkdir()
    broken.write_text("{ esto no es json", encoding="utf-8")
    r4 = run_init(broken, "--auto")
    probar("un config.json roto no se pisa sin --forzar: dice qué hacer y no lo toca",
           r4.returncode == 1 and broken.read_text(encoding="utf-8") == "{ esto no es json" and "--forzar" in r4.stderr
           and "Traceback" not in r4.stderr, (r4.returncode, r4.stderr[-300:]))

    no_backup = root / "datos-sin-respaldo" / "config.json"
    no_backup.parent.mkdir()
    no_backup.write_text('{"usuario": "Ana"}', encoding="utf-8")
    (no_backup.parent / "respaldos").write_text("estorbo", encoding="utf-8")
    r5 = run_init(no_backup, "--auto")
    r5b = run_init(no_backup, "--auto", "--forzar")
    probar("si no se puede dejar el respaldo, no escribe nada (tampoco con --forzar) y lo dice claro",
           r5.returncode == 1 and r5b.returncode == 1 and no_backup.read_text(encoding="utf-8") == '{"usuario": "Ana"}'
           and "copia" in r5.stderr and "Traceback" not in r5.stderr + r5b.stderr, (r5.stderr, r5b.stderr))

    null_brake = root / "datos-freno-nulo" / "config.json"
    null_brake.parent.mkdir()
    null_brake.write_text('{"freno": null}', encoding="utf-8")
    r6 = run_init(null_brake, "--auto")
    probar("un freno null en el config previo se avisa en el resumen", r6.returncode == 0 and "null" in r6.stdout, r6.stdout)

    saved = {k: os.environ.get(k) for k in ("CEREBRO_CONFIG", "CLAUDE_CONFIG_DIR")}
    try:
        code, output = run_inline(root / "datos-interactiva" / "config.json", ["", "s", "2.500.000"])
        interactive = read_json(root / "datos-interactiva" / "config.json")
        probar("el modo interactivo con respuestas simuladas (Enter = sí al proyecto, sí al freno, otro tope con puntos) "
               "escribe lo elegido",
               code == 0 and interactive["freno"]["tokens_de_agentes_por_hora"] == 2500000
               and [p["alias"] for p in interactive["proyectos"]] == ["mi-proyecto"], (code, interactive, output[-300:]))

        code, output = run_inline(root / "datos-enter" / "config.json", ["", ""])
        pressed = read_json(root / "datos-enter" / "config.json")
        probar("en el modo interactivo, Enter en la pregunta del freno es NO (la pregunta lo muestra como s/N) y no "
               "pregunta el tope",
               code == 0 and "freno" not in pressed and "s/N" in output and "Tope" not in output
               and len(pressed["proyectos"]) == 1, (code, pressed, output[-300:]))

        code, _ = run_inline(root / "datos-no" / "config.json", ["n", "n"])
        declined = read_json(root / "datos-no" / "config.json")
        probar("respondiendo «n» al proyecto y al freno no escribe ni uno ni otro, y el config igual carga",
               code == 0 and "freno" not in declined and not declined.get("proyectos")
               and configuracion.cargar(root / "datos-no" / "config.json")["freno"] is None, (code, declined))

        bad_cap = root / "datos-tope-malo" / "config.json"
        code, output = run_inline(bad_cap, ["s", "s", "abc", "-5", "0"])
        probar("un tope que no es un número entero positivo se repite y, tras tres intentos, NO activa el freno y lo dice",
               code == 0 and "freno" not in read_json(bad_cap) and "No activé el freno" in output,
               (code, read_json(bad_cap), output[-300:]))

        cancelled = root / "datos-cancelado" / "config.json"
        code, output = run_inline(cancelled, ["s", KeyboardInterrupt])
        probar("Ctrl+C en una pregunta sale con 130 y no escribe nada", code == 130 and not cancelled.exists(), (code, output))

        code, output = run_inline(root / "datos-decimal" / "config.json", ["n", "s", "1.5", "2,5", "1.500"])
        decimal = read_json(root / "datos-decimal" / "config.json")
        probar("un tope con decimales («1.5», «2,5») se rechaza y se vuelve a preguntar, sin convertirlo a 15 o 25",
               code == 0 and decimal["freno"]["tokens_de_agentes_por_hora"] == 1500 and output.count("Tiene que ser") == 2,
               (code, decimal, output[-300:]))
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    raw = str(repo).upper()
    if raw != str(repo) and os.path.isdir(raw):
        spelled = root / "datos-mayusculas" / "config.json"
        spelled.parent.mkdir()
        if os.sep == "\\":
            raw = raw.replace("/", "\\")
        spelled.write_text(json.dumps({"proyectos": [{"raiz": raw, "alias": "mi-proyecto"}]}), encoding="utf-8")
        r7 = run_init(spelled, "--auto")
        probar("la misma raíz escrita con otras barras y otras mayúsculas cuenta como la misma: no se agrega dos veces",
               r7.returncode == 0 and len(read_json(spelled)["proyectos"]) == 1 and "no hacía falta" in r7.stdout,
               (r7.stdout, read_json(spelled)))
    else:
        saltear("raíz con otras mayúsculas: este sistema distingue mayúsculas en las rutas, salteado")

    no_terminal = root / "datos-sin-terminal" / "config.json"
    outside = root / "no-es-repo"
    outside.mkdir()
    before = time.perf_counter()
    r8 = subprocess.run([sys.executable, str(CARPETA / "neuromapa.py"), "init"], cwd=outside, stdin=subprocess.DEVNULL,
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                        env=dict(os.environ, PYTHONIOENCODING="utf-8", **env_for(no_terminal)))
    probar("sin terminal y sin --auto no se cuelga esperando: sigue como --auto (y fuera de un repo no agrega proyectos)",
           r8.returncode == 0 and time.perf_counter() - before < 30 and no_terminal.is_file()
           and not read_json(no_terminal).get("proyectos") and "--auto" in r8.stdout, (r8.returncode, r8.stdout, r8.stderr))

    r9 = run_init(root / "x" / "config.json", "--rarisima")
    probar("una opción que no existe se rechaza con un mensaje y sin escribir nada",
           r9.returncode == 2 and not (root / "x").exists(), (r9.returncode, r9.stderr))

    import donde

    def simulate_cache(code_folder, home):
        saved_env = {k: os.environ.get(k) for k in ("CEREBRO_CONFIG", "CLAUDE_CONFIG_DIR")}
        saved_folder = donde.CODIGO
        try:
            os.environ.pop("CEREBRO_CONFIG", None)
            os.environ["CLAUDE_CONFIG_DIR"] = str(home)
            donde.CODIGO = str(code_folder)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = init_wizard.run(["--auto"], folder=repo)
            return result, output.getvalue(), Path(donde.config()[0])
        finally:
            donde.CODIGO = saved_folder
            for key, value in saved_env.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    fresh_cache = claude_home / "plugins" / "cache" / "mercado" / "neuromapa" / "2.0.0"
    fresh_cache.mkdir(parents=True)
    in_data = claude_home / "plugins" / "data" / "neuromapa-neuromapa" / "config.json"
    result, _, found = simulate_cache(fresh_cache, claude_home)
    probar("corriendo desde plugins/cache, sin CEREBRO_CONFIG ni carpeta de datos, no escribe en la carpeta del plugin "
           "(se borra al actualizar): usa plugins/data/neuromapa-neuromapa y deja el apunte (donde.txt), así que "
           "donde.config() devuelve el archivo que escribió",
           result == 0 and found == in_data and in_data.is_file() and not (fresh_cache / "config.json").exists()
           and (in_data.parent / donde.APUNTE).is_file(), (result, found, in_data))

    other_home = root / "claude-otra"
    used_cache = other_home / "plugins" / "cache" / "mercado" / "neuromapa" / "3.0.0"
    used_cache.mkdir(parents=True)
    (used_cache / "config.json").write_text('{"usuario": "Ana"}', encoding="utf-8")
    result, output, found = simulate_cache(used_cache, other_home)
    probar("si ya existe un config.json en la caché (el que usa el runtime hoy), lo mezcla en vez de redirigir, avisa que "
           "se pierde al actualizar y donde.config() devuelve ese mismo archivo",
           result == 0 and found == used_cache / "config.json" and read_json(found).get("usuario") == "Ana"
           and len(read_json(found)["proyectos"]) == 1 and "se pierde al actualizar" in output,
           (result, found, output[-300:]))

