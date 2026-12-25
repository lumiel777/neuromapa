from humo.base import *


def generar_pagina(t):
    seccion("Página (cerebro.py arma el cerebro inventado)")
    viejo = sys.argv
    sys.argv = ["cerebro.py", "--json", str(t / "cerebro.json"), "--plantilla", str(CARPETA / "plantilla.html")]
    salida = io.StringIO()
    try:
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(salida):
            codigo = nucleo.main()
    except Exception as error:
        codigo = f"{type(error).__name__}: {error}"
    finally:
        sys.argv = viejo
    probar("cerebro.py termina bien", codigo == 0, f"{codigo}\n{salida.getvalue()[-800:]}")
    html = (t / "cerebro.html").read_text(encoding="utf-8") if (t / "cerebro.html").exists() else ""
    probar("sin --salida, la página queda junto al config y lleva los datos, no el marcador",
           "window.CEREBRO = " in html and nucleo.MARCADOR not in html)
    try:
        datos = json.loads((t / "cerebro.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        datos = {"error": str(error)}
    return datos, html


def revisar_cerebro(datos):
    seccion("Cerebro (notas, grupos y conexiones)")
    nombres = sorted(Path(n["ruta"]).name for n in datos.get("nodos", []))
    esperadas = sorted(["MEMORY.md", "perfil-ana.md", "regla-sin-comentarios.md", "arreglo-login.md",
                        "arreglo-login-bis.md", "suelta.md", "CLAUDE.md", "PLAN-DEMO.md"])
    probar("junta las 8 notas inventadas, ni una más", nombres == esperadas, nombres)
    grupos = {g["id"]: g["cantidad"] for g in datos.get("grupos", [])}
    probar("6 en la memoria, 1 CLAUDE.md y 1 plan", grupos == {"memoria": 6, "instrucciones": 1, "cerebro-ideas": 1}, grupos)
    de_proyecto = {g["id"]: g["cantidad"] for g in datos.get("gruposDeProyecto", [])}
    sueltos = [n["id"] for n in datos.get("nodos", []) if n.get("proyecto") not in de_proyecto]
    probar("la página también lleva las notas agrupadas por proyecto: cada nota tiene el suyo, las cuentas cierran y hay un "
           "grupo para las que no son de ninguno",
           len(de_proyecto) > 1 and not sueltos and sum(de_proyecto.values()) == len(datos.get("nodos", []))
           and all(g.get("nombre") and re.fullmatch(r"#[0-9A-Fa-f]{6}", g.get("color") or "")
                   for g in datos.get("gruposDeProyecto", [])), (de_proyecto, sueltos))
    por_id = {n["id"]: Path(n["ruta"]).name for n in datos.get("nodos", [])}
    aristas = {(por_id.get(a["de"]), por_id.get(a["a"]), a["clase"]) for a in datos.get("aristas", [])}
    indice = {a for de, a, clase in aristas if de == "MEMORY.md" and clase == "indice"}
    probar("el índice apunta a sus 4 notas",
           indice == {"perfil-ana.md", "regla-sin-comentarios.md", "arreglo-login.md", "arreglo-login-bis.md"}, indice)
    probar("el enlace [[regla-sin-comentarios]] es una conexión wiki",
           ("arreglo-login.md", "regla-sin-comentarios.md", "wiki") in aristas, sorted(aristas, key=str))
    rotos = json.dumps(datos.get("salud", {}).get("rotos", []), ensure_ascii=False)
    probar("marca el enlace roto [[nota-que-no-existe]]", "nota-que-no-existe" in rotos, rotos)
    tipo_de = {n["id"]: n["tipo"] for n in datos.get("nodos", [])}
    solos = [por_id.get(i) for i in datos.get("salud", {}).get("huerfanos", []) if tipo_de.get(i) in ("indice", "instrucciones")]
    probar("un MEMORY.md o un CLAUDE.md nunca cuenta como nota huérfana (Claude Code los carga solo)", not solos, solos)
    renglon = "los 32 png en `d:\\demo\\diseno\\iconos\\botones\\piezas\\` y `leeme-piezas.md`"
    probar("un nombre repetido se desempata por la carpeta que nombra el mismo renglón",
           nucleo.carpeta_nombrada("d:\\demo\\diseno\\iconos\\botones", renglon)
           and not nucleo.carpeta_nombrada("d:\\demo\\diseno\\fondos\\bosque", renglon)
           and not nucleo.carpeta_nombrada("d:\\demo\\iconos\\botones", renglon.replace("\\iconos\\", "\\otrosiconos\\"))
           and not nucleo.carpeta_nombrada("d:\\demo", renglon))

    class Repetido:
        salientes, fuertes, handoff_por_numero, slugs_mencionables = {}, {}, {}, {}
        avisos, posiciones = [], []

        def recorrer_ruta(self, texto, inicio, nombre):
            return (inicio, {"x", "y"}, None) if nombre == "claude.md" else None

        def mismo_lugar(self, origen, candidatos):
            return []

        def desempatar(self, *args):
            return None

        def agregar(self, *args):
            pass

        def ambiguo(self, de, mencion, candidatos, posicion=None):
            self.avisos.append(mencion)
            self.posiciones.append(posicion)

    repetido = Repetido()
    nucleo.Cerebro.analizar_menciones(repetido, "m1", ["Leé el CLAUDE.md antes. Un CLAUDE.md o cada `CLAUDE.md` sirve; "
                                                       "your CLAUDE.md; los CLAUDE.md; va a CLAUDE.md; pilos CLAUDE.md."])
    probar("un nombre repetido dicho en general («un CLAUDE.md», «cada CLAUDE.md», «your CLAUDE.md») no es una mención "
           "ambigua; «el CLAUDE.md» o «a CLAUDE.md» sí (antes marcaba «un CLAUDE.md o un MEMORY.md» y no tenía arreglo)",
           repetido.avisos == ["CLAUDE.md", "CLAUDE.md", "CLAUDE.md"], repetido.avisos)
    repetido.avisos, repetido.posiciones = [], []
    cuerpo = "# A\n\nUn CLAUDE.md sirve.\nLeé el CLAUDE.md.\n"
    nucleo.Cerebro.analizar_menciones(repetido, "a", [cuerpo, "el CLAUDE.md"])
    en_su_renglon = types.SimpleNamespace(
        ambiguos=[{"de": "a", "mencion": "CLAUDE.md", "candidatos": ["x", "y"], "posicion": repetido.posiciones[0]}],
        por_id={"a": {"id": "a", "ruta": "/notas/a.md", "_cuerpo": cuerpo}, "x": {"ruta": "/x/CLAUDE.md"},
                "y": {"ruta": "/y/CLAUDE.md"}})
    probar("--salud marca la mención ambigua en su renglón, no en el primero donde aparece el nombre (antes, si el nombre "
           "salía antes dicho en general o dentro de una ruta de afuera, apuntaba a ese renglón, que estaba bien)",
           repetido.posiciones == [cuerpo.index("el CLAUDE") + 3, None]
           and [h["linea"] for h in medico.regla_ambiguas(en_su_renglon)] == [4], repetido.posiciones)
    cabeza = "---\nname: a\ndescription: \"ver D:\\\\x\\\\CLAUDE.md y el CLAUDE.md\"\n---\n"
    cuerpo_b = "# A\n\nCada CLAUDE.md sirve.\nLeé el CLAUDE.md.\n"
    en_la_descripcion = types.SimpleNamespace(
        ambiguos=[{"de": "a", "mencion": "CLAUDE.md", "candidatos": ["x", "y"]}],
        por_id={"a": {"id": "a", "ruta": "/notas/a.md", "_cuerpo": cuerpo_b, "_cabeza": cabeza,
                      "_desfase": cabeza.count("\n")}, "x": {"ruta": "/x/CLAUDE.md"}, "y": {"ruta": "/y/CLAUDE.md"}})
    probar("una mención ambigua en la descripción de la nota sale en el renglón de la descripción, no en el primero "
           "del cuerpo que nombra lo mismo, y salta la ruta completa de ese renglón (antes mandaba a corregir un renglón "
           "que estaba bien)",
           [h["linea"] for h in medico.regla_ambiguas(en_la_descripcion)] == [3],
           [h["linea"] for h in medico.regla_ambiguas(en_la_descripcion)])
    probar("la página recibe del config el usuario, los proyectos y el lóbulo de cada grupo",
           datos.get("usuario") == "Ana" and [p["alias"] for p in datos.get("proyectos", [])] == ["demo"]
           and {g["id"]: g.get("lobulo") for g in datos.get("grupos", [])}.get("memoria") == "temporal",
           {k: datos.get(k) for k in ("usuario", "proyectos")})


MUESTRA_CS = """using System;
namespace Juego.Servidor
{
    [Serializable]
    public partial class Tienda : Base, IVende
    {
        private readonly List<uint> precios = new List<uint>() { 1, 2, 3 };
        public int Vida { get; set; }
        public string Nombre => nombre;
        public int Doble(int x) => x * 2;
        public Tienda(int a) : base(a)
        {
            var texto = "una { llave } suelta";
            var ruta = @"C:\\{carpeta}";
            // un comentario con }
            Task.Run(() => { Vender(1); });
            var p = new Punto { X = 1 };
        }
#if VIEJO
        void Vender(int id, bool viejo) {
#else
        void Vender(int id)
        {
#endif
            if (id > 0) { return; }
        }
        public static Tienda operator +(Tienda a, Tienda b) { return a; }
        private class Interna
        {
            async Task<int> Contar<T>(T x) where T : class
            {
                return 1;
            }
        }
    }
    public record Pedido(int Id);
}
"""
MUESTRA_CPP = """#include <vector>
#if 0
void Apagada() {
#endif
namespace motor {
class Ventana : public Base {
public:
    Ventana(int a) : ancho{a}, alto(2) { Abrir(); }
    void Abrir() const { auto f = [](int x) { return x; }; }
    ~Ventana() {}
private:
    int ancho, alto;
};
template <typename T>
T Mayor(T a, T b) { return a > b ? a : b; }
}
void motor::Ventana::Cerrar(int codigo)
{
    const char* r = R"(un { raro })";
    __try { Cerrar(1); }
    __except (EXCEPTION_EXECUTE_HANDLER) { }
}
extern "C" void Initialize()
{
}
int main(int argc,
         char** argv)
{
    return 0;
}
"""


def revisar_resumen_y_deducidas(html):
    seccion("La vista Resumen y las conexiones deducidas")
    clases = {c: re.search(c + r": \{[^}]*guion: (null|\[[^\]]*\])", html) for c in ("wiki", "enlace", "indice", "mencion", "carpeta")}
    guiones = {c: m.group(1) if m else None for c, m in clases.items()}
    probar("lo que Neuromapa deduce del texto (Mención, Carpeta) va punteado y lo escrito (Enlace [[…]], Enlace, Índice) "
           "va lleno", guiones["wiki"] == guiones["enlace"] == guiones["indice"] == "null"
           and guiones["mencion"] not in (None, "null") and guiones["carpeta"] not in (None, "null"), guiones)
    probar("la página trae la vista Resumen (un círculo por grupo con las conexiones entre ellos) con su botón y su lugar",
           'data-vista="resumen"' in html and 'id="resumen"' in html and "function renderResumen" in html
           and "function abrirGrupoDelResumen" in html)


def revisar_mapa(t):
    seccion("Mapa de código (--mapa)")
    for archivo, esperados in (("muestra.js", {"sumar", "restar", "Caja"}), ("muestra.py", {"uno", "Dos"})):
        armado = mapa.armar(t / archivo)
        nombres = {b.nombre for b in armado[1]} if armado else set()
        probar(f'{archivo}: encuentra {", ".join(sorted(esperados))}', esperados <= nombres, nombres)
    (t / "Muestra.cs").write_text(MUESTRA_CS, encoding="utf-8")
    (t / "muestra.cpp").write_text(MUESTRA_CPP, encoding="utf-8")
    vistos = {}
    for archivo in ("Muestra.cs", "muestra.cpp"):
        armado = mapa.armar(t / archivo)
        vistos[archivo] = sorted((b.inicio, b.fin, b.tipo, b.nombre, b.padre.nombre if b.padre else "")
                                 for b in armado[1]) if armado else None
    esperado_cs = [(5, 35, "clase", "Tienda", ""), (8, 8, "propiedad", "Vida", "Tienda"),
                   (9, 9, "propiedad", "Nombre", "Tienda"), (10, 10, "metodo", "Doble", "Tienda"),
                   (11, 18, "metodo", "Tienda", "Tienda"), (20, 26, "metodo", "Vender", "Tienda"),
                   (27, 27, "metodo", "operator+", "Tienda"), (28, 34, "clase", "Interna", "Tienda"),
                   (30, 33, "metodo", "Contar", "Interna")]
    esperado_cpp = [(6, 13, "clase", "Ventana", ""), (8, 8, "metodo", "Ventana", "Ventana"),
                    (9, 9, "metodo", "Abrir", "Ventana"), (10, 10, "metodo", "~Ventana", "Ventana"),
                    (15, 15, "funcion", "Mayor", ""), (17, 22, "metodo", "motor::Ventana::Cerrar", ""),
                    (23, 25, "funcion", "Initialize", ""), (26, 30, "funcion", "main", "")]
    probar("C#: clases, métodos, constructor con base, propiedades, miembros «=>», operadores, clases adentro y genéricos; "
           "ni las llaves de textos y comentarios, ni lambdas, inicializadores o ifs cuentan, y de un #if/#else queda la "
           "primera rama", vistos["Muestra.cs"] == esperado_cs, vistos["Muestra.cs"])
    probar("C++: clases, constructor con lista de inicialización con llaves, destructor, plantillas, Clase::Metodo fuera de "
           "la clase, extern \"C\" y firmas en varios renglones; #if 0, textos crudos, lambdas y __except no cuentan",
           vistos["muestra.cpp"] == esperado_cpp, vistos["muestra.cpp"])
    from humo.muestras_codigo import ESPERADOS, MUESTRAS
    distintos = {}
    for archivo, texto in MUESTRAS.items():
        (t / archivo).write_text(texto, encoding="utf-8")
        armado = mapa.armar(t / archivo)
        visto = sorted((b.inicio, b.fin, b.tipo, b.nombre, b.padre.nombre if b.padre else "")
                       for b in armado[1]) if armado else None
        if visto != ESPERADOS[archivo]:
            distintos[archivo] = visto
    probar("Java, TypeScript (con JSX, tipos y expresiones regulares), Kotlin, Go, Rust y PHP: clases, métodos y funciones "
           "con su dueño y su renglón de inicio y fin; las llaves de textos, plantillas, heredoc, tipos, lambdas y "
           "callbacks no cuentan", not distintos and len(MUESTRAS) == 6, distintos)


def buscar_chrome():
    for nombre in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    for ruta in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                 "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if os.path.isfile(ruta):
            return ruta
    return None


def abrir_en_chrome(chrome, pagina, extra=""):
    perfil = tempfile.mkdtemp(prefix="cerebro-humo-chrome-")
    try:
        r = subprocess.run([chrome, "--headless=new", "--disable-gpu", f"--user-data-dir={perfil}", "--no-first-run",
                            "--no-default-browser-check", "--use-mock-keychain", "--password-store=basic",
                            "--virtual-time-budget=6000", "--dump-dom", pagina.as_uri() + extra], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=180)
        if "<body" in r.stdout:
            return r.stdout
        motivo = f"Chrome salió con {r.returncode} sin la página: {r.stderr[-200:]}"
    except subprocess.TimeoutExpired as error:
        motivo = f"Chrome no terminó en {error.timeout:g} s"
    except (OSError, subprocess.SubprocessError) as error:
        motivo = f"no pude abrir Chrome: {str(error)[:200]}"
    finally:
        shutil.rmtree(perfil, ignore_errors=True)
    limpio = re.sub(r'["<>]', "'", motivo)
    return f"<html data-errores=\"{limpio}\"></html>"


def revisar_pagina_abierta(t, datos, html):
    seccion("La página abierta (escapes, arranque y modo anónimo en Chrome sin ventana)")
    peligroso = {"titulo": "nota con </script><img src=x onerror=alert(1)> adentro, <!-- y <script>"}
    js = nucleo.a_javascript(peligroso)
    probar("los datos que van adentro de la página no pueden cerrar el <script> (una nota con </script> la cortaba)",
           "</" not in js and "<script" not in js.lower() and "<!--" not in js and json.loads(js) == peligroso, js)
    chrome = buscar_chrome()
    if not html or chrome is None:
        saltear("sin Chrome (o sin página), salteado: no se abrió la página en un navegador")
        return
    atrapa = ("<script>addEventListener('error', e => { const r = document.documentElement; "
              "r.dataset.errores = (r.dataset.errores || '') + (e.message || 'error') + ' | '; });</script>\n")
    pagina = t / "pagina-abierta.html"
    pagina.write_text(html.replace("<script>", atrapa + "<script>", 1), encoding="utf-8", newline="\n")
    plantilla = plantilla_entera(CARPETA / "plantilla.html")
    nombres = [g.get("nombre") for g in datos.get("grupos", []) if g.get("nombre") and g.get("nombre") not in plantilla]

    def visible(dom):
        return re.sub(r"<(script|style)\b.*?</\1>", "", dom, flags=re.S)

    normal = abrir_en_chrome(chrome, pagina)
    anonima = abrir_en_chrome(chrome, pagina, "?anonimo")
    errores = [m for dom in (normal, anonima) for m in re.findall(r'data-errores="([^"]*)"', dom)]
    colgado = next((m for m in errores if m.startswith("Chrome no terminó")), None)
    if colgado and os.environ.get("CI"):
        saltear(f"en esta máquina de pruebas, {colgado}: salteado abrir la página en un navegador (en Linux y en una PC "
                "común abre en segundos)")
        return
    probar("la página arranca en un navegador sin ningún error de JavaScript (node --check solo mira la escritura)",
           "<body" in normal and not errores, errores or normal[:200])
    a_la_vista = [n for n in nombres if n in visible(normal)]
    en_anonimo = [n for n in nombres if n in visible(anonima)]
    probar("en modo anónimo la página no muestra los nombres reales de los grupos (en el modo normal sí se ven)",
           bool(a_la_vista) and not en_anonimo, (a_la_vista, en_anonimo))
    de_proyecto = [g.get("nombre") for g in datos.get("gruposDeProyecto", []) if g.get("nombre")]
    por_proyecto = abrir_en_chrome(chrome, pagina, "?color=proyectos")

    def puesto(dom):
        return re.findall(r'<button[^>]*data-color="(\w+)"[^>]*aria-pressed="true"', dom)

    def a_la_vista_en(dom):
        m = re.search(r'id="filtro-proyectos"[^>]*>(.*?)</section>', dom, flags=re.S)
        return m.group(1) if m else ""

    import html as html_modulo

    def rotulos(dom):
        return [html_modulo.unescape(r) for r in re.findall(r'<span class="filtro-nombre">([^<]*)</span>', a_la_vista_en(dom))]

    probar("la página lista los proyectos para prenderlos y apagarlos, arranca coloreada por grupos y con ?color=proyectos "
           "por proyecto, sin errores; en modo anónimo los proyectos también salen con nombres genéricos",
           len(de_proyecto) > 1 and all(n in a_la_vista_en(normal) for n in de_proyecto) and puesto(normal) == ["grupos"]
           and puesto(por_proyecto) == ["proyectos"] and not re.findall(r'data-errores="([^"]*)"', por_proyecto)
           and len(rotulos(anonima)) == len(de_proyecto) and all(re.fullmatch(r"Proyecto [A-Z]", r) for r in rotulos(anonima))
           and sorted(rotulos(normal)) == sorted(de_proyecto),
           (de_proyecto, puesto(normal), puesto(por_proyecto), rotulos(normal), rotulos(anonima)))
    ids = [n["id"] for n in datos.get("nodos", []) if n.get("id") is not None][:2]
    ahora = time.time()
    con_tablero = dict(datos, aprender=True, aprendido={"semana": {"pistas": 12, "utiles": 5, "seguidas": 7, "notas": 30}},
                       arreglados=[{"t": ahora - 60, "id": ids[0], "tipo": "huerfana"},
                                   {"t": ahora - 120, "id": ids[1], "tipo": "medico-rutaVieja"},
                                   {"t": ahora, "id": "no-existe", "tipo": "roto"}])
    tablero = t / "pagina-tablero.html"
    with contextlib.redirect_stdout(io.StringIO()):
        nucleo.escribir_pagina(con_tablero, CARPETA / "plantilla.html", tablero)
    tablero.write_text(tablero.read_text(encoding="utf-8").replace("<script>", atrapa + "<script>", 1), encoding="utf-8",
                       newline="\n")
    dom = abrir_en_chrome(chrome, tablero)

    def bloque_ahorro(dom):
        m = re.search(r'(<section[^>]*id="bloque-ahorro"[^>]*>)(.*?)</section>', dom, flags=re.S)
        return (m.group(1), html_modulo.unescape(m.group(2))) if m else ("", "")

    cabeza, cuerpo = bloque_ahorro(dom)
    cifras = re.findall(r'class="salud-num">([\d.]+)<', cuerpo)
    probar("el tablero «Lo que hizo por vos» muestra las pistas, las que sirvieron, las notas leídas y los problemas "
           "arreglados de notas que siguen en el mapa, con el nombre del problema; sin datos no aparece",
           cabeza and "hidden" not in cabeza and cifras == ["12", "5", "7", "2"] and "Huérfana" in cuerpo
           and "Ruta que ya no existe" in cuerpo and not re.findall(r'data-errores="([^"]*)"', dom)
           and "hidden" in bloque_ahorro(normal)[0],
           (cabeza, cifras, cuerpo[:300], re.findall(r'data-errores="([^"]*)"', dom), bloque_ahorro(normal)[0]))


def revisar_js(t, html):
    seccion("JavaScript de la página (node --check)")
    if shutil.which("node") is None:
        saltear("sin node en el PATH, salteado")
        return
    bloques = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)
    carpeta = t / "js"
    carpeta.mkdir(exist_ok=True)
    fallas = []
    for i, codigo in enumerate(bloques, 1):
        ruta = carpeta / f"bloque{i}.js"
        ruta.write_text(codigo, encoding="utf-8", newline="\n")
        r = subprocess.run(["node", "--check", str(ruta)], capture_output=True, text=True, timeout=120)
        if r.returncode:
            fallas.append(f"{ruta.name}: {r.stderr[:300]}")
    probar(f"{len(bloques)} bloques <script>, con los datos adentro, pasan node --check", bloques and not fallas, fallas)
    lineas = [m.group(0) for m in re.finditer(r"(?m)^\s*const (?:ESCAPES|esc) = .*$", html)][:2]
    escapar = carpeta / "esc.js"
    escapar.write_text("\n".join(lineas) + "\nconsole.log(esc('<img src=x onerror=\"a\"> & \\'b\\''));\n", encoding="utf-8",
                       newline="\n")
    r = subprocess.run(["node", str(escapar)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    probar("la página escapa el HTML de títulos y textos (una nota con <img onerror> no entra como HTML)",
           r.stdout.strip() == "&lt;img src=x onerror=&quot;a&quot;&gt; &amp; &#39;b&#39;", (r.stdout, r.stderr[:200]))
    pedazo = re.search(r"const aprende = .*?(?=\n\s*function unir\()", html, re.S)
    eventos = [{"s": "aaaa1111", "a": "agente1", "k": "leer", "f": "a/uno.md", "t": 1000},
               {"s": "aaaa1111", "a": "agente1", "k": "leer", "f": "a/dos.md", "t": 1005},
               {"s": "aaaa1111", "a": "agente1", "k": "editar", "f": "a/tres.py", "t": 1010},
               {"s": "bbbb2222", "k": "editar", "f": "b/tres.py", "t": 1020},
               {"s": "cccc3333", "k": "leer", "f": "c/cuatro.md", "t": 1020 + 3600}]
    prueba = carpeta / "aprende.js"
    prueba.write_text("const DATOS = {}; const uniones = [];\n"
                      "function rutasLeidas(ev) { return ev.fs || []; }\n"
                      "function clave(r) { return String(r).toLowerCase(); }\n"
                      "function unir(r, otras) { uniones.push([r, otras.length]); }\n"
                      + (pedazo.group(0) if pedazo else "") + "\n"
                      + f"const eventos = {json.dumps(eventos)};\n"
                      "eventos.slice(0, -1).forEach(aprenderDe); const antes = aprende.ventanas.size;\n"
                      "aprenderDe(eventos[eventos.length - 1]);\n"
                      "console.log(JSON.stringify({antes, despues: aprende.ventanas.size, uniones}));\n",
                      encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(prueba)], capture_output=True, text=True, timeout=120)
    try:
        salida = json.loads(r.stdout)
    except ValueError:
        salida = r.stdout + r.stderr[:300]
    probar("en vivo, la página une cada archivo con los anteriores del mismo pedido (de un agente, nota con nota no), y "
           "borra las ventanas de los chats y agentes que llevan más de 30 minutos quietos",
           salida == {"antes": 2, "despues": 1, "uniones": [["a/tres.py", 2]]}, salida)
    pedazo = re.search(r"const CAMPOS_TEXTO = .*?\n    function eventoSano\(ev\) \{.*?\n    \}\n", html, re.S)
    prueba = carpeta / "evento_sano.js"
    prueba.write_text((pedazo.group(0) if pedazo else "") + "\n"
                      "const raro = eventoSano({ t: 'x', s: 5, e: {}, p: { a: 1 }, f: 'a/uno.md', fs: [1, 'a/dos.md', null], "
                      "fc: 'x', m: 'zz', r: [1, 10, 10], x: [1, 'b'], n: 'mucho', id: 7 });\n"
                      "const ahora = Date.now() / 1000;\n"
                      "console.log(JSON.stringify({ t: Math.abs(raro.t - ahora) < 5, resto: Object.keys(raro).filter(k => k !== 't')"
                      ".sort().map(k => [k, raro[k]]), nulo: eventoSano(null), lista: eventoSano([1, 2]) }));\n",
                      encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(prueba)], capture_output=True, text=True, timeout=120)
    try:
        salida = json.loads(r.stdout)
    except ValueError:
        salida = r.stdout + r.stderr[:300]
    probar("en vivo, un evento con campos de otro tipo (sesión numérica, rutas que no son texto, cifras rotas) llega "
           "limpio a la página y no traba el panel ni «Repetir el día»",
           salida == {"t": True, "resto": [["f", "a/uno.md"], ["fs", ["a/dos.md"]], ["r", [1, 10, 10]]], "nulo": None,
                      "lista": None}, salida)
    probar("en modo anónimo se ocultan «Salud», «Lo que aprendió» y «Lo que hizo por vos», que muestran los nombres "
           "reales de las notas",
           "body.anonimo #bloque-salud, body.anonimo #bloque-aprendido, body.anonimo #bloque-ahorro" in html)
    motivos = re.search(r"const MOTIVO_PISTA = \{.*?\n    \};\n", html, re.S)
    funciones = re.search(r"    function pistaDe\(ev\) \{.*?(?=\n    const opcionConsulta)", html, re.S)
    sano = re.search(r"const CAMPOS_TEXTO = .*?\n    function eventoSano\(ev\) \{.*?\n    \}\n", html, re.S)
    prueba = carpeta / "pista.js"
    prueba.write_text("const COLOR = { consulta: '#e879f9' }; const presenta = { anonimo: false }; const vivo = {};\n"
                      "const hace = t => 'hace un rato'; const clave = r => r; const tituloVisto = n => n.titulo;\n"
                      "const a = { titulo: 'Nota A', texto: '# Título\\n\\n## Estado (4/10)\\nuno\\ndos\\n## Otra\\ntres\\ncuatro\\n',"
                      " desfase: 4 };\n"
                      "const indice = { titulo: 'MEMORY' };\n"
                      "const porRuta = new Map([['m/a.md', a], ['m/MEMORY.md', indice]]);\n"
                      + "".join(m.group(0) + "\n" for m in (motivos, funciones, sano) if m)
                      + "const ev = { e: 'aviso', t: 1, fs: ['m/a.md', 'm/x.py', 'm/MEMORY.md'],\n"
                      "             fp: [['p', 8, 9, ''], ['p', 0, 0, ''], ['i', 2, 3, 'm/MEMORY.md']] };\n"
                      "const lista = pistaDe(ev);\n"
                      "recordarPista(ev);\n"
                      "const normal = razonPista(lista[0], true);\n"
                      "presenta.anonimo = true; const anonima = razonPista(lista[0], true); presenta.anonimo = false;\n"
                      "const corrido = { e: 'aviso', t: 2, fs: ['m/a.md'], fp: [['p', 1, 2, ''], ['a', 1, 2, '']] };\n"
                      "console.log(JSON.stringify({ cuantas: lista.length, normal, anonima, indice: razonPista(lista[1], false),\n"
                      "  resumen: resumenPista(ev), panel: vivo.porQuePista(a), sinMotivo: resumenPista(corrido),\n"
                      "  sano: 'fp' in eventoSano({ t: 1, fp: [['p', 1, 2, '']] }), roto: 'fp' in eventoSano({ t: 1, fp: [['p', 'x', 2, '']] }) }));\n",
                      encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(prueba)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        salida = json.loads(r.stdout)
    except ValueError:
        salida = r.stdout + r.stderr[:300]
    probar("la página dice por qué eligió la pista cada nota (por tus palabras con el tramo y su sección, la nombra un "
           "índice, aprendida), alineado con sus rutas; en modo anónimo sin la sección; y lo recuerda para el panel",
           salida == {"cuantas": 2, "normal": "por tus palabras (renglones 8-9, «Estado (4/10)»)",
                      "anonima": "por tus palabras (renglones 8-9)", "indice": "la nombra MEMORY",
                      "resumen": "1 por palabras · 1 por índice",
                      "panel": "La pista la eligió hace un rato: por tus palabras (renglones 8-9, «Estado (4/10)»).",
                      "sinMotivo": "", "sano": True, "roto": False}, salida)
    clases = re.search(r"const ORDEN_CLASES = \[(.*?)\];", html)
    clases = set(re.findall(r"'(\w+)'", clases.group(1))) if clases else set()
    sin_pulso = {}
    for tabla in ("PRIORIDAD", "BASE_MS", "PESO_RAFAGA"):
        cuerpo = re.search(rf"const {tabla} = \{{(.*?)\}};", html)
        sin_pulso[tabla] = sorted(clases - set(re.findall(r"(\w+):", cuerpo.group(1) if cuerpo else "")))
    probar("cada clase de conexión tiene su orden, duración y peso de pulso (sin duración, un pulso por un camino "
           "aprendido no terminaba nunca y la página no volvía a quedarse quieta)",
           len(clases) >= 12 and not any(sin_pulso.values()), sin_pulso)
    fundir = re.search(r"  const nivelUso = .*?\n  const usoDe = .*?;\n", html, re.S)
    prueba = carpeta / "mielina.js"
    prueba.write_text("const estado = { clasesOn: new Set(['mencion', 'wiki', 'aprendida']) };\n"
                      + (fundir.group(0) if fundir else "") + "\n"
                      "const nodo = () => ({ salientes: [], entrantes: [] });\n"
                      "const a = nodo(), b = nodo(), c = nodo();\n"
                      "const unir = (de, al, clase, peso) => { const l = { source: de, target: al, clase, _visible: true,\n"
                      "  datos: peso === undefined ? null : { peso } }; de.salientes.push(l); al.entrantes.push(l); return l; };\n"
                      "const m = unir(a, b, 'mencion'), ap = unir(b, a, 'aprendida', 0.45), sola = unir(a, c, 'aprendida', 0.2),\n"
                      "  w = unir(b, c, 'wiki');\n"
                      "fundirAprendidas([m, ap, sola, w]);\n"
                      "const r = { m: m._mielina, w: w._mielina, sobre: ap._sobre && ap._sobre.length === 1 && ap._sobre[0] === m,\n"
                      "  sola: sola._sobre, tapada: tapada(ap), libre: tapada(sola), usoM: usoDe(m), usoSola: usoDe(sola),\n"
                      "  niveles: [0, 0.2, 0.35, 0.45, 0.6, 0.9].map(nivelUso) };\n"
                      "m._visible = false; r.sinDebajo = tapada(ap);\n"
                      "estado.clasesOn.delete('aprendida'); r.apagada = usoDe(m);\n"
                      "console.log(JSON.stringify(r));\n", encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(prueba)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        salida = json.loads(r.stdout)
    except ValueError:
        salida = r.stdout + r.stderr[:300]
    probar("un camino aprendido entre notas que ya estaban conectadas engrosa esa conexión en vez de dibujar otra (y "
           "vuelve a verse punteado si la de abajo se oculta); con «Aprendida» apagada no engrosa nada",
           salida == {"m": 0.45, "w": 0, "sobre": True, "sola": None, "tapada": True, "libre": False, "usoM": 0.45,
                      "usoSola": 0.2, "niveles": [0, 1, 2, 2, 3, 3], "sinDebajo": False, "apagada": 0}, salida)
    caminos = re.search(r"  const llaveCamino = .*?\n    return \{ nacen: nacen\.length, suben: suben\.length, "
                        r"seVan: seVan\.length \};\n  \}\n", html, re.S)
    prueba = carpeta / "caminos.js"
    prueba.write_text("const estado = { clasesOn: new Set(['wiki', 'aprendida']) };\n"
                      "const anim = { efectos: [] }; const colores = { acento: '#a' }; const colorDe = n => '#n';\n"
                      "let dibujos = 0;\n"
                      "const gestoPosible = () => true, introCorriendo = () => false, programarCuadro = () => {};\n"
                      "const pedirDibujo = () => { dibujos++; }, recalcularAristasBusqueda = () => {}, actualizarContador = () => {};\n"
                      "const recalcularVisibles = () => aristas.forEach(l => { l._visible = true; });\n"
                      "const $ = () => null; const document = { querySelectorAll: () => [] };\n"
                      "const nodo = id => ({ id, salientes: [], entrantes: [] });\n"
                      "const A = nodo('a'), B = nodo('b'), C = nodo('c'), D = nodo('d');\n"
                      "const porId = new Map([A, B, C, D].map(n => [n.id, n]));\n"
                      "const aristas = [];\n"
                      "const unir = (x, y, clase, peso) => { const l = { source: x, target: y, clase, texto: '', _visible: true,\n"
                      "  datos: peso === undefined ? null : { peso } }; aristas.push(l); x.salientes.push(l); y.entrantes.push(l); return l; };\n"
                      + (fundir.group(0) if fundir else "") + (caminos.group(0) if caminos else "") + "\n"
                      "const w = unir(A, B, 'wiki'), ab = unir(A, B, 'aprendida', 0.3), cd = unir(C, D, 'aprendida', 0.25),\n"
                      "  ac = unir(A, C, 'aprendida', 0.3);\n"
                      "fundirAprendidas(aristas);\n"
                      "const r0 = actualizarCaminos([['a', 'b', 0.3], ['c', 'd', 0.25], ['a', 'c', 0.3], ['c', 'b', 0.3]]);\n"
                      "const e0 = anim.efectos.length;\n"
                      "const r1 = actualizarCaminos([['b', 'a', 0.45], ['a', 'c', 0.5], ['c', 'b', 0.3], ['b', 'd', 0.3], ['x', 'a', 1],\n"
                      "  ['b', 'd', 'nada']]);\n"
                      "const bd = aristas.find(l => l.source === B && l.target === D);\n"
                      "console.log(JSON.stringify({ r0, e0, r1, efectos: anim.efectos.map(e => e.tipo).sort(), bd: bd && bd.datos.peso,\n"
                      "  aprendidas: aristas.filter(l => l.clase === 'aprendida').length, cdFuera: !C.salientes.includes(cd) && !D.entrantes.includes(cd),\n"
                      "  mielina: w._mielina, texto: ab.texto, potenciaSobre: anim.efectos.some(e => e.tipo === 'potencia' && e.l === w),\n"
                      "  nada: actualizarCaminos(null), igual: actualizarCaminos(aristas.filter(l => l.clase === 'aprendida')\n"
                      "    .map(l => [l.source.id, l.target.id, l.datos.peso])), dibujos }));\n", encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(prueba)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        salida = json.loads(r.stdout)
    except ValueError:
        salida = r.stdout + r.stderr[:300]
    probar("en vivo, cuando cambia lo aprendido la página pone al día los caminos sin recargar: nacen los nuevos, se "
           "engrosan los que suben de nivel (sobre la conexión de abajo si ya había) y se apagan los olvidados; la primera "
           "vez solo se pone al día, sin animar, y lo que llega roto se ignora",
           "actualizarCaminos(DATOS.aprendido.caminos)" in html
           and salida == {"r0": {"nacen": 1, "suben": 0, "seVan": 0}, "e0": 0, "r1": {"nacen": 1, "suben": 2, "seVan": 1},
                          "efectos": ["apaga", "brote", "potencia", "potencia"], "bd": 0.3, "aprendidas": 4, "cdFuera": True,
                          "mielina": 0.45, "texto": "se usan juntas en el trabajo (fuerza 0,45)", "potenciaSobre": True,
                          "nada": None, "igual": {"nacen": 0, "suben": 0, "seVan": 0}, "dibujos": 2}, salida)
    rio = re.search(r"    const RIO_VENTANA = .*?\n      return \{ t0, vistos, carriles \};\n    \}\n", html, re.S)
    prueba = carpeta / "rio.js"
    prueba.write_text("const $ = () => null;\n" + (rio.group(0) if rio else "") + "\n"
                      "const ahora = Date.now() / 1000;\n"
                      "const ev = (s, dt, extra) => Object.assign({ s, t: ahora + dt, e: 'post', k: 'leer' }, extra || {});\n"
                      "[ev('a', -2000), ev('afuera', -640), ev('a', -30, { e: 'pre' }), ev('a', -30, { repite: true }),\n"
                      " { t: ahora, e: 'post' }, ev('c1', -500), ev('c1', -490), ev('c2', -400), ev('c3', -300), ev('c4', -200),\n"
                      " ev('c5', -100), ev('c6', -50), ev('c3', -20)].forEach(x => anotarRio(x, false));\n"
                      "const r = carrilesRio(rio.eventos, ahora);\n"
                      "const before = rio.eventos.length;\n"
                      "rio.eventos.slice().forEach(x => anotarRio(Object.assign({}, x), false));\n"
                      "const repeated = rio.eventos.length - before;\n"
                      "anotarRio(ev('c7', -60), false);\n"
                      "const inOrder = rio.eventos.every((x, i) => !i || rio.eventos[i - 1].t <= x.t);\n"
                      "rio.eventos.splice(rio.eventos.findIndex(x => x.s === 'c7'), 1);\n"
                      "console.log(JSON.stringify({ repeated, inOrder, guardados: rio.eventos.length, vistos: r.vistos.length, carriles: r.carriles,\n"
                      "  vacio: carrilesRio([], ahora).carriles }));\n", encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(prueba)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        salida = json.loads(r.stdout)
    except ValueError:
        salida = r.stdout + r.stderr[:300]
    probar("el río del tiempo muestra los últimos 10 minutos: un carril por chat (los 5 que se movieron más recién, en el "
           "orden en que aparecieron), sin lo que empieza (pre), sin la repetición del día y sin lo que no tiene chat; "
           "lo escucha en vivo y al abrir, y se esconde en pantallas chicas y en el modo cine",
           salida == {"repeated": 0, "inOrder": True, "guardados": 9, "vistos": 8, "carriles": ["c2", "c3", "c4", "c5", "c6"],
                      "vacio": []}
           and "anotarRio(ev, true)" in html and "lista.forEach(ev => anotarRio(ev, false))" in html
           and ".contador, .eeg, .rio { display: none; }" in html and "body.cine .rio" in html, salida)
    tipos = set(re.findall(r"tipo: '(\w+)'", html))
    inicio = html.find("  const DIBUJO_EFECTO = {")
    dibujos = set(re.findall(r"DIBUJO_EFECTO\.(\w+) = ", html))
    dibujos |= set(re.findall(r"(?m)^    (\w+)\(e, p", html[inicio:html.find("\n  };\n", inicio)])) if inicio >= 0 else set()
    probar("cada animación que lanza la página tiene con qué dibujarse (si no, el cuadro entero se corta con un error)",
           len(tipos) >= 15 and tipos <= dibujos, sorted(tipos - dibujos))
    pedazo = re.search(r"(?m)^  function textoDelLobulo\(l\) \{.*?\n  \}\n", html, re.S)
    prueba = carpeta / "lobulos.js"
    prueba.write_text((pedazo.group(0) if pedazo else "") + "\n"
                      "const l = nombre => ({ anatomico: 'Frontal', nombre });\n"
                      "console.log(JSON.stringify(['Frontal · Ideas y planes', 'Frontal', 'Mis ideas']"
                      ".map(n => textoDelLobulo(l(n)))));\n", encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(prueba)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        salida = json.loads(r.stdout)
    except ValueError:
        salida = r.stdout + r.stderr[:300]
    probar("cada zona del dibujo lleva un solo nombre, el del lóbulo («FRONTAL»), y debajo sus grupos; lo que dice el "
           "config.json de ese lóbulo va en la ayuda, venga con «Frontal · …» adelante o no (antes salían dos nombres "
           "distintos encimados)",
           salida == ["Ideas y planes", "", "Mis ideas"] and "l.anatomico = l.nombre;" in html
           and "const texto = l.anatomico.toUpperCase();" in html
           and "item(punto(g ? g.color : 'var(--texto-3)'), l.anatomico, publico('texto', l, textoDelLobulo(l)), '')" in html,
           salida)
    check_page_fixes(carpeta, html)


def run_node(folder, name, code):
    script = folder / name
    script.write_text(code, encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(script)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return r.stdout + r.stderr[:300]


def piece(html, pattern):
    found = re.search(pattern, html, re.S | re.M)
    return found.group(0) if found else ""


def check_page_fixes(folder, html):
    normalizer = piece(html, r"^  const normalizar = .*?$")
    mapped = piece(html, r"^  function normalizarConMapa\(s\) \{.*?^  \}\n")
    offsets = piece(html, r"^  const foldedWidths = .*?^  function sourceIndex\(text, target\) \{.*?^  \}\n")
    out = run_node(folder, "offsets.js", normalizer + "\n" + mapped + offsets
                   + "const texts = ['Riego ÁÉÍ ñandú\\\\x', 'ﬁn ½ Ⅸ İstanbul ΟΔΟΣ 🙂 cafe\\u0301 fin', '한글 ｗｉｄｅ ™ x', ''];\n"
                   "let bad = [];\n"
                   "for (const s of texts) {\n"
                   "  const { out, mapa } = normalizarConMapa(s);\n"
                   "  if (out.length !== normalizar(s).length) bad.push(['largo', s]);\n"
                   "  for (let k = 0; k <= out.length; k++) if (sourceIndex(s, k) !== (k < mapa.length ? mapa[k] : s.length)) bad.push([s, k]);\n"
                   "}\n"
                   "console.log(JSON.stringify(bad));\n")
    probar("el pedacito de texto bajo cada resultado sale de la nota ya normalizada y cae en el mismo lugar que antes, "
           "también con acentos, ligaduras y emojis", out == [], out)
    calls = piece(html, r"^    const callKey = .*?^    function dropFinishedCalls\(events, keepUnseen\) \{.*?^    \}\n")
    out = run_node(folder, "calls.js", "const chats = new Map();\n" + calls
                   + "const chat = (id, keys) => chats.set(id, { id, actual: 'lee', enCurso: new Map(keys.map(k => [k, {}])) });\n"
                   "const run = keepUnseen => { chats.clear(); chat('a', ['1', '2', '3']); chat('b', ['4']); chat('c', ['|leer|x.md']);\n"
                   "  dropFinishedCalls([{ s: 'a', e: 'pre', id: '1' }, { s: 'a', e: 'pre', id: '2' }, { s: 'a', id: '2' },\n"
                   "    { s: 'b', e: 'fin' }, { s: 'c', e: 'pre', k: 'leer', f: 'x.md' }, { s: 'c', e: 'post', k: 'leer', f: 'x.md' }], keepUnseen);\n"
                   "  return [...chats.values()].map(c => [[...c.enCurso.keys()], c.actual]); };\n"
                   "const idle = () => { chats.clear(); chat('d', []); dropFinishedCalls([], false); return chats.get('d').actual; };\n"
                   "const now = Date.now() / 1000;\n"
                   "const older = () => { chats.clear(); const starts = { long: now - 100, lost: now - 700, inside: now - 10 };\n"
                   "  chats.set('e', { id: 'e', actual: 'lee', enCurso: new Map(Object.entries(starts).map(([k, t]) => [k, { t }])) });\n"
                   "  dropFinishedCalls([{ s: 'z', t: now - 30 }], false); return [...chats.get('e').enCurso.keys()]; };\n"
                   "console.log(JSON.stringify([run(false), run(true), idle(), older()]));\n")
    probar("al reconectar, un chat solo sigue «ocupado» con lo que de verdad sigue corriendo (antes, un aviso de fin "
           "perdido en un corte lo dejaba trabajando 10 minutos); al volver de «Repetir el día» se cierra solo lo que "
           "llegó terminado, y a un chat al que no se le cierra nada no se le borra lo que está haciendo",
           out[:3] == [[[["1"], "lee"], [[], ""], [[], ""]], [[["1", "3"], "lee"], [[], ""], [[], ""]], "lee"], out)
    probar("al reconectar, una llamada larga que empezó antes de lo que manda el servidor no se da por terminada, salvo "
           "que lleve más de 10 minutos; la que tendría que venir en la lista y no viene, sí", out[3:] == [["long"]], out)
    clean = piece(html, r"^    const CAMPOS_TEXTO = .*?^    function eventoSano\(ev\) \{.*?^    \}\n")
    out = run_node(folder, "page_fields.js", clean
                   + "const bad = eventoSano({ t: 1, to: 'x', otro: 7, repite: 'si', demo: 1 });\n"
                   "const good = eventoSano({ t: 1, to: 5, otro: { s: 'a' }, repite: true, demo: true });\n"
                   "console.log(JSON.stringify([Object.keys(bad), Object.keys(good).sort()]));\n")
    probar("un evento con la hora original, el otro editor o las marcas de repetición de otro tipo llega sin esos campos, "
           "y con ellos bien puestos no los pierde", out == [["t"], ["demo", "otro", "repite", "t", "to"]], out)


def check_claude_context(t, html):
    seccion("Copiar para Claude y Solo problemas")
    if shutil.which("node") is None or not html:
        saltear("sin node en el PATH (o sin página), salteado")
        return
    pedazo = re.search(r"(?m)^  const MAX_LINKS_FOR_CLAUDE = .*?^  function buildClaudeContext\(n\) \{.*?\n  \}\n", html, re.S)
    pedazo2 = re.search(r"(?m)^  const hasActiveWarning = .*?^  function nodesWithProblemsAndNeighbors\(\) \{.*?" + chr(10) + r"  \}" + chr(10), html, re.S)
    molde = (Path(__file__).parent / "claude_context_prueba.js").read_text(encoding="utf-8")
    prueba = t / "js" / "claude_context.js"
    prueba.parent.mkdir(exist_ok=True)
    prueba.write_text(molde.replace("/*EXTRAIDO*/", pedazo.group(0) if pedazo else "")
                                       .replace("/*EXTRAIDO2*/", pedazo2.group(0) if pedazo2 else ""), encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(prueba)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        salida = json.loads(r.stdout)
    except ValueError:
        salida = r.stdout + r.stderr[:300]
    esperado = (isinstance(salida, dict) and salida["cabeza"][0] == "## Nota secreta" and salida["n"] == 15
                and "Enlace [[…]]" in salida["primera"] and "Aprendida" in salida["segunda"] and "Parecida" in salida["tercera"]
                and salida["archivos"] == ["- `src/uno.py`", "- `src/dos.cs`"] and len(salida["aviso"]) == 1
                and "(15 de 22" in salida["cuenta"] and salida["anonimo"] == "" and not salida["fugas"]
                and salida["trozoFence"] == ["## Titulo con saltos", "Ruta: ```a``b`c.md```"])
    probar("«Copiar para Claude» arma el Markdown (título, ruta, 15 conexiones de las más fuertes a las más flojas, archivos "
           "sin repetir y avisos del médico) y en modo anónimo no devuelve nada", esperado, salida)
    probar("«Solo problemas» deja la nota con aviso y sus vecinas, sin la lejana, y conserva el origen de la vista local y la "
           "nota seleccionada aunque no tengan avisos; está apagado de entrada",
           isinstance(salida, dict) and salida["sinLocal"] == "AB" and salida["conLocal"] == "ABD" and salida["conSeleccion"] == "ABC"
           and 'id="solo-problemas"' in html and 'aria-checked="false"' in html.split('id="solo-problemas"')[1][:80]
           and 'id="copiar-para-claude"' in html, salida)


def check_similar_top(t, html):
    seccion("Las «Parecida» de más no se dibujan en la vista general")
    if shutil.which("node") is None or not html:
        saltear("sin node en el PATH (o sin página), salteado")
        return
    snippet = re.search(r"const SIMILAR_TOP = .*?\n  \}\)\(\);\n", html, re.S)
    nodes = [{"id": i, "salientes": [], "entrantes": []} for i in range(6)]
    pairs = [(0, 1, 0.9), (0, 2, 0.8), (0, 3, 0.7), (0, 4, 0.6), (0, 5, 0.5), (4, 1, 0.99), (4, 2, 0.98), (4, 3, 0.97)]
    setup = ("const nodos = " + json.dumps(nodes) + "; const aristas = [];\n"
             "for (const [a, b, s] of " + json.dumps(pairs) + ") { const l = { source: nodos[a], target: nodos[b], "
             "clase: 'parecida', datos: { puntaje: s } }; aristas.push(l); nodos[a].salientes.push(l); "
             "nodos[b].entrantes.push(l); }\n"
             "const e = { source: nodos[4], target: nodos[5], clase: 'enlace', datos: null }; aristas.push(e);\n")
    test = t / "js" / "similar_top.js"
    test.parent.mkdir(exist_ok=True)
    test.write_text(setup + (snippet.group(0) if snippet else "") + "\n"
                    "console.log(JSON.stringify(aristas.map(l => !!l._extra)));\n", encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(test)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        out = json.loads(r.stdout)
    except ValueError:
        out = r.stdout + r.stderr[:300]
    probar("de las «Parecida», cada nota deja a la vista sus 3 más parecidas y las demás quedan para el foco (la 0-4 no "
           "está entre las 3 mejores de ninguna de las dos; la 0-5 sí, de la 5); las otras clases no se tocan",
           out == [False, False, False, True, False, False, False, False, False]
           and "if (!l._extra) (visiblesPorClase" in html, out)
    snippet = re.search(r"const CROSS_MENTION_TOP = .*?\n  \}\)\(\);\n", html, re.S)
    nodes = [{"id": i, "grupo": "b" if i == 0 else "a", "salientes": [], "entrantes": []} for i in range(7)]
    pairs = [(1, 0), (2, 0), (3, 0), (4, 0), (5, 6)]
    setup = ("const nodos = " + json.dumps(nodes) + "; const aristas = [];\n"
             "for (const [a, b] of " + json.dumps(pairs) + ") aristas.push({ source: nodos[a], target: nodos[b], "
             "clase: 'mencion', datos: null });\n")
    test.write_text(setup + (snippet.group(0) if snippet else "") + "\n"
                    "console.log(JSON.stringify(aristas.map(l => !!l._extra)));\n", encoding="utf-8", newline="\n")
    r = subprocess.run(["node", str(test)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        out = json.loads(r.stdout)
    except ValueError:
        out = r.stdout + r.stderr[:300]
    probar("una nota nombrada desde otro grupo por muchas deja a la vista solo 3 de esas «Mención» largas (las demás, "
           "en el foco); las menciones dentro del mismo grupo no se tocan",
           out == [False, False, False, True, False], out)

