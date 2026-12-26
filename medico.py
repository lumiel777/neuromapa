import bisect
import datetime
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cerebro as nucleo
import configuracion
import permisos
import procesos
from archivos import (escribir_atomico, hay_candados, json_roto, leer_objeto_json, short_name_tildes, soltar_candado,
                      tomar_candado)
from textos import Cercos, cantidad, citar, decimal, miles, recortar

TONOS = ("peligro", "aviso", "revisar", "info")
LINEAS_READ = 2000
TOKENS_READ = 25000
BYTES_POR_TOKEN = 2.0
LINEAS_INDICE = 200
AVISO_INDICE = 150
BYTES_INDICE = 25000
AVISO_BYTES_INDICE = 18750
LARGO_RENGLON_INDICE = 220
LARGO_GANCHO = 200
MAS_LARGOS = 3
DESCRIPCION_MINIMA = 30
LARGO_CITA = 120
TIPOS_MEMORIA = {"user", "feedback", "project", "reference"}
RE_NOMBRE_DE_ARCHIVO = re.compile(r"[-_.](?:historia|history|archivo|archive|archived)[-_.]?\d+$", re.I)
RE_PARTE_DE_NOTA = re.compile(r"^(.+)-parte-(\d+)$", re.I)
PARTES_PARA_REVISAR = 3
FULLNESS_BAND = 5
RE_ENLACE_A_NOTA = re.compile(r"\[[^\[\]\n]*\]\(\s*(<)?(?:\./)?((?(1)(?:[^<>#\n\]]|\](?!\())+|(?:[^)<>#\s\]]|\](?!\())+)\.md)[)#>\s]",
                              re.I)
PRIORIDAD_GRUPO = {f["id"]: f["prioridad"] for f in nucleo.FUENTES if "prioridad" in f}

RE_BACKTICK = re.compile(r"`([^`\n]{1,300})`")
RE_HASH = re.compile(r"^([0-9a-f]{7,40})(?:\.\.\.?([0-9a-f]{7,40}))?$")
RE_CONTEXTO_SESION = re.compile(r"sesi[oó]n|session|uuid|chat|conversaci|\btokens?\b", re.I)
RE_CONTEXTO_HUELLA = re.compile(r"\b(?:sha\d*(?:sum)?|md5|crc\d*|hash|huellas?|checksum|blake\d*|xxh\d*)\b|suma de control", re.I)
NOT_COMMIT_WORDS = {"ed25519", "x25519", "ed448", "x448", "curve25519", "secp256k1"}
RE_HASH_CORTADO = re.compile(r"^([0-9a-f]{7,40})(?:…|\.\.\.)?$", re.I)
RE_SIGUE_LISTA = re.compile(r" ?(?:[,/+]|(?:y|e|o|u|ni|and|or)\b)[^;()]*$", re.I)
RE_FIN_DE_ORACION = re.compile(r"[.!?](?: |$)")
RE_PALABRA_COMMIT = re.compile(r"commit|merge|\brama\b|branch|cherry|revert", re.I)
RE_ITEM_DE_LISTA = re.compile(r"\n[ \t]*(?:[-*+]|\d+[.)])[ \t]")
RE_FIN_DE_TRAMO = re.compile(r"\n[ \t]*(?:\n|(?:[-*+]|\d+[.)])[ \t]|#|\|)")
LARGO_ENTRE_HUELLAS = 60
HUELLA_CERCA = 200
RE_UNIDAD = re.compile(r"(?<!\w)[A-Za-z]:[\\/]")
PROHIBIDOS_EN_RUTA = set("`*<>|\"?:()\n")
RE_YA_NO_ESTA = re.compile(r"\bborrad[oa]s?\b|\bse\s+borr[oó]\b|\bno\s+existen?\b|\belimin|\bya\s+no\s+est|\bse\s+sac[oó]\b"
                           r"|\brenombr|\bse\s+movi[oó]\b|\bmovid[oa]s?\b|\bfantasmas?\b", re.I)
RE_NEGADO = re.compile(r"\bno\s*$", re.I)
RE_OTHER_REPO = re.compile(
    r"^[`'\"»\s]*,?\s*(?:\(\s*)?(?:del|de\s+(?:la\s+|el\s+|los\s+)?|en\s+el|from|in|of)\s+(?:the\s+)?"
    r"(?:repo(?:sitorio)?|clon(?:e)?)\s+(?:del\s+|de\s+|of\s+)?[`'\"«]?([^\s`'\"»,;)]+)"
    r"|^[`'\"»\s]*,?\s*(?:\(\s*)?(?:from|in|of)\s+the\s+[`'\"«]?([^\s`'\"»,;)]+)[`'\"»]?\s+repo", re.I)
RE_TEMPORAL_DE_CLAUDE = re.compile(r"\\(?:scratchpad|claude(?:-\d+)?)\\")
RE_TEMP_DE_WINDOWS = re.compile(r"[a-z]:\\users\\[^\\]+\\appdata\\local\\temp\\")
RE_DICE_TEMPORAL = re.compile(r"\btemporal(?:es)?\b|\btemporary\b|\bscratch\b")
RE_CIFRA = re.compile(r"(?<![\w.,:/\-#+~(])(\d{1,5})((?:[ \t]+[a-z]+){1,3})")
RE_CIFRA_RELATIVA = re.compile(r"\b(?:otros|otras|mas\s+de|menos\s+de|unos|unas|casi)\s+$")
RE_NUMERO_SUELTO = re.compile(r"(?<![\w.,])\d{1,5}(?![\d])")
MESES = {"enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "septiembre", "octubre",
         "noviembre", "diciembre"}
PALABRAS_SIN_CIFRA = MESES | {"para", "como", "veces", "desde", "hasta", "entre", "sobre", "cada", "menos", "anos", "dias",
                              "horas", "minutos", "segundos", "semanas", "meses", "hace", "porque", "donde", "cuando",
                              "tiene", "tienen", "esta", "estan", "pero", "solo", "todos", "todas", "otro", "otra", "otros",
                              "otras", "este", "estos", "esos", "esas", "nuevo", "nueva", "nuevos", "nuevas", "mismo",
                              "misma", "mismos", "quedan", "eran", "fueron", "total", "ellos", "ellas", "tambien",
                              "despues", "antes", "segun", "contra"}
RE_SIN_PROBAR = re.compile(r"\bsin\s+probar\b|\bfalta(?:n)?\s+probar\w*"
                           r"|\bno\s+(?:esta(?:n)?\s+|fue(?:ron)?\s+|se\s+)?probad[oa]s?\b"
                           r"|\bno\s+se\s+prob(?:o|aron)\b|\bpendientes?\s+de\s+prob\w+|\bsin\s+prueba\b"
                           r"|\buntested\b|\bnot\s+(?:been\s+|yet\s+)*tested\b|\bstill\s+to\s+(?:be\s+)?test\w*")
RE_PROBADO = re.compile(r"\bprobad[oa]s?\b|\bse\s+prob(?:o|aron)\b|\bprobe\b|\bprobamos\b|\bprobo\b|\btested\b")
RE_NEGACION_ANTES = re.compile(r"\b(?:sin|no|falta|faltan|pendientes?\s+de|not|never)\s+(?:\w+\s+){0,2}$")
RE_PRUEBA_RAPIDA = re.compile(r"prob|prueba|test", re.I)
RE_PROBLEMA = re.compile(
    r"\bno (?:aparece|aparecen|anda|andan|funciona|funcionan|se ve|se ven|sale|salen|llega|llegan|carga|cargan|abre|abren"
    r"|guarda|lee|puede|pueden|descifra|toma|responde|cobra|da|muestra|comprueba|comprueban|pide|piden|verifica"
    r"|verifican)\b|\bal reves\b|\bcruzad[oa]s\b|\bsin pedir\b|\bposible error\b|\bsin arreglar\b|\bfalta arreglar"
    r"|\bsigue (?:roto|rota|rotos|fallando|sin)\b|\btodavia no\b|\bse caen?\b|\bse traba\b|\bfallan?\b|\brot[oa]\b|\bbug\b"
    r"|\bdoes ?n[o']?t (?:work|show)\b|\bbroken\b|\bnot working\b")
RE_BIEN = re.compile(r"\b(?:no|nunca|sin|ni) (?:se (?:caen?|traba)|fallan?|rot[oa]|bug)\b")
RE_DESCRIBE = re.compile(
    r"\b(?:cada|la|una|esa|esta|otra|primera|ultima|sola|toda)\s+fallan?\b|\bmas\s+de\s+[\d.,]+\s+(?:\w+\s+)?fallan?\b"
    r"|\b(?:si|cuando|apenas)\b[^,.;:()]{0,60}?\bfallan?\b"
    r"|\b(?:venia|venian|estaba|estaban|era|eran|quedaba|quedaban)\s+(?:\w+\s+)?rot[oa]s?\b"
    r"|\b(?:el|la|los|las)\s+(?:formato|archivo|archivos)\b(?:\s+(?:del|de la|de los|de)\s+\w+)?\s+no\s+(?:guarda|lee|trae)\b")
RE_A_PROPOSITO = re.compile(r"\ba proposito\b|\bpor diseno\b|\badrede\b|\bpero es solo\b")
RE_ROTULO_DE_HALLAZGO = re.compile(
    r"(?:^[\s>*+-]*|\*\*)(?:problemas?|verificador|nota del verificador|riesgos?|bug)\s*\**:|\bvulnerab|\bhallazgo"
    r"|^\s*\|\s*\**[a-z]{1,3}-?\d{1,3}\**\s*\|")
RE_RESUELTO_CERCA = re.compile(r"arreglad|resuelt|\bhech[oa]\b|✅|~~|\bfixed\b|\bsolved\b|\bya (?:anda|aparece|sale|funciona)")
RE_RESUELTO = re.compile(f"{RE_RESUELTO_CERCA.pattern}|corregid")
RE_SIN_TOCAR = re.compile(r"\bsin tocar\b|\bqueda(?:n)? (?:igual|pendientes?|como est)|\bno se toca(?:n)?\b"
                          r"|\bno (?:lo|la|los|las) toque\b|\bleft (?:as is|untouched)\b|\bnot (?:touched|changed)\b")
RE_FRASE_COMMIT = re.compile(r"(?<=[.;!?])\s+|\n\s*\n")
DIAS_RESUELTO = 60
PALABRA_RARA = 4
RARAS_EN_COMUN = 2
PUNTAJE_RESUELTO = 20.0
PUNTAJE_CON_UNA_RARA = 30.0
VECINOS_RESUELTO = 1
LINEAS_DE_ITEM = 8
LINEAS_DE_ITEM_RESUELTO = 15
VENTANA_RESUELTO = 4
RE_ORACION = re.compile(r"(?:[^.;!?]|[.;!?](?!\s))+[.;!?]*")
RE_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")

CODIGO = [p for p in nucleo.CONFIG["proyectos"] if p["codigo"]]
REMITE = {p["alias"]: p["remite_a"] for p in CODIGO if p.get("remite_a")}
QUIEN = nucleo.CONFIG["usuario"] or "el usuario"
PODA_CODIGO = {"bin", "obj", ".git", ".vs", "packages", "node_modules", "dist", "__pycache__", ".venv", "venv"}
VENTANA_ANCLA = 15
MAX_COMPETITORS = 6
GRUPOS_ANCLAS_RESUMIDAS = {f["id"] for f in nucleo.FUENTES if f.get("anclas_resumidas")}
RE_PARECE_CODIGO = re.compile(r"[a-z][A-Z]|_|\.|\(|=")
MINIMO_PALABRA_SUELTA = 6
FINALES_DE_ORACION = (".", ":", ";", "!", "?")
EXT_ANCLA = ("cs", "py", "js", "jsx", "mjs", "cjs", "ts", "tsx", "java", "kt", "go", "rs", "php", "swift", "c", "h", "cc", "cpp",
             "hpp")
RE_ANCLA = re.compile(r"\.(" + "|".join(sorted(EXT_ANCLA, key=len, reverse=True))
                      + r"):(\d{1,6})(?:[ \t]*[-–][ \t]*(\d{1,6}))?((?:,\d{1,6})*)(?!\w|\.\d)", re.I)
EXTENSIONES_ANCLA = frozenset(f".{e}" for e in EXT_ANCLA)
RE_NOMBRE_CS = re.compile(r"^[A-Za-z_][\w.\-]*$")
CARACTERES_RUTA = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-\\/")
RE_ANCLA_SUELTA = re.compile(r"`:(\d{1,6})(?:[-–](\d{1,6}))?`")
PALABRAS_DE_CARPETA = 3
RE_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
TANDA_DIFF = 100
DIFF_WORKERS = 8
RE_ANTES_DE_CARPETA = re.compile(r"^.*[^\w.\-]")
RE_CORTE_DE_CLAUSULA = re.compile(r"\.(?=\s)|;")
MODIFICADORES_CS = (r"(?:public|private|protected|internal|static|override|virtual|async|unsafe|partial|sealed|abstract"
                    r"|extern|new|readonly)")
RE_CASE = re.compile(r"^(\s*)case\b")
CONTROL = r"(?:if|for|foreach|while|switch|catch|return|else|do|try|using|lock|with|match|when|new|throw|await|typeof|sizeof)"
NO_ES_TIPO_CS = r"(?!(?:" + CONTROL[3:-1] + r"|yield|goto|var|const|namespace|case|default|get|set|init|add|remove)\b)"
RE_DECLARACION = re.compile(
    r"^\s*(?:\[[^\]]*\]\s*)*(?:" + MODIFICADORES_CS + r"\s+)+(?:[\w<>\[\],.?]+\s+)*?(\w+)\s*(?:<[^>()]*>)?\s*\("
    r"|^\s*(?:" + MODIFICADORES_CS + r"\s+)*(?:class|struct|enum|interface|record(?:\s+(?:class|struct))?)\s+(\w+)"
    r"|^\s*(?:\[[^\]]*\]\s*)*" + NO_ES_TIPO_CS + r"(?:[\w<>\[\],.?]+\s+)+?(?!" + CONTROL + r"\b)(\w+)\s*(?:<[^>()]*>)?"
    r"\s*\([^;]*?\)?\s*(?:=>.*|where\b.*|:\s*(?:base|this)\b.*|\{.*)?$"
    r"|^\s*(?:\[[^\]]*\]\s*)*(?:" + MODIFICADORES_CS + r"\s+)*" + NO_ES_TIPO_CS + r"(?:[\w<>\[\],.?]+\s+)+?(?!"
    + CONTROL + r"\b)(\w+)\s*(?:\{|=>)")
RE_DECLARACION_OTRAS = re.compile(
    r"^\s*(?:[@\w]+\s+)*?(?:function\*?|func|fn|fun)\s+(?:\([^)]*\)\s*)?(?:<[^>]*>\s*)?(?:\w+\.)?(\w+)"
    r"|^\s*(?:[@\w]+\s+)*?(?:class|struct|enum|interface|trait|impl|object)\s+(\w+)"
    r"|^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?(?:function\b|\([^)]*\)[^=]*=>|\w+\s*=>)"
    r"|^\s*(?:(?:public|private|protected|static|async|get|set|readonly|override|abstract|final|virtual|inline)\s+)*"
    r"(?:[\w<>\[\],.*&:]+\s+)*?(?!" + CONTROL + r"\b)(\w+)\s*\([^;]*\)\s*(?:const\s*)?(?::\s*[^{;]+)?\{?\s*$")
RE_DECLARACION_PY = re.compile(r"^\s*(?:async\s+)?def\s+(\w+)|^\s*class\s+(\w+)")
RE_LITERALES_CS = re.compile(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|//.*')
TOPE_DECLARACION = 200
TOPE_BLOQUE = 400
LINEAS_DE_FIRMA = 8
EXT_ARCHIVO = {"cs", "ini", "txt", "md", "json", "jsonl", "yaml", "yml", "toml", "dll", "exe", "py", "sql", "ts", "tsx", "js",
               "jsx", "mjs", "css", "html", "bat", "cmd", "ps1", "sh", "dat", "bin", "xml", "csproj", "sln", "log", "png", "jpg",
               "jpeg", "gif", "svg", "webp", "zip", "pem", "key", "pdb", "config", "resx"}
RE_EXT_ARCHIVO = re.compile(r"\.(?:" + "|".join(sorted(EXT_ARCHIVO | {e.lstrip(".") for p in nucleo.CONFIG["proyectos"]
                                                                       for e in p["extensiones"]})) + r")$", re.I)
RE_IDENTIFICADOR = re.compile(r"^([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)(?:\([^()]*\))?;?$")
RE_PUNTUACION_CODIGO = re.compile(r"[()=\[\]<>!&|{}]")
PALABRAS_CSHARP = {"true", "false", "null", "void", "bool", "byte", "uint", "long", "ulong", "short", "ushort", "char",
                   "string", "int", "else", "case", "break", "return", "static", "public", "private", "protected",
                   "internal", "class", "struct", "object", "this", "base", "new", "var", "float", "double", "while",
                   "switch", "default", "const", "readonly", "using", "lock", "catch", "throw", "finally"}
PALABRAS_OTRAS = {"self", "none", "def", "elif", "lambda", "function", "undefined", "nullptr"}
SHA_VACIO = "0" * 40
COMMITS_CONOCIDOS = {}
COMMITS_AUSENTES = {}
REPOS_QUE_RESPONDIERON = set()
VIDA_AUSENTE = 600.0
CANDADO_COMMITS = threading.Lock()
CACHE_COMMITS = nucleo.DATOS / "en-vivo" / "commits.json"
CACHE_ANCLAS = nucleo.DATOS / "en-vivo" / "anclas-git.json"
CACHE_FECHAS_ANCLAS = nucleo.DATOS / "en-vivo" / "anclas-fechas.json"
CACHE_HISTORY = nucleo.DATOS / "en-vivo" / "git-historia.json"
HISTORY_LOCK = threading.Lock()
POR_QUE_SIN_FECHA = {
    "retocado": "el renglón se retocó en un commit posterior y la cita ya estaba antes",
    "historial": "es más vieja que el historial de la memoria",
    "archivo": "la nota no está en git ni en el historial de la memoria",
}
RE_FAMILIA_DE_NOTA = re.compile(r"(?:[-_.](?:parte|part|historia|history|archivo|archive|archived)[-_.]?\d+)+$", re.I)
MOVIDA_MINIMA = VENTANA_ANCLA
TOLERANCIA_MOVIDA = 3
VENTANA_TRABAJO = 6 * 3600
CAMBIO_EN_EL_LUGAR = 3
VERSION_CACHE_COMMITS = 1
CACHE_COMMITS_LEIDA = []

HECHOS = nucleo.DATOS / "hechos.json"
DESCARTADOS = nucleo.DATOS / "descartados.json"
DISCARD_LOCK_WAIT = 30.0
BLAME_BATCH = 200
BLAME_WAIT = 20.0
GIT_TIMEOUTS = set()
TONOS_DESCARTABLES = ("revisar",)
RE_FAMILIA = re.compile(r"(?:-(?:parte|historia)-\d+)+(?=\.md$)")
RE_CADENA_CS = re.compile(r'"(?:[^"\\\n]|\\.)*"')
TIPOS_HECHO = ("lineas", "archivos", "carpetas", "no_utf8", "cadenas_en_bloque")


SIN_TILDES = str.maketrans("áéíóúüñàèìòùâêîôûÁÉÍÓÚÜÑ", "aeiouunaeiouaeiouaeiouun")


def sin_tildes(texto):
    return texto.translate(SIN_TILDES).lower()


def hallazgo(regla, nota, linea, tono, texto, arreglo, discard_key=None):
    found = {"regla": regla, "nota": nota, "linea": linea, "tono": tono, "texto": texto, "arreglo": arreglo}
    if discard_key:
        found["discardKey"] = discard_key
    return found


def indice_principal(cerebro):
    return next((n["id"] for n in cerebro.nodos if n["tipo"] == "indice"), None)


def linea_en(nodo, posicion):
    return nodo.get("_desfase", 0) + nodo["_cuerpo"].count("\n", 0, posicion) + 1


def linea_de_clave(nodo, clave):
    cabeza = nodo.get("_cabeza", "")
    m = re.search(f"^[ \\t]*{re.escape(clave)}[ \\t]*:", cabeza, re.M)
    return cabeza.count("\n", 0, m.start()) + 1 if m else 1


def repos_conocidos():
    candidatos = [raiz for raiz, _ in nucleo.RAICES_PROYECTO] + nucleo.carpetas_propias()
    salida = []
    for raiz in candidatos:
        if os.path.exists(os.path.join(raiz, ".git")) and nucleo.normalizar(raiz) not in (nucleo.normalizar(r) for r in salida):
            salida.append(raiz)
    return salida


def es_huella(texto, inicio, desde):
    antes = texto[max(desde, inicio - 60, texto.rfind("\n", 0, inicio) + 1):inicio]
    return bool(RE_CONTEXTO_HUELLA.search(antes)) and not re.search(r"commit", antes, re.I)


def sigue_la_lista(entre):
    if "\n\n" in entre or RE_ITEM_DE_LISTA.search(entre):
        return False
    plano = re.sub(r"\s+", " ", entre)
    return (len(plano) <= LARGO_ENTRE_HUELLAS and bool(RE_SIGUE_LISTA.match(plano))
            and not RE_FIN_DE_ORACION.search(plano) and not RE_PALABRA_COMMIT.search(plano))


def huellas_de(texto):
    salida = set()
    anterior = 0
    fin_de_huella = None
    for m in RE_BACKTICK.finditer(texto):
        desde, anterior = anterior, m.end()
        h = RE_HASH_CORTADO.match(m.group(1).strip())
        en_lista = fin_de_huella == desde and sigue_la_lista(texto[desde:m.start()])
        if h and (en_lista or es_huella(texto, m.start(), desde)):
            salida.add(h.group(1).lower())
            fin_de_huella = m.end()
        else:
            fin_de_huella = None
    return salida


def huella_cerca(texto, inicio):
    parrafo = texto.rfind("\n\n", 0, inicio)
    antes = texto[max(parrafo + 2 if parrafo >= 0 else 0, inicio - HUELLA_CERCA):inicio]
    items = list(RE_ITEM_DE_LISTA.finditer(antes))
    if items:
        antes = antes[items[-1].end():]
    nombradas = list(RE_CONTEXTO_HUELLA.finditer(antes))
    return bool(nombradas) and not RE_PALABRA_COMMIT.search(antes[nombradas[-1].end():])


def session_context(antes):
    mentions = list(RE_CONTEXTO_SESION.finditer(antes))
    return bool(mentions) and not RE_PALABRA_COMMIT.search(antes[mentions[-1].end():])


def extraer_commits(texto):
    salida = []
    anterior = 0
    for m in RE_BACKTICK.finditer(texto):
        desde, anterior = anterior, m.end()
        contenido = m.group(1).strip()
        h = RE_HASH.match(contenido)
        if not h or contenido.lower() in NOT_COMMIT_WORDS:
            continue
        if session_context(texto[max(0, m.start() - 40):m.start()]):
            continue
        if es_huella(texto, m.start(), desde):
            continue
        for valor in (h.group(1), h.group(2)):
            if valor and re.search(r"[a-f]", valor, re.I) and re.search(r"\d", valor):
                salida.append((valor.lower(), m.start(), m.end()))
    return salida


def known_repo_names(repos):
    names = {Path(r).name.lower() for r in repos if r}
    for project in nucleo.CONFIG.get("proyectos") or []:
        names.add(str(project.get("alias") or "").lower())
        names.add(Path(str(project.get("raiz") or "")).name.lower())
    names.discard("")
    return names


def cites_other_repo(texto, fin, known):
    corte = texto.find("\n", fin)
    tramo = texto[fin:corte if corte >= 0 else len(texto)][:120]
    m = RE_OTHER_REPO.match(tramo)
    if not m:
        return False
    name = (m.group(1) or m.group(2)).rstrip(".:").replace("/", "\\").lower()
    return name not in known and name.rsplit("\\", 1)[-1] not in known


def verificar_commits(hashes, repos=None, espera=5.0):
    datos, consultados = consultar_commits(hashes, repos, espera)
    return {h: (d["repo"] if d else None) for h, d in datos.items()}, consultados


def leer_commit(crudo):
    cabeza, _, mensaje = crudo.partition(b"\n\n")
    fecha = None
    for linea in cabeza.split(b"\n"):
        if not linea.startswith(b"committer "):
            continue
        partes = linea.rsplit(b" ", 2)
        try:
            zona = partes[2].decode("ascii")
            desfase = datetime.timedelta(hours=int(zona[1:3]), minutes=int(zona[3:5]))
            zona_horaria = datetime.timezone(-desfase if zona[0] == "-" else desfase)
            fecha = datetime.datetime.fromtimestamp(int(partes[1]), zona_horaria).strftime("%Y-%m-%d")
        except (ValueError, IndexError, OverflowError, OSError):
            fecha = None
        break
    asunto = mensaje.decode("utf-8", "replace").strip().split("\n", 1)[0].strip() if mensaje else ""
    return fecha, asunto


def leer_lote(datos, pedidos, repo, hallados):
    pos = 0
    for h in pedidos:
        fin = datos.find(b"\n", pos)
        if fin < 0:
            return
        partes = datos[pos:fin].split()
        pos = fin + 1
        if len(partes) >= 3 and partes[1] == b"commit":
            try:
                tamano = int(partes[2])
            except ValueError:
                return
            if h not in hallados:
                fecha, asunto = leer_commit(datos[pos:pos + tamano])
                hallados[h] = {"repo": repo, "sha": partes[0].decode("ascii", "replace"), "fecha": fecha, "asunto": asunto}
            pos += tamano + 1
        elif len(partes) >= 2 and partes[-1] == b"ambiguous" and h not in hallados:
            hallados[h] = {"repo": repo, "sha": None, "fecha": None, "asunto": ""}


def leer_cache_commits(ruta=None):
    if CACHE_COMMITS_LEIDA:
        return
    CACHE_COMMITS_LEIDA.append(True)
    try:
        datos = json.loads(Path(ruta or CACHE_COMMITS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if not isinstance(datos, dict) or datos.get("version") != VERSION_CACHE_COMMITS:
        return
    carpetas = {}
    conocidos = datos.get("conocidos")
    for h, dato in (conocidos.items() if isinstance(conocidos, dict) else ()):
        if not isinstance(dato, dict) or not isinstance(dato.get("repo"), str):
            continue
        repo = dato["repo"]
        if repo not in carpetas:
            carpetas[repo] = os.path.isdir(os.path.join(repo, ".git"))
        if carpetas[repo]:
            COMMITS_CONOCIDOS.setdefault(h, {"repo": repo, "sha": dato.get("sha"), "fecha": dato.get("fecha"),
                                             "asunto": dato.get("asunto") or ""})
    ausentes = datos.get("ausentes")
    for h, valor in (ausentes.items() if isinstance(ausentes, dict) else ()):
        if isinstance(valor, list) and len(valor) == 2 and isinstance(valor[0], list) and isinstance(valor[1], (int, float)):
            COMMITS_AUSENTES.setdefault(h, (tuple(valor[0]), float(valor[1])))
    respondieron = datos.get("repos")
    if isinstance(respondieron, list):
        REPOS_QUE_RESPONDIERON.update(r for r in respondieron if isinstance(r, str))


def guardar_cache_commits(ruta=None):
    ruta = ruta or CACHE_COMMITS
    with CANDADO_COMMITS:
        datos = {"version": VERSION_CACHE_COMMITS,
                 "repos": sorted(REPOS_QUE_RESPONDIERON),
                 "conocidos": dict(sorted(COMMITS_CONOCIDOS.items())),
                 "ausentes": {h: [list(v[0]), v[1]] for h, v in sorted(COMMITS_AUSENTES.items())}}
    try:
        permisos.crear(Path(ruta).parent)
        escribir_atomico(Path(ruta), json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
    except OSError:
        pass


def consultar_commits(hashes, repos=None, espera=5.0):
    lista = sorted({h.lower() for h in hashes})
    if not lista:
        return {}, []
    repos = repos_conocidos() if repos is None else list(repos)
    llave_repos = tuple(nucleo.normalizar(r) for r in repos)
    ahora = time.time()
    with CANDADO_COMMITS:
        leer_cache_commits()
        faltan = [h for h in lista if h not in COMMITS_CONOCIDOS
                  and not (COMMITS_AUSENTES.get(h, (None, 0))[0] == llave_repos
                           and ahora - COMMITS_AUSENTES[h][1] < VIDA_AUSENTE)]
    if faltan:
        entrada = "".join(f"{h}^{{commit}}\n" for h in faltan).encode("ascii")
        respuestas = {}

        def consultar(repo):
            try:
                proceso = procesos.correr(["git", "-C", repo, "cat-file", "--batch"], timeout=espera, input=entrada,
                                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError):
                return
            if proceso.returncode == 0:
                respuestas[repo] = proceso.stdout

        hilos = [threading.Thread(target=consultar, args=(repo,), daemon=True) for repo in repos]
        for hilo in hilos:
            hilo.start()
        for hilo in hilos:
            hilo.join(espera + 1)
        hallados = {}
        for repo in repos:
            if repo in respuestas:
                leer_lote(respuestas[repo], faltan, repo, hallados)
        with CANDADO_COMMITS:
            COMMITS_CONOCIDOS.update(hallados)
            for repo in repos:
                clave = nucleo.normalizar(repo)
                if repo in respuestas:
                    REPOS_QUE_RESPONDIERON.add(clave)
                else:
                    REPOS_QUE_RESPONDIERON.discard(clave)
            if len(respuestas) == len(repos):
                for h in faltan:
                    if h not in hallados:
                        COMMITS_AUSENTES[h] = (llave_repos, ahora)
        if respuestas:
            guardar_cache_commits()
    with CANDADO_COMMITS:
        consultados = [repo for repo in repos if nucleo.normalizar(repo) in REPOS_QUE_RESPONDIERON]
        return {h: COMMITS_CONOCIDOS.get(h) for h in lista}, consultados


class Rutas:
    def __init__(self, cerebro):
        self.cerebro = cerebro
        self.existe_cache = {}

    def existe(self, ruta):
        clave = nucleo.normalizar(ruta)
        if clave not in self.existe_cache:
            self.existe_cache[clave] = os.path.exists(ruta)
        return self.existe_cache[clave]

    def bases(self, origen):
        return bases_de(self.cerebro.por_id[origen]["ruta"], self.cerebro.proyecto_de.get(origen))

    def resolver(self, origen, ruta_texto):
        return resolver_ruta(ruta_texto, self.bases(origen), self.existe)

    def only_elsewhere(self, origen, ruta_texto, line):
        project = self.cerebro.proyecto_de.get(origen)
        if not project:
            return False
        near = [str(Path(self.cerebro.por_id[origen]["ruta"]).parent)]
        near += [root for root, mark in nucleo.RAICES_PROYECTO
                 if nucleo.normalizar(root) == project or mark.search(line)]
        return not resolver_ruta(ruta_texto, near, self.existe)[1]


def bases_de(ruta_nota, proyecto):
    salida = [str(Path(ruta_nota).parent)]
    for raiz, _ in nucleo.RAICES_PROYECTO:
        if proyecto and nucleo.normalizar(raiz) == proyecto:
            salida.insert(1, raiz)
        else:
            salida.append(raiz)
    return salida


def resolver_ruta(ruta_texto, bases, existe=os.path.exists):
    crudo = ruta_texto.strip()
    if "%" in crudo:
        crudo = urllib.parse.unquote(crudo)
    if nucleo.es_de_red(crudo):
        return None, False, False
    if re.match(r"^[A-Za-z]:[\\/]", crudo) or (os.sep == "/" and crudo.startswith("/")):
        ruta = os.path.normpath(crudo)
        return ruta, existe(ruta), True
    relativa = crudo.replace("/", os.sep).replace("\\", os.sep)
    primera = next((c for c in relativa.split(os.sep) if c not in (".", "..")), "")
    plausible = None
    for base in bases:
        ruta = os.path.normpath(os.path.join(base, relativa))
        if existe(ruta):
            return ruta, True, False
        if plausible is None and primera and existe(os.path.join(base, primera)):
            plausible = ruta
    return plausible, False, False


_anclas = {}


def ancla_de(extensiones):
    clave = tuple(sorted(e.lower() for e in extensiones))
    if clave not in _anclas:
        _anclas[clave] = re.compile(f'(?:{"|".join(re.escape(e) for e in clave)})(?![\\w\\-])', re.I)
    return _anclas[clave]


PATH_SPAN_LIMIT = 1024


def in_path(text, position, tildes):
    return text[position] in CARACTERES_RUTA or position in tildes


def extraer_rutas(texto, extensiones=(".md",)):
    salida = []
    tildes = short_name_tildes(texto)
    for m in ancla_de(extensiones).finditer(texto):
        fin = m.end()
        floor = max(0, fin - PATH_SPAN_LIMIT)
        a = max(floor, texto.rfind("\n", floor, m.start()) + 1)
        tramo = texto[a:fin]
        inicio = None
        for d in RE_UNIDAD.finditer(tramo):
            if not any(c in PROHIBIDOS_EN_RUTA for c in tramo[d.end():]):
                entre_comillas = d.start() > 0 and tramo[d.start() - 1] == "`" and texto[fin:fin + 1] == "`"
                if entre_comillas or not re.search(r"\s", tramo[d.start():]):
                    inicio = a + d.start()
                break
        if inicio is None:
            k = m.start()
            while k > a and (texto[k - 1].isalnum() or texto[k - 1] in "_-.[]\\/" or k - 1 in tildes):
                k -= 1
            if k == a and a == floor and floor and texto[a - 1] != "\n" and in_path(texto, a - 1, tildes):
                continue
            if texto[k:m.start()].count("\\") + texto[k:m.start()].count("/") == 0:
                continue
            if k > a and texto[k - 1] in ":%$~":
                continue
            if texto[fin:fin + 1] == "`":
                abre = texto.rfind("`", a, k)
                if abre >= 0 and not any(c in PROHIBIDOS_EN_RUTA for c in texto[abre + 1:k]):
                    k = abre + 1
            inicio = k
        ruta = texto[inicio:fin]
        nombre = re.split(r"[\\/]", ruta)[-1]
        if not nombre[:-len(m.group(0))] or re.search(r"\s", nombre) or "…" in ruta:
            continue
        salida.append((ruta, inicio, fin))
    return salida


es_historica = nucleo.es_historica


def alrededor(texto, posicion, despues=80):
    a = texto.rfind("\n", 0, posicion) + 1
    corte = RE_FIN_DE_TRAMO.search(texto, posicion, posicion + despues)
    return texto[a:corte.start() if corte else posicion + despues]


def rutas_rotas(ruta_nota, texto, antes=""):
    fuente = nucleo.fuente_de_ruta(ruta_nota)
    if fuente is None or fuente.get("historico") or nucleo.es_changelog(ruta_nota):
        return []
    clave = nucleo.normalizar(ruta_nota)
    proyecto = next((nucleo.normalizar(r) for r, _ in nucleo.RAICES_PROYECTO if clave.startswith(f"{nucleo.normalizar(r)}\\")),
                    None)
    bases = bases_de(ruta_nota, proyecto)
    ya = {r for r, _, _ in extraer_rutas(antes or "")}
    salida = []
    for ruta_texto, inicio, fin in extraer_rutas(texto or ""):
        if ruta_texto in ya:
            continue
        ruta, existe, _ = resolver_ruta(ruta_texto, bases)
        if ruta is None or existe or ruta in salida or RE_YA_NO_ESTA.search(alrededor(texto, inicio, fin - inicio + 80)):
            continue
        salida.append(ruta)
    return salida


def destinos_de_enlaces(texto):
    codigo = nucleo.tramos_de_codigo(texto)
    wiki = (m.group(1).strip() for m in nucleo.RE_WIKI.finditer(texto) if not nucleo.en_codigo(codigo, m.start()))
    salida = [d for d in wiki if not nucleo.RE_ADJUNTO.search(d)]
    crudos = [m.group(2) for m in nucleo.RE_ENLACE.finditer(texto) if not nucleo.en_codigo(codigo, m.start())]
    for destino in crudos + [crudo for crudo, _, _ in nucleo.usos_de_referencias(texto, codigo)]:
        destino = destino.strip()
        if destino.startswith("<") and destino.endswith(">"):
            destino = destino[1:-1].strip()
        if destino.split("#")[0].split("?")[0].lower().endswith(".md") and not nucleo.RE_ESQUEMA.match(destino):
            salida.append(destino)
    return salida


def enlaces_rotos(ruta_nota, texto, antes=""):
    fuente = nucleo.fuente_de_ruta(ruta_nota)
    if fuente is None or fuente.get("historico") or fuente.get("registro"):
        return []
    ya = set(destinos_de_enlaces(antes or ""))
    carpeta = Path(ruta_nota).parent
    dudosos = []
    for destino in destinos_de_enlaces(texto or ""):
        limpio = urllib.parse.unquote(destino.split("#")[0].split("?")[0])
        nombre = limpio if limpio.lower().endswith(".md") else f"{limpio}.md"
        if destino not in ya and destino not in dudosos and not nucleo.archivo_local(carpeta / nombre):
            dudosos.append(destino)
    if not dudosos:
        return []
    cerebro = nucleo.desde_disco(con_entidades=False)
    origen = cerebro.por_ruta.get(nucleo.normalizar(ruta_nota))
    rotos = {x["destino"] for x in cerebro.rotos if x["de"] == origen and x["clase"] != "indice"}
    return [d for d in dudosos if d in rotos]


def carpetas_temporales():
    candidatas = [tempfile.gettempdir()] + [os.environ.get(n) for n in ("TEMP", "TMP", "TMPDIR")]
    if os.sep == "/":
        candidatas += ["/tmp", "/var/tmp"]
    return {nucleo.normalizar(r) for c in candidatas if c for r in (c, os.path.realpath(c))}


def carpeta_temporal(clave, temporales, propias):
    if any(clave.startswith(f"{r}\\") for r in propias):
        return None
    if not RE_TEMP_DE_WINDOWS.match(clave) and not any(clave.startswith(f"{r}\\") for r in temporales):
        return None
    return "de una sesión de Claude" if RE_TEMPORAL_DE_CLAUDE.search(clave) else "del sistema"


def deleted_project_of(clave):
    for project in nucleo.CONFIG.get("proyectos_borrados") or []:
        root = nucleo.normalizar(project["raiz"]).rstrip("\\")
        if clave == root or clave.startswith(f"{root}\\"):
            return project
    return None


def deleted_since(project):
    return f" ({project['borrado']})" if project.get("borrado") else ""


def deleted_project_mention(project, texto):
    root = re.escape(project["raiz"].rstrip("\\/")).replace("\\\\", r"[\\/]")
    by_root = re.search(rf"(?<![\w\\/]){root}(?![\w\-])", texto, re.I)
    by_alias = re.search(rf"(?<![\w\\/.\-]){re.escape(project['alias'].upper())}(?![\w\-])", texto)
    return bool(by_root or by_alias)


def regla_rutas(cerebro, rutas):
    salida = []
    fuera = {}
    temporales = carpetas_temporales()
    source_roots = [r for f in nucleo.FUENTES for r, _, _ in f["raices"]]
    real_roots = {str(r): os.path.realpath(r) for r in source_roots + [r for r, _ in nucleo.RAICES_PROYECTO]}
    propias = {nucleo.normalizar(r) for pair in real_roots.items() for r in pair}
    aliased_roots = [(r, real_roots[str(r)], f"{nucleo.normalizar(real_roots[str(r)])}\\") for r in source_roots
                     if nucleo.normalizar(r) != nucleo.normalizar(real_roots[str(r)])]
    read_verdicts = {}
    for nodo in cerebro.nodos:
        origen = nodo["id"]
        cuerpo = nodo["_cuerpo"]
        historica = es_historica(nodo)
        vistos = set()
        relative_seen = set()
        deleted_found = {}
        for ruta_texto, inicio, fin in extraer_rutas(cuerpo):
            ruta, existe, absoluta = rutas.resolver(origen, ruta_texto)
            if ruta is None:
                continue
            clave = nucleo.normalizar(ruta)
            if existe and not absoluta and not historica and ruta_texto not in relative_seen:
                relative_seen.add(ruta_texto)
                start = cuerpo.rfind("\n", 0, inicio) + 1
                end = cuerpo.find("\n", fin)
                line = cuerpo[start:end if end >= 0 else len(cuerpo)]
                if (rutas.only_elsewhere(origen, ruta_texto, line)
                        and not RE_YA_NO_ESTA.search(alrededor(cuerpo, inicio, fin - inicio + 80))):
                    salida.append(hallazgo(
                        "rutaVieja", origen, linea_en(nodo, inicio), "revisar",
                        f"Nombra {ruta_texto}, que no está junto a la nota ni en su proyecto: solo la encontré en {ruta}.",
                        "Si es esa, escribir la ruta completa o nombrar su proyecto en el renglón; si se movió o se borró, "
                        "corregirla."))
                    continue
            if clave in vistos or clave in cerebro.por_ruta:
                continue
            vistos.add(clave)
            if existe:
                if (nucleo.excluido(ruta) or nucleo.dentro_de_fuentes(ruta) or not absoluta or nucleo.es_oculta(ruta)
                        or carpeta_temporal(clave, temporales, propias)):
                    continue
                if ruta not in read_verdicts:
                    real = os.path.realpath(ruta)
                    read_verdicts[ruta] = (nucleo.normalizar(real) in cerebro.por_ruta
                                           or nucleo.inside_sources_by_real_path(ruta, real, aliased_roots))
                if read_verdicts[ruta]:
                    continue
                fuera.setdefault(clave, (ruta, []))[1].append((origen, linea_en(nodo, inicio)))
                continue
            cerca = alrededor(cuerpo, inicio, fin - inicio + 80)
            if historica or RE_YA_NO_ESTA.search(cerca):
                continue
            deleted = deleted_project_of(clave)
            if deleted:
                entry = deleted_found.setdefault(nucleo.normalizar(deleted["raiz"]), [deleted, 0, linea_en(nodo, inicio)])
                entry[1] += 1
                continue
            temporal = carpeta_temporal(clave, temporales, propias)
            if temporal:
                if not RE_DICE_TEMPORAL.search(sin_tildes(cerca)):
                    salida.append(hallazgo(
                        "rutaVieja", origen, linea_en(nodo, inicio), "revisar",
                        f"Nombra {ruta}, que no existe: está en la carpeta temporal {temporal}, que se borra sola.",
                        "Nadie la puede recuperar: sacar la ruta, o decir en el mismo renglón que era temporal. Si lo que "
                        "había ahí hacía falta, la próxima vez guardarlo en una carpeta fija."))
                continue
            salida.append(hallazgo(
                "rutaVieja", origen, linea_en(nodo, inicio), "aviso",
                f'Nombra {ruta}, que no existe{"" if absoluta else " (la leí como ruta relativa)"}.',
                "Si se movió, poner la ruta nueva; si se borró a propósito, decirlo en el mismo renglón o sacar la ruta."))
        for deleted, count, line in deleted_found.values():
            salida.append(hallazgo(
                "rutaDeProyectoBorrado", origen, line, "info",
                f"Nombra {count} {'ruta' if count == 1 else 'rutas'} de {deleted['raiz']}, que se borró a propósito"
                f"{deleted_since(deleted)}.",
                "No hace falta tocar nada: son datos históricos. Si alguna ruta se movió a otro lado, poner la nueva."))
    for clave, (ruta, citas) in sorted(fuera.items()):
        origen, linea = citas[0]
        otras = len(citas) - 1
        extra = "" if not otras else (" También la nombra otra nota." if otras == 1
                                      else f" También la nombran otras {otras} notas.")
        salida.append(hallazgo(
            "fueraDelCerebro", origen, linea, "info",
            f"Nombra {ruta}, que existe pero el cerebro no la lee.{extra}",
            "Si es una nota que Claude tiene que encontrar, sumar su carpeta a «fuentes» en config.json."))
    return salida


def regla_commits(cerebro, repos=None):
    citas = []
    ya_extraidas = getattr(cerebro, "citas_commits", None) or {}
    for nodo in cerebro.nodos:
        propias = ya_extraidas.get(nodo["id"])
        for valor, inicio, fin in (extraer_commits(nodo["_cuerpo"]) if propias is None else propias):
            citas.append((valor, nodo, inicio, fin))
    if not citas:
        return []
    repos = repos_conocidos() if repos is None else list(repos)
    propio = nucleo.normalizar(nucleo.CARPETA)
    de_proyectos = [r for r in repos if nucleo.normalizar(r) != propio]
    if not de_proyectos:
        arreglo = ("Si alguno tiene su repositorio, revisá su «raiz» en config.json: tiene que ser la carpeta donde está "
                   ".git." if nucleo.CONFIG["proyectos"]
                   else "Para que los verifique, sumá tus proyectos a «proyectos» en config.json.")
        return [hallazgo("commits", indice_principal(cerebro), None, "info",
                         "Ningún proyecto de la configuración tiene su propio repositorio git (una carpeta .git en su "
                         "«raiz»): los commits citados no se verificaron.", arreglo)]
    encontrados, consultados = verificar_commits([c[0] for c in citas], repos)
    if not any(nucleo.normalizar(r) != propio for r in consultados):
        return [hallazgo("commits", indice_principal(cerebro), None, "info",
                         "No pude consultar git: los commits citados quedaron sin verificar.",
                         "Revisar que git esté en el PATH.")]
    salida = []
    vistos = set()
    huellas = set().union(*(huellas_de(n["_cuerpo"]) for n in cerebro.nodos))
    nombres = ", ".join(Path(r).name or r for r in consultados)
    known = known_repo_names(repos)
    for valor, nodo, inicio, fin in citas:
        if encontrados.get(valor) or (nodo["id"], valor) in vistos or nodo["tipo"] == "handoff":
            continue
        if cites_other_repo(nodo["_cuerpo"], fin, known):
            continue
        if any(h.startswith(valor) or valor.startswith(h) for h in huellas):
            continue
        if RE_YA_NO_ESTA.search(alrededor(nodo["_cuerpo"], inicio)):
            continue
        if RE_NEGADO.search(nodo["_cuerpo"][max(0, inicio - 8):inicio]):
            continue
        vistos.add((nodo["id"], valor))
        if huella_cerca(nodo["_cuerpo"], inicio):
            salida.append(hallazgo(
                "huellaProbable", nodo["id"], linea_en(nodo, inicio), "revisar",
                f"Cita {valor}, que no es un commit de ningún repo conocido ({nombres}); un poco antes se habla de una "
                "huella, así que parece la huella de un archivo y no un commit.",
                "Si es una huella, decirlo al lado («huella», «sha256»). Si era un commit, buscar el hash correcto con "
                "git log."))
            continue
        deleted = next((p for p in nucleo.CONFIG.get("proyectos_borrados") or []
                        if deleted_project_mention(p, nodo["_cuerpo"])), None)
        if deleted:
            salida.append(hallazgo(
                "commitDeProyectoBorrado", nodo["id"], linea_en(nodo, inicio), "info",
                f"Cita el commit {valor}, que no se puede revisar: puede ser del repo de {deleted['raiz']}, que se borró"
                f"{deleted_since(deleted)}.",
                "No hace falta tocar nada: es un dato histórico. Si el commit es de otro repo, decirlo al lado "
                "(«del repo de …»)."))
            continue
        salida.append(hallazgo(
            "commitInexistente", nodo["id"], linea_en(nodo, inicio), "aviso",
            f"Cita el commit {valor}, que no está en ningún repo conocido ({nombres}).",
            "Buscar el hash correcto con git log y corregirlo. Si no es un commit (la huella de un archivo, por ejemplo), "
            "decirlo al lado («huella», «sha256») o sacar las comillas."))
    return salida


def sin_partir_por_la_pasada():
    import dormir
    return {nucleo.normalizar(s["nota"]): str(s.get("motivo") or "no dijo por qué")
            for s in dormir.leer(nucleo.DATOS).get("sin_partir") or []
            if isinstance(s, dict) and s.get("nota") and not s.get("espera") and not s.get("indice")}


def regla_tamano(cerebro):
    salida = []
    sola = nucleo.CONFIG.get("partir_sola")
    trabadas = sin_partir_por_la_pasada() if sola else {}
    comando = configuracion.comando()
    sola_y_lo_avisa = (f"la pasada de cada día la parte sola y lo avisa ({comando} --partir-llenas lo hace ahora): las "
                       "entradas viejas van a una nota de historia y, si no tiene, la segunda mitad a una «parte 2»")
    for nodo in cerebro.nodos:
        tokens = int(nodo["bytes"] / BYTES_POR_TOKEN)
        lineas = nodo["lineas"]
        memoria = cerebro.fuente_de[nodo["id"]].get("memoria")
        la_parte = sola and memoria and nodo["tipo"] != "indice" and not nucleo.es_archivo(nodo)
        trabada = trabadas.get(nucleo.normalizar(nodo["ruta"])) if la_parte else None
        a_mano = f'{comando} --partir "{Path(nodo["ruta"]).name}" lista sus piezas y arma el cambio sin perder un renglón.'
        if lineas <= LINEAS_READ and tokens <= TOKENS_READ:
            lleno = max(lineas / LINEAS_READ, tokens / TOKENS_READ)
            if (lleno * 100 >= (sola or configuracion.PARTIR_SOLA)["desde"] and nodo["tipo"] != "indice"
                    and memoria and not nucleo.es_archivo(nodo)):
                salida.append(hallazgo(
                    "casiLlena", nodo["id"], 1, "revisar",
                    f"Es una memoria y está al {int(lleno * 100)} % del tope de un Read (~{miles(tokens)} de "
                    f"{miles(TOKENS_READ)} tokens): si sigue creciendo, Read va a mostrar solo el principio.",
                    (f"La pasada de cada día no la pudo partir sola: {trabada}. A mano: " if trabada
                     else f"{sola_y_lo_avisa[:1].upper()}{sola_y_lo_avisa[1:]}. A mano: " if sola else "") + a_mano,
                    f"casiLlena:{Path(nodo['ruta']).name}:{int(lleno * 100) // FULLNESS_BAND}"))
            continue
        motivos = []
        if lineas > LINEAS_READ:
            motivos.append(f"{miles(lineas)} líneas (Read trae {miles(LINEAS_READ)})")
        if tokens > TOKENS_READ:
            motivos.append(f"~{miles(tokens)} tokens (el tope de Read es {miles(TOKENS_READ)})")
        if memoria:
            salida.append(hallazgo(
                "noEntraEnRead", nodo["id"], 1, "revisar" if la_parte and not trabada else "aviso",
                f'Es una memoria y no entra en un Read: {" y ".join(motivos)}. Read muestra solo el principio y avisa '
                "que la vista es parcial, así que lo último que se agregó no se ve de una.",
                f"La pasada de cada día no la pudo partir sola: {trabada}. Hay que partirla a mano: {a_mano}" if trabada
                else f"No hace falta tocarla: {sola_y_lo_avisa}." if la_parte
                else f"Pasar lo viejo a notas de archivo y dejar en esta solo lo vigente (lo decide {QUIEN}). {a_mano}",
                f"noEntraEnRead:{Path(nodo['ruta']).name}:{int(max(lineas / LINEAS_READ, tokens / TOKENS_READ) * 4)}"))
        else:
            salida.append(hallazgo(
                "noEntraEnRead", nodo["id"], 1, "info",
                f'Referencia larga: {" y ".join(motivos)}. Read la muestra por partes y avisa que la vista es parcial.',
                f"Para ir directo a lo que hace falta: {configuracion.comando()} --buscar \"tema\", "
                "que da la sección y la línea."))
    return salida


TOPE_CLAUDE_DE_SUBCARPETA = 40000


def regla_claude_de_subcarpeta(cerebro):
    raices = {nucleo.normalizar(r) for r, _ in nucleo.RAICES_PROYECTO} | {nucleo.normalizar(configuracion.carpeta_de_claude())}
    salida = []
    for nodo in cerebro.nodos:
        if Path(nodo["ruta"]).name.lower() != "claude.md" or nucleo.normalizar(Path(nodo["ruta"]).parent) in raices:
            continue
        largo = len(nodo["_cuerpo"])
        if largo > TOPE_CLAUDE_DE_SUBCARPETA:
            salida.append(hallazgo(
                "claudeLargo", nodo["id"], 1, "aviso",
                f"Es el CLAUDE.md de una subcarpeta y tiene {miles(largo)} caracteres: Claude Code lo carga cuando se "
                f"trabaja ahí y lo corta a los {miles(TOPE_CLAUDE_DE_SUBCARPETA)}, así que el final no llega.",
                "Dejar ahí lo que hace falta siempre y pasar el resto a una nota que el CLAUDE.md nombre."))
    return salida


def regla_partes(cerebro):
    familias = {}
    for nodo in cerebro.nodos:
        if not cerebro.fuente_de[nodo["id"]].get("memoria") or nodo["tipo"] == "indice" or nucleo.es_archivo(nodo):
            continue
        ruta = Path(nodo["ruta"])
        m = RE_PARTE_DE_NOTA.match(ruta.stem)
        base, numero = (m.group(1), int(m.group(2))) if m else (ruta.stem, 1)
        familias.setdefault((nucleo.normalizar(str(ruta.parent)), base.lower()), []).append((numero, nodo))
    salida = []
    for partes in familias.values():
        if len(partes) < PARTES_PARA_REVISAR or not any(numero > 1 for numero, _ in partes):
            continue
        partes.sort(key=lambda par: par[0])
        primera = partes[0][1]
        total = sum(nodo["bytes"] for _, nodo in partes)
        nombres = ", ".join(Path(nodo["ruta"]).name for _, nodo in partes[1:])
        salida.append(hallazgo(
            "notaEnPartes", primera["id"], 1, "revisar",
            f"«{primera['titulo'] or Path(primera['ruta']).stem}» ya va en {len(partes)} partes "
            f"({decimal(total / 1024)} KB entre todas; las otras son {nombres}): como las partes se cortan por lugar, "
            "lo vigente y lo que falta quedan repartidos, y quien lee solo la primera no lo ve todo.",
            f"Que la reordene el chat que trabaja ese tema (lo decide {QUIEN}): en la primera, arriba, el estado "
            "vigente y lo que falta; lo cerrado, a una historia (archivo). "
            f'{configuracion.comando()} --partir "{Path(primera["ruta"]).name}" lista sus piezas y arma el cambio sin '
            "perder un renglón.", f"notaEnPartes:{len(partes)}"))
    return salida


def linea_del_corte(ruta, tope):
    try:
        datos = Path(ruta).read_bytes()
    except OSError:
        return None
    return datos[:tope].count(b"\n") + 1 if len(datos) > tope else None


def renglones_largos(nodo):
    salida = []
    for numero, renglon in enumerate(nodo.get("_cuerpo", "").split("\n"), nodo.get("_desfase", 0) + 1):
        if (len(renglon) > LARGO_RENGLON_INDICE and renglon.lstrip()[:2] in ("- ", "* ", "+ ")
                and len(RE_ENLACE_A_NOTA.findall(renglon)) < 2):
            salida.append((len(renglon), numero))
    return sorted(salida, key=lambda par: (-par[0], par[1]))


def regla_indice(cerebro):
    salida = []
    topes = f"{LINEAS_INDICE} líneas o {BYTES_INDICE // 1000} KB"
    meta = nucleo.CONFIG.get("indice_meta_kb")
    en_kb = f"{meta:g}".replace(".", ",") if meta else ""
    for nodo in cerebro.nodos:
        if nodo["tipo"] != "indice":
            continue
        largos = renglones_largos(nodo)
        cuales = (" Los renglones más largos: " + ", ".join(f"el {n} ({letras} letras)" for letras, n in largos[:MAS_LARGOS])
                  + ".") if largos else ""
        lineas = nodo["lineas"]
        entradas = len(cerebro.listados_por_indice.get(nodo["id"], ()))
        kb = decimal(nodo["bytes"] / 1000)
        texto = (f'{Path(nodo["ruta"]).name}: {lineas} de {LINEAS_INDICE} líneas y {kb} de {BYTES_INDICE // 1000} KB, '
                 f'{entradas} entradas.')
        cortes = ([LINEAS_INDICE + 1] if lineas > LINEAS_INDICE else []) + \
                 ([linea_del_corte(nodo["ruta"], BYTES_INDICE)] if nodo["bytes"] > BYTES_INDICE else [])
        if cortes:
            linea = min((c for c in cortes if c), default=None)
            desde = f"desde la línea {linea} no lo ve" if linea else "lo de abajo no lo ve"
            salida.append(hallazgo("presupuestoIndice", nodo["id"], linea, "peligro",
                                   f"{texto} Claude solo lee las primeras {topes} al arrancar (lo que llegue antes): "
                                   f"{desde}.",
                                   f"Juntar entradas o acortar ganchos (con OK de {QUIEN}, "
                                   f"porque cambia lo que Claude ve al arrancar).{cuales}"))
        elif meta and nodo["bytes"] > meta * 1000:
            salida.append(hallazgo("presupuestoIndice", nodo["id"], None, "aviso",
                                   f"{texto} Pasó la meta de {en_kb} KB («indice_meta_kb» en config.json).",
                                   f"Pensar qué entradas se pueden juntar o acortar para volver a quedar debajo de "
                                   f"{en_kb} KB.{cuales}"))
        elif lineas >= AVISO_INDICE or (not meta and nodo["bytes"] >= AVISO_BYTES_INDICE):
            salida.append(hallazgo("presupuestoIndice", nodo["id"], None, "aviso",
                                   f"{texto} Se está acercando al tope que Claude lee al arrancar.",
                                   f"Pensar qué entradas se pueden juntar o acortar antes de llegar a {topes}.{cuales}"))
        else:
            salida.append(hallazgo("presupuestoIndice", nodo["id"], None, "info",
                                   f"{texto} Entra entero" + (f" (la meta es {en_kb} KB)." if meta else "."), ""))
        renglones = nodo.get("_cuerpo", "").split("\n")
        for letras, linea in largos:
            nota = RE_ENLACE_A_NOTA.search(renglones[linea - nodo.get("_desfase", 0) - 1])
            cual = f", el de {Path(urllib.parse.unquote(nota.group(2))).name}," if nota else ""
            salida.append(hallazgo("ganchoLargo", nodo["id"], linea, "aviso",
                                   f"Este renglón del índice{cual} tiene {letras} letras. El índice se carga entero al "
                                   f"empezar cada charla y Claude lee solo las primeras {topes}: con renglones así entran "
                                   "menos notas.",
                                   f"Dejar un gancho de hasta unas {LARGO_GANCHO} letras (qué es la nota y por dónde "
                                   "retomar) y pasar el estado y el detalle a la nota."))
    for x in cerebro.indice_roto:
        indice = cerebro.por_id.get(x["indice"])
        linea = None
        if indice:
            posicion = cerebro.lugar_roto.get((x["indice"], x["destino"].lower(), "indice"),
                                              indice["_cuerpo"].find(x["destino"]))
            linea = linea_en(indice, posicion) if posicion >= 0 else None
        salida.append(hallazgo("indiceRoto", x["indice"], linea, "peligro",
                               f'El índice apunta a {citar(x["destino"], LARGO_CITA)}, que no existe.',
                               "Sacar la línea del índice o corregir el nombre del archivo."))
    for x in cerebro.rotos:
        nota = cerebro.por_id.get(x["de"])
        if x["clase"] == "indice" or nota is None:
            continue
        posicion = cerebro.lugar_roto.get((x["de"], x["destino"].lower(), x["clase"]),
                                          nota["_cuerpo"].find(x["destino"]))
        salida.append(hallazgo("enlaceRoto", x["de"], linea_en(nota, posicion) if posicion >= 0 else None, "aviso",
                               f'Enlaza a {citar(x["destino"], LARGO_CITA)}, que no lleva a ninguna nota.',
                               "Corregir el nombre o la ruta, o sacar el enlace si esa nota ya no existe."))
    for identificador in cerebro.sin_indice:
        salida.append(hallazgo("sinIndice", identificador, None, "aviso",
                               "Es una memoria que MEMORY.md no lista: Claude no la ve al arrancar.",
                               "Sumarla al índice con una línea que diga cuándo abrirla."))
    for identificador, via in sorted(cerebro.por_enlace.items()):
        nota = cerebro.por_id.get(via)
        nombre = Path(nota["ruta"]).name if nota else via
        salida.append(hallazgo("llegaPorEnlace", identificador, None, "info",
                               f"MEMORY.md no la lista, pero se llega por {nombre}, que sí está en el índice.",
                               ""))
    return salida


def regla_ambiguas(cerebro):
    salida = []
    for x in getattr(cerebro, "ambiguos", None) or ():
        nota = cerebro.por_id.get(x.get("de"))
        if nota is None or ("grupo" in nota and es_historica(nota)):
            continue
        mencion = str(x.get("mencion") or "")
        posicion = x.get("posicion")
        linea = None
        if isinstance(posicion, int) and 0 <= posicion < len(nota["_cuerpo"]):
            linea = linea_en(nota, posicion)
        elif mencion:
            cabeza = nota.get("_cabeza", "")
            suelta = re.search(r"(?<![\w\\/.])" + re.escape(mencion), cabeza)
            en_cabeza = suelta.start() if suelta else -1
            if en_cabeza >= 0:
                linea = cabeza.count("\n", 0, en_cabeza) + 1
            else:
                posicion = nota["_cuerpo"].find(mencion)
                linea = linea_en(nota, posicion) if posicion >= 0 else None
        rutas = [cerebro.por_id[c]["ruta"] for c in x.get("candidatos") or () if c in cerebro.por_id]
        if len(rutas) == 1:
            texto = (f"Menciona {citar(mencion, LARGO_CITA)} sin ruta; la única nota con ese nombre está en otra carpeta "
                     f"({rutas[0]}), así que no la conecté.")
        else:
            cuales = ", ".join(rutas[:3]) + (f" y {len(rutas) - 3} más" if len(rutas) > 3 else "")
            texto = (f"Menciona {citar(mencion, LARGO_CITA)} sin ruta, y hay {len(rutas)} notas con ese nombre "
                     f"({cuales}).")
        salida.append(hallazgo("ambigua", nota["id"], linea, "aviso",
                               texto, "Poner la carpeta en la mención o en el mismo renglón; si es un archivo cualquiera "
                                      "con ese nombre, decirlo así («un progreso.md»)."))
    return salida


def es_floja(descripcion, nodo):
    d = sin_tildes(nucleo.limpiar_md(descripcion)).strip(" .")
    if len(d) < DESCRIPCION_MINIMA:
        return True
    nombres = {sin_tildes(nodo["slug"]).replace("-", " "), sin_tildes(Path(nodo["ruta"]).stem).replace("-", " "),
               sin_tildes(nodo["titulo"])}
    return d.replace("-", " ") in nombres


def listadas_como_archivo(cerebro):
    salida = {}
    for indice in cerebro.nodos:
        if indice["tipo"] != "indice":
            continue
        carpeta = str(Path(indice["ruta"]).parent)
        for renglon in indice["_cuerpo"].split("\n"):
            enlaces = list(RE_ENLACE_A_NOTA.finditer(renglon))
            if len(enlaces) < 2 or not nucleo.RE_ARCHIVO.search(renglon[:enlaces[0].start()]):
                continue
            for m in enlaces:
                destino = os.path.normpath(os.path.join(carpeta, urllib.parse.unquote(m.group(2))))
                identificador = cerebro.por_ruta.get(nucleo.normalizar(destino))
                if identificador:
                    salida.setdefault(identificador, Path(indice["ruta"]).name)
    return salida


def regla_datos_rotos(cerebro):
    indice = indice_principal(cerebro)
    salida = []
    error = json_roto(DESCARTADOS)
    if error:
        salida.append(hallazgo("datosRotos", indice, None, "aviso",
                               f"{DESCARTADOS} no es un JSON válido ({error}): los avisos que descartaste vuelven a salir, "
                               "y --descartar-aviso no lo va a pisar.", "Arreglarlo a mano, o borrarlo si no lo querés."))
    for carpeta in (nucleo.DATOS, nucleo.DATOS / "en-vivo"):
        for apartado in sorted(Path(carpeta).glob("*.roto-*.json")):
            original = apartado.name.split(".roto-", 1)[0] + ".json"
            salida.append(hallazgo("datosRotos", indice, None, "aviso",
                                   f"{original} estaba roto (no era un JSON válido): para no pisarlo lo guardé como "
                                   f"{apartado} y se armó uno nuevo, sin lo que tenía.",
                                   "Si tenía algo que querés conservar (por ejemplo, lo que mandaste olvidar), pasarlo a "
                                   f"mano a {original}; si no, borrar el apartado."))
    return salida


def regla_copias_de_conflicto(cerebro):
    salida = []
    for nodo in cerebro.nodos:
        original = nucleo.original_de_copia(nodo["ruta"])
        if original:
            salida.append(hallazgo(
                "copiaDeConflicto", nodo["id"], None, "aviso",
                f"Parece una copia de conflicto de {original.name}: la deja la sincronización (Obsidian Sync, Dropbox, "
                "Syncthing) cuando la nota cambió en dos equipos a la vez, y las dos quedan con el mismo nombre.",
                f"Juntar en {original.name} lo que sirva de esta copia y borrar la copia (lo decide {QUIEN})."))
    return salida


def regla_frontmatter(cerebro):
    salida = []
    de_archivo = listadas_como_archivo(cerebro)
    for nodo in cerebro.nodos:
        if not cerebro.fuente_de[nodo["id"]].get("memoria") or nodo["tipo"] == "indice":
            continue
        frontmatter = nodo.get("_frontmatter") or {}
        faltan = []
        if not frontmatter:
            salida.append(hallazgo("frontmatter", nodo["id"], 1, "aviso",
                                   "No tiene frontmatter (name, description, type): Claude no sabe de qué trata sin abrirla.",
                                   "Agregar el bloque --- con name, description y metadata.type."))
            continue
        nombre = nucleo.dato(frontmatter, "name")
        tipo = nucleo.dato(frontmatter, "type", True)
        descripcion = nucleo.dato(frontmatter, "description")
        if not nombre:
            faltan.append("name")
        if not descripcion:
            faltan.append("description")
        if not tipo:
            faltan.append("type")
        if faltan:
            salida.append(hallazgo("frontmatter", nodo["id"], 1, "aviso",
                                   f'Al frontmatter le falta {", ".join(faltan)}.',
                                   "Completarlo: la description es lo que Claude usa para decidir si abre la nota."))
        if tipo and tipo not in TIPOS_MEMORIA:
            salida.append(hallazgo("frontmatter", nodo["id"], linea_de_clave(nodo, "type"), "revisar",
                                   f"El type es {citar(tipo, LARGO_CITA)}, que no es user, feedback, project ni reference.",
                                   "Poner uno de los cuatro tipos."))
        if nombre and nombre != Path(nodo["ruta"]).stem:
            salida.append(hallazgo("frontmatter", nodo["id"], linea_de_clave(nodo, "name"), "revisar",
                                   f'El name dice {citar(nombre, LARGO_CITA)} y el archivo se llama {Path(nodo["ruta"]).name}: '
                                   "los [[enlaces]] pueden ir a parar a otro lado.",
                                   "Que el name sea igual al nombre del archivo sin .md."))
        if descripcion and es_floja(descripcion, nodo):
            salida.append(hallazgo("descripcionFloja", nodo["id"], linea_de_clave(nodo, "description"), "revisar",
                                   f"La description ({citar(descripcion, 60)}) casi no dice nada.",
                                   "Escribir en una frase qué hay adentro y cuándo conviene abrirla."))
        if not nucleo.es_archivo(nodo):
            motivo = (f'{de_archivo[nodo["id"]]} la lista en un renglón que dice «(archivo)»' if nodo["id"] in de_archivo
                      else "por cómo se llama" if RE_NOMBRE_DE_ARCHIVO.search(Path(nodo["ruta"]).stem) else "")
            if motivo:
                salida.append(hallazgo("archivoSinMarca", nodo["id"], linea_de_clave(nodo, "description"), "revisar",
                                       f"Parece una nota de archivo ({motivo}), pero ni su título ni su description lo "
                                       "dicen: en las recomendaciones compite con las notas vigentes como una más.",
                                       "Si guarda cosas viejas, empezar la description con «(archivo)». Si sigue vigente, "
                                       "no hace falta nada."))
    for identificador, (indice, gancho, _) in cerebro.ganchos.items():
        nodo = cerebro.por_id.get(identificador)
        if nodo is None or not cerebro.fuente_de[identificador].get("memoria"):
            continue
        if len(gancho) < 15:
            indice_nodo = cerebro.por_id[indice]
            salida.append(hallazgo("ganchoFlojo", indice, linea_en(indice_nodo, cerebro.ganchos[identificador][2]), "revisar",
                                   f'La línea del índice para {Path(nodo["ruta"]).name} no dice cuándo abrirla'
                                   + (" (está vacía)." if not gancho else "."),
                                   "Agregar después del enlace una frase corta con lo esencial."))
    return salida


EXPIRY_KEYS = ("vencimiento", "expires")
RE_EXPIRY_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*(Z|[+-]\d{2}:?\d{2})?)?$")


def parse_expiry(value):
    m = RE_EXPIRY_DATE.match(value.strip())
    if not m:
        return None
    year, month, day, hour, minute, second, zone = m.groups()
    try:
        moment = datetime.datetime(int(year), int(month), int(day), int(hour or 0), int(minute or 0), int(second or 0))
    except ValueError:
        return None
    if zone:
        offset = 0 if zone == "Z" else (1 if zone[0] == "+" else -1) * (int(zone[1:3]) * 60 + int(zone[-2:]))
        moment = moment.replace(tzinfo=datetime.timezone(datetime.timedelta(minutes=offset)))
    return moment, hour is not None


def rule_expiry(cerebro, ahora=None):
    ahora = datetime.datetime.now() if ahora is None else ahora
    salida = []
    for nodo in cerebro.nodos:
        frontmatter = nodo.get("_frontmatter")
        if not frontmatter:
            continue
        for clave in EXPIRY_KEYS:
            valor = nucleo.dato(frontmatter, clave).strip()
            if not valor:
                continue
            analizada = parse_expiry(valor)
            linea = linea_de_clave(nodo, clave)
            if analizada is None:
                salida.append(hallazgo("fechaInvalida", nodo["id"], linea, "aviso",
                                       f"El campo {clave} dice {citar(valor, LARGO_CITA)}, que no es una fecha AAAA-MM-DD.",
                                       "Escribirla como AAAA-MM-DD (también vale con hora: AAAA-MM-DDTHH:MM)."))
                continue
            momento, con_hora = analizada
            if momento.tzinfo is not None:
                vencida = momento < ahora.astimezone() if ahora.tzinfo is None else momento < ahora
            else:
                vencida = momento < (ahora if con_hora else ahora.replace(hour=0, minute=0, second=0, microsecond=0))
            if vencida:
                dia = momento.strftime("%Y-%m-%d")
                salida.append(hallazgo("vencida", nodo["id"], linea, "aviso",
                                       f"La nota venció el {dia} ({clave}).",
                                       "Revisarla o actualizar la fecha."))
    return salida


def cifras(texto):
    normal = sin_tildes(texto)
    salida = {}
    for m in RE_CIFRA.finditer(normal):
        if RE_CIFRA_RELATIVA.search(normal[max(0, m.start() - 12):m.start()]):
            continue
        numero = int(m.group(1))
        for palabra in m.group(2).split():
            if len(palabra) >= 4 and palabra not in PALABRAS_SIN_CIFRA:
                salida.setdefault(palabra, {}).setdefault(numero, re.sub(r"\s+", " ", texto[m.start():m.end()]))
    numeros = {int(n) for n in RE_NUMERO_SUELTO.findall(normal)}
    return salida, numeros


def regla_cifras(cerebro):
    salida = []
    for nodo in cerebro.nodos:
        if not cerebro.fuente_de[nodo["id"]].get("memoria") or nodo["tipo"] == "indice":
            continue
        descripcion = nucleo.dato(nodo.get("_frontmatter") or {}, "description")
        gancho = cerebro.ganchos.get(nodo["id"], (None, "", 0))
        de_desc = cifras(descripcion)
        de_gancho = cifras(gancho[1])
        del_cuerpo = cifras(nodo["_cuerpo"])
        avisadas = set()
        comparaciones = [("la description", de_desc, "el índice", de_gancho, False),
                         ("la description", de_desc, "el cuerpo", del_cuerpo, True),
                         ("el índice", de_gancho, "el cuerpo", del_cuerpo, True)]
        for nombre_a, (a, _), nombre_b, (b, numeros_b), pedir_unico in comparaciones:
            for palabra in sorted(set(a) & set(b)):
                if set(a[palabra]) & numeros_b or (pedir_unico and len(b[palabra]) != 1):
                    continue
                llave = (frozenset(a[palabra]), frozenset(b[palabra]))
                if llave in avisadas:
                    continue
                avisadas.add(llave)
                linea = linea_de_clave(nodo, "description") if nombre_a == "la description" else None
                dice_a = " o ".join(citar(f, LARGO_CITA) for _, f in sorted(a[palabra].items()))
                dice_b = " o ".join(citar(f, LARGO_CITA) for _, f in sorted(b[palabra].items()))
                salida.append(hallazgo(
                    "cifras", nodo["id"], linea, "revisar",
                    f"{nombre_a[0].upper()}{nombre_a[1:]} dice {dice_a} y {nombre_b} dice {dice_b}.",
                    "Revisar cuál vale y dejar el mismo número en los dos lados (puede ser lo mismo contado distinto)."))
    return salida


RE_TIEMPO_RELATIVO = re.compile(
    r"(?<![\w-])(ayer|anoche|anteayer|mañana|la semana (?:que viene|pasada|próxima)|el mes (?:que viene|pasado|próximo)"
    r"|yesterday|tomorrow|last week|next week)(?![\w-])(?!['’]s\b)", re.I)
RE_FECHA_CERCA = re.compile(r"\b\d{1,2}/\d{1,2}\b|\b20\d\d-\d\d-\d\d\b")
RE_PALABRA_DE_ANTES = re.compile(r"(\w+)\W*\Z")
NO_ES_FECHA_DESPUES_DE = {"la", "esa", "esta", "una", "de", "del", "por", "cada", "toda", "pasado", "como", "si"}
DIAS_TIEMPO_RELATIVO = 1


def regla_tiempo_relativo(cerebro, ahora=None):
    ahora = time.time() if ahora is None else ahora
    salida = []
    for nodo in cerebro.nodos:
        if not cerebro.fuente_de[nodo["id"]].get("memoria") or nodo["tipo"] == "indice" or es_historica(nodo):
            continue
        cuerpo = nodo["_cuerpo"]
        if not RE_TIEMPO_RELATIVO.search(cuerpo):
            continue
        try:
            if ahora - os.path.getmtime(nodo["ruta"]) < DIAS_TIEMPO_RELATIVO * 86400:
                continue
        except OSError:
            continue
        codigo = nucleo.tramos_de_codigo(cuerpo)
        avisados = set()
        for m in RE_TIEMPO_RELATIVO.finditer(cuerpo):
            a = cuerpo.rfind("\n", 0, m.start()) + 1
            b = cuerpo.find("\n", m.end())
            renglon = cuerpo[a:len(cuerpo) if b < 0 else b]
            parrafo = cuerpo[cuerpo.rfind("\n\n", 0, m.start()) + 1:m.start()]
            antes = RE_PALABRA_DE_ANTES.search(cuerpo[max(0, m.start() - 40):m.start()])
            day_after = m.group(1).lower() == "mañana" and cuerpo[max(0, m.start() - 7):m.start()].lower() == "pasado "
            if a in avisados or RE_FECHA_CERCA.search(renglon) or nucleo.en_codigo(codigo, m.start()) \
                    or parrafo.count("`") % 2 \
                    or (not day_after and antes and antes.group(1).lower() in NO_ES_FECHA_DESPUES_DE):
                continue
            avisados.add(a)
            salida.append(hallazgo(
                "tiempoRelativo", nodo["id"], linea_en(nodo, a), "revisar",
                f"Dice «{'pasado ' if day_after else ''}{m.group(1)}» sin fecha ({citar(renglon.strip(), LARGO_CITA)}): la nota ya tiene días y no se "
                "sabe qué día era.",
                "Cambiarlo por la fecha (por ejemplo «el 20/11»)."))
    return salida


def oraciones(cuerpo, filtro=""):
    lineas = cuerpo.split("\n")
    parrafo = []
    inicio = 0
    posicion = 0
    cercos = Cercos()
    for linea in lineas + [""]:
        s = linea.strip()
        en_codigo = bool(cercos.paso(linea))
        corta = en_codigo or not s or RE_ITEM.match(linea) or s.startswith("#")
        if corta and parrafo:
            texto = "\n".join(parrafo)
            if not filtro or filtro in texto:
                for m in RE_ORACION.finditer(texto):
                    if m.group(0).strip():
                        yield inicio + m.start(), m.group(0)
            parrafo = []
        if not en_codigo and s and not s.startswith("#"):
            if not parrafo:
                inicio = posicion
            parrafo.append(linea)
        posicion += len(linea) + 1


def probado_en(texto):
    normal = sin_tildes(texto)
    for m in RE_PROBADO.finditer(normal):
        if not RE_NEGACION_ANTES.search(normal[max(0, m.start() - 30):m.start()]):
            return m.start()
    return None


def estado_de(cerebro, identificador, cache):
    if identificador in cache:
        return cache[identificador]
    nodo = cerebro.por_id[identificador]
    cuerpo = nodo["_cuerpo"]
    normal = sin_tildes(cuerpo)
    descripcion = nucleo.dato(nodo.get("_frontmatter") or {}, "description")
    negado_en_cuerpo = RE_SIN_PROBAR.search(normal) is not None
    positivo = None
    if not negado_en_cuerpo:
        posicion = probado_en(cuerpo)
        if posicion is not None:
            positivo = linea_en(nodo, posicion)
        elif descripcion and probado_en(descripcion) is not None:
            positivo = linea_de_clave(nodo, "description")
    negada_desc = (bool(descripcion) and RE_SIN_PROBAR.search(sin_tildes(descripcion)) is not None
                   and probado_en(descripcion) is None)
    cache[identificador] = (positivo, negada_desc)
    return cache[identificador]


def regla_probado(cerebro):
    salida = []
    cache = {}
    vistos = set()
    for nodo in cerebro.nodos:
        origen = nodo["id"]
        if nodo["tipo"] == "handoff" or es_historica(nodo) or "[[" not in nodo["_cuerpo"]:
            continue
        if not RE_PRUEBA_RAPIDA.search(nodo["_cuerpo"]):
            continue
        for inicio, oracion in oraciones(nodo["_cuerpo"], "[["):
            if "[[" not in oracion:
                continue
            normal = sin_tildes(oracion)
            negada = RE_SIN_PROBAR.search(normal) is not None
            positiva = probado_en(oracion) is not None
            if negada == positiva:
                continue
            for m in nucleo.RE_WIKI.finditer(oracion):
                destino, _ = cerebro.resolver_wiki(origen, m.group(1).strip())
                if not destino or destino == origen or (origen, destino) in vistos:
                    continue
                positivo, negada_desc = estado_de(cerebro, destino, cache)
                nombre = Path(cerebro.por_id[destino]["ruta"]).name
                if negada and positivo:
                    vistos.add((origen, destino))
                    salida.append(hallazgo(
                        "probadoOSinProbar", origen, linea_en(nodo, inicio), "revisar",
                        f"Dice que {nombre} está sin probar, pero esa nota dice que se probó (línea {positivo}).",
                        "Revisar cuál vale y actualizar la que quedó vieja."))
                elif positiva and negada_desc:
                    vistos.add((origen, destino))
                    salida.append(hallazgo(
                        "probadoOSinProbar", destino, linea_de_clave(cerebro.por_id[destino], "description"), "revisar",
                        f'Su description dice que falta probar, pero {Path(nodo["ruta"]).name}:{linea_en(nodo, inicio)} '
                        "dice que se probó.",
                        "Revisar cuál vale y actualizar la que quedó vieja."))
    return salida


def palabras_utiles(texto):
    import buscador
    return {t for t in buscador.terminos(texto) if len(t) >= 3 and not (t.isdigit() and len(t) < 4)}


def commits_recientes(repos, dias=DIAS_RESUELTO):
    def leer(repo):
        crudo = correr_git(repo, ["log", f"--since={dias}.days", "--format=%x01%h%x02%ct%x02%B%x03", "--name-only",
                                  "--diff-merges=first-parent"], espera=15)
        salida = []
        for bloque in (crudo or "").split("\x01")[1:]:
            cabeza, _, nombres = bloque.partition("\x03")
            partes = cabeza.split("\x02", 2)
            if len(partes) != 3 or not partes[1].isdecimal():
                continue
            mensaje = partes[2].strip()
            asunto = mensaje.split("\n", 1)[0].strip()
            touched = {nucleo.normalizar(os.path.join(repo, n.strip())) for n in nombres.split("\n") if n.strip()}
            salida.append({"repo": repo, "sha": partes[0], "tiempo": int(partes[1]), "asunto": asunto, "mensaje": mensaje,
                           "palabras": palabras_utiles(mensaje), "delAsunto": palabras_utiles(asunto), "tocados": touched,
                           "nombres": {os.path.basename(t).lower() for t in touched}})
        return salida

    return [c for lista in en_paralelo([lambda r=r: leer(r) for r in repos], espera=20) for c in (lista or [])]


def codigo_nombrado(texto):
    import buscador
    return {c[0] for c in map(buscador.cita_de_codigo, buscador.code_mentions(texto)) if c}


def frases_sin_tocar(mensaje):
    return [palabras_utiles(frase) for frase in RE_FRASE_COMMIT.split(mensaje) if RE_SIN_TOCAR.search(sin_tildes(frase))]


def deja_sin_tocar(mensaje, propias, frases=None):
    return any(len(palabras & propias) >= 2 for palabras in (frases_sin_tocar(mensaje) if frases is None else frases))


def sangria_de(renglon):
    return len(renglon) - len(renglon.lstrip())


def item_de(renglones, i, desde, hasta):
    propia = sangria_de(renglones[i])
    j = i
    while not RE_ITEM.match(renglones[j]) or (j < i and sangria_de(renglones[j]) >= propia):
        if j < i and not RE_ITEM.match(renglones[j]) and sangria_de(renglones[j]) < propia:
            return None
        j -= 1
        if j < desde:
            return None
    sangria = sangria_de(renglones[j])
    k = j
    while k < min(hasta, j + LINEAS_DE_ITEM_RESUELTO) and sangria_de(renglones[k + 1]) > sangria:
        k += 1
    return j, k


def dice_un_problema(normal):
    queja = RE_BIEN.sub(" ", normal)
    if not RE_PROBLEMA.search(queja):
        return False
    if RE_ROTULO_DE_HALLAZGO.search(normal):
        return True
    return not RE_A_PROPOSITO.search(normal) and bool(RE_PROBLEMA.search(RE_DESCRIBE.sub(" ", queja)))


def problemas_de(nodo):
    renglones = nodo["_cuerpo"].split("\n")
    posiciones, desde, hasta = [], [], [0] * len(renglones)
    posicion = comienzo = 0
    for i, renglon in enumerate(renglones):
        posiciones.append(posicion)
        posicion += len(renglon) + 1
        if not renglon.strip():
            comienzo = i + 1
        desde.append(comienzo)
    fin = len(renglones) - 1
    for i in range(len(renglones) - 1, -1, -1):
        if not renglones[i].strip():
            fin = i - 1
        hasta[i] = fin
    salida = []
    for i, renglon in enumerate(renglones):
        normal = sin_tildes(renglon)
        if not dice_un_problema(normal) or RE_RESUELTO.search(normal):
            continue
        a, b = max(desde[i], i - VENTANA_RESUELTO), min(hasta[i], i + VENTANA_RESUELTO)
        cerca = renglones[a:b + 1]
        item = item_de(renglones, i, desde[i], hasta[i])
        if item:
            cerca = cerca + renglones[item[0]:item[1] + 1]
        if RE_RESUELTO_CERCA.search(sin_tildes(" ".join(cerca))):
            continue
        vecinos = 0 if renglon.lstrip().startswith("|") else VECINOS_RESUELTO
        a, b = max(desde[i], i - vecinos), min(hasta[i], i + vecinos)
        if RE_ITEM.match(renglon):
            sangria = len(renglon) - len(renglon.lstrip())
            while b < min(hasta[i], i + LINEAS_DE_ITEM) and len(renglones[b + 1]) - len(renglones[b + 1].lstrip()) > sangria:
                b += 1
        salida.append({"linea": linea_en(nodo, posiciones[i]), "renglon": renglon.strip(),
                       "contexto": " ".join(renglones[a:b + 1]), "bloque": desde[i]})
    return salida


def repo_head(repo):
    return (correr_git(repo, ["rev-parse", "HEAD"]) or "").strip()


def read_history(section):
    entries = leer_objeto_json(CACHE_HISTORY).get(section)
    return entries if isinstance(entries, dict) else {}


def save_history(section, entries):
    if not entries:
        return
    with HISTORY_LOCK:
        data = leer_objeto_json(CACHE_HISTORY)
        previous = data.get(section)
        merged = dict(previous) if isinstance(previous, dict) else {}
        for key, entry in entries.items():
            old = merged.get(key)
            if "lines" in entry and isinstance(old, dict) and old.get("stamp") == entry["stamp"]:
                entry = {"stamp": entry["stamp"], "lines": dict(old["lines"], **entry["lines"])}
            merged[key] = entry
        data[section] = merged
        try:
            permisos.crear(CACHE_HISTORY.parent)
            escribir_atomico(CACHE_HISTORY, json.dumps(data, separators=(",", ":")))
        except OSError:
            pass


class BlameCache:
    def __init__(self, repos):
        self.stored = read_history("blame")
        self.heads = {repo: repo_head(repo) for repo in sorted(set(repos))}
        self.fresh = {}

    def lines(self, repo, note, wanted):
        try:
            status = os.stat(note)
        except OSError:
            return culpa_de_lineas(repo, note, wanted)
        stamp = [self.heads.get(repo), status.st_mtime_ns, status.st_size]
        key = f"{repo}|{note}"
        entry = self.stored.get(key)
        known = entry["lines"] if stamp[0] and isinstance(entry, dict) and entry.get("stamp") == stamp else {}
        missing = [n for n in wanted if str(n) not in known]
        found = culpa_de_lineas(repo, note, missing) if missing else {}
        lines = dict(known, **{str(n): list(value) for n, value in found.items()})
        if stamp[0] and found:
            self.fresh[key] = {"stamp": stamp, "lines": lines}
        return {n: tuple(lines[str(n)]) for n in wanted if str(n) in lines}

    def save(self):
        save_history("blame", self.fresh)


def cached_commits_by_file(repo, relative_paths, head, **options):
    signature = [head, hashlib.sha1("\n".join(sorted(relative_paths)).encode("utf-8")).hexdigest()]
    key = f'{repo}|{"short" if options.get("corto") else "full"}'
    entry = read_history("log").get(key)
    if head and isinstance(entry, dict) and entry.get("stamp") == signature:
        return {path: [tuple(commit) for commit in commits] for path, commits in entry["files"].items()}
    found = commits_por_archivo(repo, relative_paths, **options)
    if found is not None and head and relative_paths:
        save_history("log", {key: {"stamp": signature, "files": found}})
    return found


def culpas_de_renglones(pedidos, repos):
    por_repo = {(repo_de(ruta, repos), ruta): lineas for ruta, lineas in pedidos.items() if repo_de(ruta, repos)}
    claves = sorted(por_repo)
    blame = BlameCache(repo for repo, _ in claves)
    culpas = en_paralelo([lambda c=c: blame.lines(c[0], c[1], por_repo[c]) for c in claves], espera=BLAME_WAIT + 5)
    blame.save()
    salida = {}
    for (repo, ruta), culpa in zip(claves, culpas):
        for n, (sha, tiempo) in (culpa or {}).items():
            if sha != SHA_VACIO and tiempo:
                salida[(ruta, n)] = (repo, sha, tiempo)
    return salida


def fechas_de_renglones(pedidos, repos):
    fechas = {}
    for ruta, lineas in pedidos.items():
        if not repo_de(ruta, repos) and proyectos_de_memoria(ruta):
            try:
                tiempo = os.path.getmtime(ruta)
            except OSError:
                continue
            for n in lineas:
                fechas[(ruta, n)] = tiempo
    fechas.update({clave: tiempo for clave, (_, _, tiempo) in culpas_de_renglones(pedidos, repos).items()})
    return fechas


def citas_de_antes(pedidos, guardado, espera=20):
    salida = {}
    for repo in sorted({r for r, _, _ in pedidos}):
        faltan = [k for k in sorted(pedidos) if k[0] == repo and any(f"{repo}|{k[1]}|{k[2]}|{c}" not in guardado
                                                                        for c in pedidos[k])]
        textos = {}
        if faltan:
            try:
                proceso = procesos.correr(["git", "-C", repo, "cat-file", "--batch"], timeout=espera,
                                          input="".join(f"{sha}^:{rel}\n" for _, sha, rel in faltan).encode("utf-8"),
                                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                crudo = proceso.stdout if proceso.returncode == 0 else b""
            except (OSError, subprocess.SubprocessError):
                crudo = b""
            posicion = 0
            for clave in faltan if crudo else ():
                fin = crudo.find(b"\n", posicion)
                partes = crudo[posicion:fin].split()
                posicion = fin + 1
                if len(partes) == 3 and partes[2].isdigit():
                    largo = int(partes[2])
                    textos[clave] = crudo[posicion:posicion + largo].decode("utf-8", "replace")
                    posicion += largo + 1
                else:
                    textos[clave] = ""
        for clave in (k for k in pedidos if k[0] == repo):
            for cita in pedidos[clave]:
                llave = f"{repo}|{clave[1]}|{clave[2]}|{cita}"
                if llave not in guardado and clave in textos:
                    guardado[llave] = cita in textos[clave]
                if llave in guardado:
                    salida[(clave, cita)] = guardado[llave]
    return salida


def regla_resuelto(cerebro, repos=None):
    repos = repos_conocidos() if repos is None else list(repos)
    candidatos = {}
    for nodo in cerebro.nodos:
        if nodo["tipo"] == "handoff" or es_historica(nodo) or nodo["grupo"] in GRUPOS_ANCLAS_RESUMIDAS:
            continue
        problemas = problemas_de(nodo)
        if problemas:
            candidatos[nodo["ruta"]] = (nodo, problemas)
    commits = commits_recientes(repos) if candidatos and repos else []
    if not commits:
        if candidatos and repos and not any(correr_git(r, ["rev-parse", "--git-dir"]) for r in repos):
            return [hallazgo("yaResuelto", indice_principal(cerebro), None, "info",
                             "No pude leer los commits: git no respondió en ningún repo, así que no revisé si los problemas "
                             "anotados ya están resueltos.", "Ver que git esté instalado y en el PATH.")]
        return []
    veces = {}
    for c in commits:
        for palabra in c["palabras"]:
            veces[palabra] = veces.get(palabra, 0) + 1
    rare_index = {}
    for position, c in enumerate(commits):
        for palabra in c["palabras"]:
            if veces[palabra] <= PALABRA_RARA:
                rare_index.setdefault(palabra, []).append(position)
    fechas = fechas_de_renglones({ruta: [p["linea"] for p in lista] for ruta, (_, lista) in candidatos.items()}, repos)
    quietas = {}
    salida = []
    for ruta, (nodo, problemas) in candidatos.items():
        clave = nucleo.normalizar(ruta)
        repo = repo_de(ruta, repos)
        mejores = {}
        for p in problemas:
            fecha = fechas.get((ruta, p["linea"]))
            if not fecha:
                continue
            propias, del_renglon = palabras_utiles(p["contexto"]), palabras_utiles(p["renglon"])
            nombrados = codigo_nombrado(p["contexto"])
            for c in [commits[i] for i in sorted({i for w in propias for i in rare_index.get(w, ())})]:
                if c["tiempo"] <= fecha or clave in c["tocados"] or (repo and c["repo"] != repo):
                    continue
                if nombrados and not nombrados & c["nombres"]:
                    continue
                comunes = propias & c["palabras"]
                raras = [w for w in comunes if veces[w] <= PALABRA_RARA]
                if not raras or not comunes & del_renglon or not propias & c["delAsunto"]:
                    continue
                puntaje = sum(math.log(len(commits) / veces[w]) for w in comunes)
                if len(raras) < RARAS_EN_COMUN and puntaje < PUNTAJE_CON_UNA_RARA:
                    continue
                if puntaje < PUNTAJE_RESUELTO or puntaje <= mejores.get(p["bloque"], (0.0,))[0]:
                    continue
                mensaje = c.get("mensaje", "")
                if mensaje not in quietas:
                    quietas[mensaje] = frases_sin_tocar(mensaje)
                if not deja_sin_tocar(mensaje, propias, quietas[mensaje]):
                    mejores[p["bloque"]] = (puntaje, p, c)
        for _, p, c in sorted(mejores.values(), key=lambda x: x[1]["linea"]):
            asunto = citar(c["asunto"].replace(". ", "; "), LARGO_CITA)
            renglon = citar(p["renglon"].replace("**", ""), LARGO_CITA)
            salida.append(hallazgo(
                "yaResuelto", nodo["id"], p["linea"], "revisar",
                f'Puede que ya esté resuelto: el commit {c["sha"]} ({dia(c["tiempo"])}) {asunto} es posterior a este '
                f"renglón y toca lo mismo. El renglón dice {renglon}.",
                f"Comprobar en el código si quedó resuelto y, si es así, actualizar la nota (lo decide {QUIEN})."))
    return salida


def alcance(cerebro):
    salidas = {}
    for de, a in cerebro.fuertes:
        salidas.setdefault(de, []).append(a)
    raices = [n["id"] for n in cerebro.nodos if n["tipo"] in ("indice", "instrucciones")]
    saltos = {r: 0 for r in raices}
    frente = list(raices)
    while frente:
        siguiente = []
        for actual in frente:
            for vecino in salidas.get(actual, ()):
                if vecino not in saltos:
                    saltos[vecino] = saltos[actual] + 1
                    siguiente.append(vecino)
        frente = siguiente
    return saltos


def regla_huerfanas(cerebro, saltos):
    con_entrada = {a for (de, a) in cerebro.fuertes if de != a} | set(cerebro.sin_indice)
    salida = []
    cuentan = [n for n in cerebro.nodos if cerebro.fuente_de[n["id"]].get("huerfanas", True)]
    inalcanzables = [n for n in cuentan if n["id"] not in saltos]
    for nodo in inalcanzables:
        if nodo["tipo"] in ("indice", "instrucciones", "handoff") or nodo["id"] in con_entrada:
            continue
        salida.append(hallazgo(
            "huerfanaReal", nodo["id"], None, "aviso",
            "Ninguna nota la nombra y no se llega a ella desde MEMORY.md ni desde los CLAUDE.md: "
            "Claude no la va a encontrar sola.",
            "Nombrarla desde la nota o el LEEME que trata ese tema, o sumarla al índice si es memoria."))
    if inalcanzables:
        handoffs = sum(1 for n in inalcanzables if n["tipo"] == "handoff")
        salida.append(hallazgo(
            "alcance", indice_principal(cerebro), None, "info",
            f"{len(inalcanzables)} de {len(cuentan)} notas no se alcanzan siguiendo enlaces desde MEMORY.md "
            "y los CLAUDE.md" + (f" ({handoffs} son handoffs)" if handoffs else "") + ".",
            ""))
    return salida


def proyectos_de_memoria(ruta_nota):
    carpeta = os.path.realpath(os.path.dirname(ruta_nota))
    return [p.parent.name for p in Path(carpeta).parent.parent.glob("*/memory") if os.path.realpath(p) == carpeta]


def regla_repite_claude(cerebro):
    import parecidas
    cerebro.repite_claude = parecidas.repite_claude(cerebro)
    salida = []
    for r in cerebro.repite_claude:
        instrucciones = cerebro.por_id[r["instrucciones"]]
        proyectos = proyectos_de_memoria(cerebro.por_id[r["nota"]]["ruta"])
        repetido = (f'El {round(r["parte"] * 100)} % de su texto ({r["palabras"]} de {r["total"]} palabras) ya está en '
                    f'{instrucciones["ruta"]}. El tramo más largo ({r["largo"]} palabras) está en '
                    f'{Path(instrucciones["ruta"]).name}:{r["lineaInstrucciones"]}: {citar(r["pasaje"])}.')
        if len(proyectos) > 1:
            salida.append(hallazgo(
                "repiteClaude", r["nota"], r["linea"], "info",
                f"{repetido} Esta memoria la comparten chats que arrancan en {len(proyectos)} carpetas distintas, "
                "y los que no arrancan ahí no cargan ese CLAUDE.md: la repetición les sirve.",
                ""))
        else:
            salida.append(hallazgo(
                "repiteClaude", r["nota"], r["linea"], "aviso",
                f"{repetido} Claude ya carga ese CLAUDE.md en cada chat.",
                f"Si la repetición no es a propósito, dejar en la nota solo lo que agrega y remitir a CLAUDE.md "
                f"(lo decide {QUIEN})."))
    return salida


def regla_memorias_parecidas(cerebro):
    salida = []
    for par in getattr(cerebro, "memorias_parecidas", []):
        if par.get("partesDe"):
            salida.append(hallazgo(
                "memoriasParecidas", par["a"], None, "info",
                f'Se parece a {Path(cerebro.por_id[par["b"]]["ruta"]).name}, pero son partes de la misma memoria '
                f'({par["partesDe"]}), partidas a propósito.', ""))
            continue
        if par.get("hermanas") == "plantilla":
            salida.append(hallazgo(
                "memoriasParecidas", par["a"], None, "info",
                f'Se parece a {Path(cerebro.por_id[par["b"]]["ruta"]).name}, pero las dos llevan número (partes o '
                "listas de una serie): no hace falta fusionarlas.", ""))
            continue
        salida.append(hallazgo(
            "memoriasParecidas", par["a"], None, "revisar",
            f'Se parece a {Path(cerebro.por_id[par["b"]]["ruta"]).name} ({decimal(par["puntaje"], 2)}) '
            f'y ninguna nombra a la otra; comparten {", ".join(par["comparten"])}.',
            "Ver si es la misma memoria partida en dos: fusionarlas o, si son temas distintos, que una nombre a la otra.",
            f'memoriasParecidas:{Path(cerebro.por_id[par["b"]]["ruta"]).name.lower()}'))
    return salida


def correr_git(repo, argumentos, espera=5.0, entrada=None):
    try:
        proceso = procesos.correr(["git", "-C", repo] + argumentos, timeout=espera, input=entrada, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        GIT_TIMEOUTS.add(str(repo))
        return None
    except (OSError, subprocess.SubprocessError):
        return None
    return proceso.stdout if proceso.returncode == 0 else None


def en_paralelo(tareas, espera=6.0):
    resultados = [None] * len(tareas)

    def correr(i, tarea):
        try:
            resultados[i] = tarea()
        except Exception:
            resultados[i] = None

    hilos = [threading.Thread(target=correr, args=(i, t), daemon=True) for i, t in enumerate(tareas)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(espera)
    return resultados


def repo_de(ruta, repos):
    clave = nucleo.normalizar(ruta)
    for repo in repos:
        if clave.startswith(f"{nucleo.normalizar(repo)}\\"):
            return repo
    return None


def dia(tiempo):
    d = datetime.datetime.fromtimestamp(tiempo)
    return f"{d.day}/{d.month}"


def fecha_y_hora(tiempo):
    return datetime.datetime.fromtimestamp(tiempo).strftime("%Y-%m-%d %H:%M")


def sin_blancos(texto):
    return texto.replace(" ", "").replace("\t", "").replace("\r", "")


def raices_de_codigo(base):
    return next((p["codigo"] for p in CODIGO if p["alias"] == base), [])


class Codigo:
    def __init__(self):
        self.indices = {}
        self.archivos = {}
        self.de_git = {}

    def seguidas(self, raiz):
        if raiz not in self.de_git:
            salida = correr_git(raiz, ["ls-files", "-z"], espera=30)
            self.de_git[raiz] = None if salida is None else {
                nucleo.normalizar(os.path.join(raiz, r)) for r in salida.split("\0") if r}
        return self.de_git[raiz]

    def por_nombres(self, lista, buscados):
        con_todos = []
        for ruta in lista:
            datos = self.archivo(ruta)
            if datos and all(self.aparece(datos, busqueda, 1, datos["total"]) for _, busqueda in buscados):
                con_todos.append(ruta)
        return con_todos if len(con_todos) == 1 else lista

    def solo_las_de_git(self, base, lista):
        conjuntos = [self.seguidas(raiz["ruta"]) for raiz in raices_de_codigo(base)]
        if any(c is None for c in conjuntos):
            return lista
        seguidas = [r for r in lista if any(nucleo.normalizar(r) in c for c in conjuntos)]
        return seguidas if len(seguidas) == 1 else lista

    def indice(self, base):
        if base not in self.indices:
            indice = {}
            for raiz in raices_de_codigo(base):
                for carpeta, subcarpetas, archivos in os.walk(raiz["ruta"]):
                    subcarpetas[:] = [s for s in subcarpetas if s.lower() not in PODA_CODIGO and not nucleo.carpeta_podada(s)
                                      and not nucleo.ignored_by_file(os.path.join(carpeta, s), True)]
                    for nombre in archivos:
                        if os.path.splitext(nombre)[1].lower() in EXTENSIONES_ANCLA and not nucleo.ignored_by_file(
                                os.path.join(carpeta, nombre)):
                            indice.setdefault(nombre.lower(), []).append(os.path.join(carpeta, nombre))
            self.indices[base] = indice
        return self.indices[base]

    def resolver(self, base, carpeta, nombre, ext, contexto, nota_ruta, antes=()):
        archivo = (f"{nombre}.{ext}").lower()
        lista = self.indice(base).get(archivo, [])
        if len(lista) > 1 and carpeta:
            limpia = carpeta.replace("/", "\\").strip("\\").lower()
            variantes = [limpia] + [f'{" ".join(antes[-i:]).lower()} {limpia}' for i in range(1, len(antes) + 1)]
            mejor = []
            for variante in variantes:
                sufijo = "\\" + variante + "\\" + archivo
                filtradas = [r for r in lista if nucleo.normalizar(r).endswith(sufijo)]
                if len(filtradas) == 1:
                    mejor = filtradas
                    break
                if filtradas and (not mejor or len(filtradas) < len(mejor)):
                    mejor = filtradas
            lista = mejor
        raices = raices_de_codigo(base)
        if len(lista) > 1 and len(raices) > 1:
            nota = nucleo.normalizar(nota_ruta)
            for raiz in raices:
                base_raiz = f'{nucleo.normalizar(raiz["ruta"])}\\'
                if nota.startswith(base_raiz):
                    propias = [r for r in lista if nucleo.normalizar(r).startswith(base_raiz)]
                    lista = propias or lista
        if len(lista) > 1 and len(raices) > 1:
            marcadas = [r for r in lista for raiz in raices if raiz["marca"] and raiz["marca"].search(contexto)
                        and nucleo.normalizar(r).startswith(f'{nucleo.normalizar(raiz["ruta"])}\\')]
            lista = marcadas or lista
        if len(lista) > 1:
            lista = self.solo_las_de_git(base, lista)
        return lista

    def archivo(self, ruta):
        if ruta not in self.archivos:
            try:
                with open(ruta, "rb") as f:
                    texto = decode_source(f.read())
            except OSError:
                self.archivos[ruta] = None
                return None
            lineas = texto.split("\n")
            total = len(lineas) - 1 if texto.endswith("\n") else len(lineas)
            self.archivos[ruta] = {"texto": texto, "lineas": lineas, "total": total, "compacto": None,
                                   "ext": os.path.splitext(ruta)[1][1:].lower()}
        return self.archivos[ruta]

    def compacto(self, datos):
        if datos["compacto"] is None:
            datos["compacto"] = sin_blancos(datos["texto"])
        return datos["compacto"]

    def aparece(self, datos, busqueda, desde, hasta):
        a = max(0, desde - 1)
        b = min(len(datos["lineas"]), hasta)
        if a >= b:
            return False
        whole = a == 0 and b == len(datos["lineas"])
        if busqueda[0] == "palabra":
            text = datos["texto"] if whole else "\n".join(datos["lineas"][a:b])
            return next(self.buscar_todas(text, busqueda[1], True), None) is not None
        return busqueda[1] in (self.compacto(datos) if whole else sin_blancos("\n".join(datos["lineas"][a:b])))

    @staticmethod
    def llaves(linea):
        limpia = RE_LITERALES_CS.sub("", linea)
        return [c for c in limpia if c in "{}"]

    @staticmethod
    def sangria(linea):
        return len(linea.expandtabs(4)) - len(linea.expandtabs(4).lstrip())

    def fin_por_sangria(self, lineas, desde, tope):
        base = self.sangria(lineas[desde - 1])
        fin = None
        for numero in range(desde + 1, min(len(lineas), desde + tope) + 1):
            linea = lineas[numero - 1]
            if not linea.strip() or linea.lstrip().startswith("#"):
                continue
            if self.sangria(linea) <= base:
                break
            fin = numero
        return fin

    def encierra_por_sangria(self, lineas, declaracion, objetivo):
        base = self.sangria(lineas[declaracion - 1])
        for numero in range(declaracion + 1, objetivo + 1):
            linea = lineas[numero - 1]
            if linea.strip() and not linea.lstrip().startswith("#") and self.sangria(linea) <= base:
                return False
        return objetivo > declaracion

    def fin_de_bloque(self, datos, desde, tope=TOPE_BLOQUE):
        if datos.get("ext") == "py":
            return self.fin_por_sangria(datos["lineas"], desde, tope)
        lineas = datos["lineas"]
        profundidad = 0
        abierto = False
        for numero in range(desde, min(len(lineas), desde + tope) + 1):
            for llave in self.llaves(lineas[numero - 1]):
                profundidad += 1 if llave == "{" else -1
                abierto = abierto or llave == "{"
                if abierto and profundidad <= 0:
                    return numero
            if not abierto and self.sin_cuerpo(lineas[numero - 1], numero - desde):
                return None
        return None

    def encierra(self, datos, declaracion, objetivo):
        if datos.get("ext") == "py":
            return self.encierra_por_sangria(datos["lineas"], declaracion, objetivo)
        lineas = datos["lineas"]
        caso = RE_CASE.match(lineas[declaracion - 1])
        if caso:
            sangria = len(caso.group(1).expandtabs(4))
            solo_casos = True
            for numero in range(declaracion + 1, objetivo):
                linea = lineas[numero - 1]
                limpia = linea.strip()
                if not limpia:
                    continue
                if solo_casos and RE_CASE.match(linea):
                    continue
                solo_casos = False
                if len(linea.expandtabs(4)) - len(linea.expandtabs(4).lstrip()) <= sangria and not limpia.startswith("{"):
                    return False
            return True
        profundidad = 0
        abierto = False
        for numero in range(declaracion, objetivo):
            for llave in self.llaves(lineas[numero - 1]):
                profundidad += 1 if llave == "{" else -1
                abierto = abierto or llave == "{"
                if abierto and profundidad <= 0:
                    return False
            if not abierto and self.sin_cuerpo(lineas[numero - 1], numero - declaracion):
                return False
        return abierto and profundidad > 0

    @staticmethod
    def sin_cuerpo(linea, desde_la_firma):
        return desde_la_firma >= LINEAS_DE_FIRMA or ";" in RE_LITERALES_CS.sub("", linea) or "=>" in linea

    @staticmethod
    def declarado(linea, ext):
        m = (RE_DECLARACION if ext == "cs" else RE_DECLARACION_PY if ext == "py" else RE_DECLARACION_OTRAS).match(linea)
        if not m:
            return None
        if ext == "cs":
            return next(g for g in m.groups() if g), bool(m.group(1) or m.group(3))
        if ext == "py":
            return m.group(1) or m.group(2), bool(m.group(1))
        return next(g for g in m.groups() if g), m.group(2) is None

    def declara(self, linea, palabra, ext="cs"):
        if palabra not in linea:
            return False
        declarado = self.declarado(linea, ext)
        if declarado:
            return declarado[0] == palabra
        return ext != "py" and bool(RE_CASE.match(linea)) and next(self.buscar_todas(linea, palabra, True), None) is not None

    def declarada_arriba(self, datos, busqueda, desde):
        lineas = datos["lineas"]
        if busqueda[0] != "palabra" or not 1 <= desde <= len(lineas):
            return False
        for numero in range(desde, max(0, desde - TOPE_DECLARACION), -1):
            if self.declara(lineas[numero - 1], busqueda[1], datos.get("ext", "cs")):
                return self.encierra(datos, numero, desde)
        return False

    def en_metodo_citado(self, datos, busqueda, desde, hasta):
        lineas = datos["lineas"]
        if not 1 <= desde <= len(lineas):
            return False
        declarado = self.declarado(lineas[desde - 1], datos.get("ext", "cs"))
        if not declarado or not declarado[1]:
            return False
        fin = self.fin_de_bloque(datos, desde)
        return bool(fin) and fin > hasta + VENTANA_ANCLA and self.aparece(datos, busqueda, desde, fin)

    def ubicaciones(self, datos, busqueda, tope=5000):
        llave = busqueda
        cache = datos.setdefault("ubicaciones", {})
        if llave in cache:
            return cache[llave]
        if busqueda[0] == "palabra":
            texto = datos["texto"]
            posiciones = self.buscar_todas(texto, busqueda[1], True)
        else:
            texto = self.compacto(datos)
            posiciones = self.buscar_todas(texto, busqueda[1], False)
        salida = []
        linea = 1
        anterior = 0
        for posicion in posiciones:
            linea += texto.count("\n", anterior, posicion)
            anterior = posicion
            salida.append(linea)
            if len(salida) >= tope:
                break
        cache[llave] = salida
        return salida

    def safe_places(self, datos, crudo, busqueda, encontradas):
        lineas = datos["lineas"]
        exact = exact_text(crudo)
        if busqueda[0] == "palabra":
            exacts = [n for n in encontradas if 1 <= n <= len(lineas)
                      and next(self.buscar_todas(lineas[n - 1], exact, True), None) is not None]
            declaring = [n for n in exacts if self.declara(lineas[n - 1], busqueda[1], datos.get("ext", "cs"))]
            return declaring if len(declaring) == 1 else exacts
        return [n for n in encontradas if 1 <= n <= len(lineas) and exact in sin_blancos(lineas[n - 1])]

    @staticmethod
    def buscar_todas(texto, trozo, palabra_entera):
        largo = len(trozo)
        total = len(texto)
        i = texto.find(trozo)
        while i >= 0:
            if not palabra_entera:
                yield i
            else:
                antes = texto[i - 1] if i else " "
                despues = texto[i + largo] if i + largo < total else " "
                if not (antes.isalnum() or antes == "_") and not (despues.isalnum() or despues == "_"):
                    yield i
            i = texto.find(trozo, i + 1)


def que_buscar(crudo):
    if len(crudo) < 4 or RE_ANCLA.search(crudo) or crudo.startswith(":") or "\\" in crudo or "/" in crudo:
        return None
    if "..." in crudo or "…" in crudo or RE_EXT_ARCHIVO.search(crudo):
        return None
    if RE_HASH.match(crudo) and re.search(r"[a-f]", crudo) and re.search(r"\d", crudo):
        return None
    if crudo.isdigit():
        return ("palabra", crudo)
    m = re.match(r"^\[([A-Za-z_]\w*)\]$", crudo)
    if m:
        return ("palabra", f"[{m.group(1)}") if len(m.group(1)) >= 3 else None
    m = RE_IDENTIFICADOR.match(crudo)
    if m:
        partes = m.group(1).split(".")
        palabra = partes[-1] if len(partes[-1]) >= 4 else m.group(1)
        if len(palabra) < 4 or palabra.lower() in PALABRAS_CSHARP or palabra.lower() in PALABRAS_OTRAS:
            return None
        return ("palabra", palabra)
    if RE_PUNTUACION_CODIGO.search(crudo):
        compacto = re.sub(r"\s+", "", crudo)
        return ("trozo", compacto) if len(compacto) >= 6 else None
    return None


def exact_text(crudo):
    m = RE_IDENTIFICADOR.match(crudo)
    return m.group(1) if m else re.sub(r"\s+", "", crudo)


def buscables(texto, desde, hasta):
    salida = []
    for m in RE_BACKTICK.finditer(texto, desde, hasta):
        busqueda = que_buscar(m.group(1).strip())
        if busqueda:
            salida.append((m.start(), m.end(), m.group(1).strip(), busqueda))
    return salida


def es_prosa(linea):
    s = linea.strip()
    return bool(s) and not s.startswith(("|", "#", "```", "~~~", ">")) and not RE_ITEM.match(linea)


def contexto_de(cuerpo, a, b):
    if buscables(cuerpo, a, b) or not es_prosa(cuerpo[a:b]):
        return a, b
    inicio, fin = a, b
    if a > 0:
        p = cuerpo.rfind("\n", 0, a - 1) + 1
        anterior = cuerpo[p:a - 1]
        if es_prosa(anterior) and not anterior.rstrip().endswith(FINALES_DE_ORACION):
            corte = max(anterior.rfind(". "), anterior.rfind("; "))
            inicio = p + corte + 2 if corte >= 0 else p
    if b < len(cuerpo) and not cuerpo[a:b].rstrip().endswith(FINALES_DE_ORACION):
        q = cuerpo.find("\n", b + 1)
        q = len(cuerpo) if q < 0 else q
        siguiente = cuerpo[b + 1:q]
        if es_prosa(siguiente) and not RE_ITEM.match(siguiente):
            corte = siguiente.find(". ")
            fin = b + 1 + corte + 1 if corte >= 0 else q
    return inicio, fin


def base_de_linea(texto, encabezado, base_nota):
    if not CODIGO:
        return None
    marcados = [p["alias"] for p in CODIGO if p["marca"].search(texto)]
    if len(marcados) > 1:
        return None
    if marcados:
        return marcados[0]
    otros = [p["alias"] for p in CODIGO[1:] if p["marca"].search(encabezado)]
    if len(otros) == 1 and not CODIGO[0]["marca"].search(encabezado):
        return otros[0]
    return base_nota


def base_de_nota(cerebro, nodo, descripcion):
    proyecto = cerebro.proyecto_de.get(nodo["id"])
    for p in CODIGO[1:]:
        if proyecto == nucleo.normalizar(p["raiz"]) or p["marca"].search(f'{nodo["titulo"]} {descripcion}'):
            return p["alias"]
    return CODIGO[0]["alias"] if CODIGO else None


def corto(ruta):
    for i, p in enumerate(CODIGO):
        raiz = p["raiz"]
        if nucleo.normalizar(ruta).startswith(f"{nucleo.normalizar(raiz)}\\"):
            return ("" if i == 0 else p["alias"] + ": ") + ruta[len(raiz) + 1:]
    return ruta


def palabras_de_carpeta(texto):
    salida = []
    for palabra in reversed(texto.split()[-PALABRAS_DE_CARPETA:]):
        limpia = RE_ANTES_DE_CARPETA.sub("", palabra)
        if limpia:
            salida.insert(0, limpia)
        if limpia != palabra:
            break
    return salida


def anclas_de_nodo(nodo):
    cuerpo = nodo["_cuerpo"]
    lineas = {}
    tildes = short_name_tildes(cuerpo)
    for m in RE_ANCLA.finditer(cuerpo):
        k = m.start()
        while k > 0 and in_path(cuerpo, k - 1, tildes):
            k -= 1
        token = cuerpo[k:m.start()]
        corte = max(token.rfind("\\"), token.rfind("/"))
        nombre = token[corte + 1:]
        if not RE_NOMBRE_CS.match(nombre):
            continue
        a = cuerpo.rfind("\n", 0, k) + 1
        desde = int(m.group(2))
        hasta = int(m.group(3)) if m.group(3) else desde
        antes = palabras_de_carpeta(cuerpo[a:k]) if corte >= 0 and k > a and cuerpo[k - 1] == " " else []
        lineas.setdefault(a, []).append({"inicio": k, "fin": m.end(), "carpeta": token[:corte + 1], "nombre": nombre,
                                         "ext": m.group(1).lower(), "desde": desde, "hasta": max(desde, hasta),
                                         "cita": cuerpo[k:m.end()], "extras": [int(x) for x in m.group(4).split(",") if x],
                                         "antes": antes})
    for a, grupo in lineas.items():
        b = cuerpo.find("\n", a)
        b = len(cuerpo) if b < 0 else b
        for s in RE_ANCLA_SUELTA.finditer(cuerpo, a, b):
            previas = [x for x in grupo if x["fin"] <= s.start()]
            if not previas:
                continue
            base = max(previas, key=lambda x: x["fin"])
            desde = int(s.group(1))
            hasta = int(s.group(2)) if s.group(2) else desde
            grupo.append(dict(base, inicio=s.start(), fin=s.end(), desde=desde, hasta=max(desde, hasta), extras=[], suelta=True,
                              cita=f'{base["nombre"]}.{base["ext"]}{s.group(0).strip("`")}'))
    return lineas


def clausulas(cuerpo, inicio, fin):
    tildes = [(m.start(), m.end()) for m in RE_BACKTICK.finditer(cuerpo, inicio, fin)]
    cortes = [m.start() for m in RE_CORTE_DE_CLAUSULA.finditer(cuerpo, inicio, fin)
              if not any(a < m.start() < b for a, b in tildes)]

    def clausula(posicion, ancla=None):
        k = bisect.bisect_right(cortes, posicion)
        if ancla is not None and k > 0:
            hasta = cortes[k] if k < len(cortes) else fin
            resto = cuerpo[cortes[k - 1] + 1:ancla["inicio"]] + cuerpo[ancla["fin"]:hasta]
            if not re.search(r"\w", resto):
                k -= 1
        return k
    return clausula


def agrupar_opciones(opciones, separacion):
    grupos = []
    for opcion in sorted(opciones, key=lambda o: o[1]):
        if grupos and opcion[1] - grupos[-1][-1][1] <= separacion:
            grupos[-1].append(opcion)
        else:
            grupos.append([opcion])
    return sorted(grupos, key=lambda g: (-len(g), min(g)))


def ancla_del_identificador(grupo, c_inicio, c_fin, clausula):
    propia = clausula(c_inicio)
    candidatas = [x for x in grupo if clausula(x["inicio"], x) == propia]
    if any(x["fin"] <= c_inicio for x in candidatas):
        candidatas = [x for x in candidatas if not (x.get("suelta") and x["inicio"] >= c_fin)]
    if not candidatas:
        return None
    return min(candidatas, key=lambda x: (x["inicio"] - c_fin if c_fin <= x["inicio"] else max(0, c_inicio - x["fin"]),
                                          x["inicio"]))


def mapear_linea(linea, hunks):
    desplazamiento = 0
    for a, b, c, d in hunks:
        viejo = a if b else a + 1
        nuevo = c if d else c + 1
        if linea < viejo:
            break
        if b and linea <= a + b - 1:
            return c + linea - a if b == d <= CAMBIO_EN_EL_LUGAR else None
        desplazamiento = (nuevo + d) - (viejo + b)
    return linea + desplazamiento


def hunks_de_diff(salida):
    por_archivo = {}
    actual = None
    anterior = ""
    for renglon in salida.split("\n"):
        if renglon.startswith("+++ ") and anterior.startswith("--- "):
            actual = renglon[6:].rstrip("\t") if renglon.startswith("+++ b/") else None
            if actual is not None:
                por_archivo[actual] = None if anterior == "--- /dev/null" else []
        elif actual is not None and por_archivo[actual] is not None and renglon.startswith("@@"):
            m = RE_HUNK.match(renglon)
            if m:
                por_archivo[actual].append([int(g) if g is not None else 1 for g in m.groups()])
        anterior = renglon
    return por_archivo


def commits_por_archivo(repo, relativas, espera=30, corto=False):
    if not relativas:
        return {}
    salida = correr_git(repo, ["-c", "core.quotePath=false", "log", f"--format=%x01%{'h' if corto else 'H'} %ct",
                               "--name-only", "--stdin"], espera=espera,
                        entrada="--\n" + "".join(f":(literal){r}\n" for r in sorted(relativas)))
    if salida is None:
        return None
    por_archivo = {}
    actual = None
    for linea in salida.split("\n"):
        if linea.startswith("\x01"):
            partes = linea[1:].split()
            actual = (partes[0], int(partes[1])) if len(partes) == 2 and partes[1].isdecimal() else None
        elif linea.strip() and actual:
            por_archivo.setdefault(linea.strip(), []).append(actual)
    return por_archivo


def citas_del_renglon(renglon):
    normales = []
    tildes = short_name_tildes(renglon)
    for m in RE_ANCLA.finditer(renglon):
        k = m.start()
        while k > 0 and in_path(renglon, k - 1, tildes):
            k -= 1
        token = renglon[k:m.start()]
        nombre = token[max(token.rfind("\\"), token.rfind("/")) + 1:]
        if RE_NOMBRE_CS.match(nombre):
            normales.append((m.end(), renglon[k:m.end()], f"{nombre}.{m.group(1).lower()}"))
    sueltas = []
    for s in RE_ANCLA_SUELTA.finditer(renglon):
        previas = [x for x in normales if x[0] <= s.start()]
        if previas:
            sueltas.append(max(previas)[2] + s.group(0).strip("`"))
    return [cita for _, cita, _ in normales] + sueltas


def familia_de_nota(ruta):
    nombre = Path(ruta).name
    return RE_FAMILIA_DE_NOTA.sub("", nombre[:-3] if nombre.lower().endswith(".md") else nombre).lower()


def primeras_citas(carpeta, cache=None):
    import historial
    ruta_cache = CACHE_FECHAS_ANCLAS if cache is None else Path(cache)
    guardado = leer_objeto_json(ruta_cache)
    clave = historial.repo_de(carpeta).name
    previo = guardado.get(clave) if isinstance(guardado.get(clave), dict) else {}
    cabeza = (historial.git(carpeta, "rev-parse", "HEAD") or "").strip()
    if not cabeza:
        return None
    primeras = previo.get("primeras") if isinstance(previo.get("primeras"), dict) else {}
    raiz = previo.get("raiz") if isinstance(previo.get("raiz"), int) else None
    if raiz is not None and previo.get("hasta") == cabeza:
        return primeras, raiz
    pedido = ["log", "--reverse", "--format=%x01%ct", "-p", "-U0", "--no-renames", "--no-color"]
    salida = historial.git(carpeta, *pedido, f'{previo["hasta"]}..{cabeza}') if raiz is not None and previo.get("hasta") else None
    if salida is None:
        primeras, raiz = {}, None
        salida = historial.git(carpeta, *pedido, cabeza)
    if salida is None:
        return None
    tiempo, familia, anterior = None, None, ""
    for renglon in salida.split("\n"):
        if renglon.startswith("\x01"):
            tiempo = int(renglon[1:]) if renglon[1:].isdecimal() else None
            raiz = tiempo if raiz is None else raiz
        elif renglon.startswith("+++ ") and anterior.startswith("--- "):
            familia = familia_de_nota(renglon[6:].rstrip("\t")) if renglon.startswith("+++ b/") else None
        elif renglon.startswith("+") and familia and tiempo:
            for cita in citas_del_renglon(renglon[1:]):
                primeras.setdefault(f"{familia}|{cita}", tiempo)
        anterior = renglon
    if raiz is None:
        return None
    guardado[clave] = {"hasta": cabeza, "raiz": raiz, "primeras": primeras}
    try:
        permisos.crear(ruta_cache.parent)
        escribir_atomico(ruta_cache, json.dumps(guardado, separators=(",", ":")))
    except OSError:
        pass
    return primeras, raiz


def fechas_de_anclas(candidatas, repos, cache=None):
    import historial
    carpetas = [(os.path.normcase(os.path.realpath(c)), c) for c in historial.carpetas()] if historial.hay_git() else []
    indices, fechas, en_repo = {}, {}, {}
    for c in candidatas:
        ruta = c["_nota_ruta"]
        if repo_de(ruta, repos):
            en_repo.setdefault(ruta, []).append(c["linea"])
            continue
        real = os.path.normcase(os.path.realpath(ruta))
        carpeta = next((propia for x, propia in carpetas if real.startswith(x + os.sep)), None)
        if carpeta is not None:
            if carpeta not in indices:
                indices[carpeta] = primeras_citas(carpeta, cache)
            primeras, raiz = indices[carpeta] or ({}, None)
            cuando = primeras.get(f'{familia_de_nota(ruta)}|{c.get("cita")}')
            if cuando:
                fechas[id(c)] = (cuando, cuando > raiz, "historial")
                continue
        if carpeta is not None or proyectos_de_memoria(ruta):
            try:
                fechas[id(c)] = (os.path.getmtime(ruta), False, "archivo")
            except OSError:
                pass
    culpas = culpas_de_renglones(en_repo, repos)
    pedidos = {}
    for c in candidatas:
        culpa = culpas.get((c["_nota_ruta"], c["linea"]))
        if culpa and c.get("cita"):
            repo, sha, _ = culpa
            relativa = os.path.relpath(c["_nota_ruta"], repo).replace("\\", "/")
            pedidos.setdefault((repo, sha, relativa), set()).add(c.get("cita"))
    ruta_cache = CACHE_FECHAS_ANCLAS if cache is None else Path(cache)
    guardado = leer_objeto_json(ruta_cache)
    vistas = guardado.get("previas") if isinstance(guardado.get("previas"), dict) else {}
    previas = citas_de_antes(pedidos, vistas)
    for c in candidatas:
        culpa = culpas.get((c["_nota_ruta"], c["linea"]))
        if culpa:
            repo, sha, cuando = culpa
            relativa = os.path.relpath(c["_nota_ruta"], repo).replace("\\", "/")
            fechas[id(c)] = (cuando, not previas.get(((repo, sha, relativa), c.get("cita")), False), "retocado")
    if pedidos:
        guardado = leer_objeto_json(ruta_cache)
        guardado["previas"] = {f"{k[0]}|{k[1]}|{k[2]}|{cita}": v for (k, cita), v in previas.items()}
        try:
            permisos.crear(ruta_cache.parent)
            escribir_atomico(ruta_cache, json.dumps(guardado, separators=(",", ":")))
        except OSError:
            pass
    return fechas


def unchanged_hunks(stored, heads):
    hunks, previous = stored.get("hunks"), stored.get("cabezas")
    if not isinstance(hunks, dict) or not isinstance(previous, dict):
        return {}
    touched = {}
    for repo, head in heads.items():
        before = previous.get(repo)
        if not before or not head:
            continue
        output = "" if before == head else correr_git(
            repo, ["diff", "--name-only", "--no-renames", "--relative", "-z", before, head], espera=30)
        if output is not None:
            touched[repo] = {path.casefold() for path in output.split("\0") if path}
    kept = {}
    for key, value in hunks.items():
        repo, _, rest = key.partition("|")
        relative = rest.partition("|")[2]
        if repo in touched and relative.casefold() not in touched[repo]:
            kept[key] = value
    return kept


def diff_hunks(jobs, heads):
    def run(job):
        repo, commit, batch = job
        return correr_git(repo, ["-c", "core.quotePath=false", "diff", "-U0", "-M", commit, heads[repo], "--"]
                          + [":(literal)" + r for r in batch], espera=60)

    with ThreadPoolExecutor(max_workers=DIFF_WORKERS) as pool:
        return list(pool.map(run, jobs))


def anclas_movidas(candidatas, repos=None, cache=None, cache_fechas=None):
    repos = repos_conocidos() if repos is None else list(repos)
    if not candidatas or not repos:
        return []
    ruta_cache = CACHE_ANCLAS if cache is None else Path(cache)
    guardado = leer_objeto_json(ruta_cache)
    cabezas = {r: (correr_git(r, ["rev-parse", "HEAD"]) or "").strip() for r in repos}
    commits = guardado.get("commits") if isinstance(guardado.get("commits"), dict) else {}
    viejos = unchanged_hunks(guardado, cabezas)
    fechas = fechas_de_anclas(candidatas, repos, cache_fechas)
    usados_commits, grupos, asignadas, por_repo = {}, {}, [], {}

    def commit_al(repo, momento):
        llave = f"{repo}|{int(momento // 3600)}"
        if llave not in commits:
            commits[llave] = (correr_git(repo, ["rev-list", "-1", f"--before={int(momento)}", "HEAD"]) or "").strip()
        usados_commits[llave] = commits[llave]
        return commits[llave]

    for c in candidatas:
        cuando, exacta, motivo = fechas.get(id(c), (None, False, ""))
        repo = repo_de(c["archivo"], repos)
        if not cuando or not repo or not cabezas.get(repo):
            continue
        al_momento = commit_al(repo, cuando)
        if al_momento and al_momento != cabezas[repo]:
            relativa = os.path.relpath(c["archivo"], repo).replace("\\", "/")
            inicio = commit_al(repo, cuando - VENTANA_TRABAJO) if exacta else ""
            asignadas.append([c, repo, relativa, cuando, exacta, [al_momento] + ([inicio] if inicio else []),
                              "" if exacta else motivo])
            por_repo.setdefault(repo, set()).add(relativa)
    historias = {repo: cached_commits_by_file(repo, relativas, cabezas[repo]) or {}
                 for repo, relativas in por_repo.items()}
    for _, repo, relativa, cuando, exacta, estados, _ in asignadas:
        if exacta:
            estados += [sha for sha, t in historias[repo].get(relativa, ())
                        if cuando - VENTANA_TRABAJO < t <= cuando + VENTANA_TRABAJO]
        estados[:] = list(dict.fromkeys(estados))
        for commit in estados:
            if commit != cabezas[repo]:
                grupos.setdefault((repo, commit), set()).add(relativa)
    hunks, jobs = {}, []
    for (repo, commit), relativas in grupos.items():
        faltan = sorted(r for r in relativas if f"{repo}|{commit}|{r}" not in viejos)
        hunks.update({f"{repo}|{commit}|{r}": viejos[f"{repo}|{commit}|{r}"] for r in relativas if r not in faltan})
        jobs += [(repo, commit, faltan[i:i + TANDA_DIFF]) for i in range(0, len(faltan), TANDA_DIFF)]
    for (repo, commit, tanda), salida in zip(jobs, diff_hunks(jobs, cabezas)):
        if salida is not None:
            hallados = hunks_de_diff(salida)
            hunks.update({f"{repo}|{commit}|{r}": hallados.get(r, []) for r in tanda})
    try:
        permisos.crear(ruta_cache.parent)
        escribir_atomico(ruta_cache, json.dumps({"cabezas": cabezas, "commits": usados_commits, "hunks": hunks},
                                                separators=(",", ":")))
    except OSError:
        pass
    salida = []
    for c, repo, relativa, _, exacta, estados, motivo in asignadas:
        largo = c.get("hasta", c["desde"]) - c["desde"]
        nuevas, largo_nuevo = [], largo
        for commit in estados:
            lista = [] if commit == cabezas[repo] else hunks.get(f"{repo}|{commit}|{relativa}")
            if lista is None and nuevas:
                continue
            nuevas.append(None if lista is None else mapear_linea(c["desde"], lista))
            if len(nuevas) == 1 and nuevas[0] is not None and largo:
                hasta = mapear_linea(c["desde"] + largo, lista)
                largo_nuevo = hasta - nuevas[0] if hasta is not None and hasta > nuevas[0] else largo
        if not nuevas or None in nuevas:
            continue
        corrimiento = nuevas[0] - c["desde"]
        if exacta and max(nuevas) - min(nuevas) <= TOLERANCIA_MOVIDA:
            if abs(corrimiento) >= MOVIDA_MINIMA:
                salida.append((c, nuevas[0], {"opciones": [], "corrimiento": corrimiento, "largo": largo_nuevo,
                                              "motivo": ""}))
        elif all(abs(n - c["desde"]) >= MOVIDA_MINIMA for n in nuevas):
            opciones = []
            for n in sorted(set(nuevas)) if exacta else ():
                if not opciones or n - opciones[-1] > TOLERANCIA_MOVIDA:
                    opciones.append(n)
            salida.append((c, None, {"opciones": opciones, "corrimiento": corrimiento, "largo": largo, "motivo": motivo}))
    return salida


def archivos_del_ancla(codigo, base, ancla, texto, ruta_nota, remite=None):
    remite = REMITE if remite is None else remite
    for proyecto in (base, remite.get(base)):
        if proyecto:
            lista = codigo.resolver(proyecto, ancla["carpeta"], ancla["nombre"], ancla["ext"], texto, ruta_nota,
                                    ancla.get("antes", ()))
            if lista:
                return lista
    return []


def revisar_anclas(cerebro, codigo=None):
    codigo = codigo or Codigo()
    cuentas = {"citadas": 0, "revisadas": 0, "conNombre": 0, "ambiguas": 0, "sinArchivo": 0, "otroProyecto": 0}
    marcadas = []
    sin_nombre = []
    vistas = set()
    for nodo in cerebro.nodos:
        if es_historica(nodo) or not RE_ANCLA.search(nodo["_cuerpo"]):
            continue
        cuerpo = nodo["_cuerpo"]
        resumida = nodo["grupo"] in GRUPOS_ANCLAS_RESUMIDAS
        descripcion = nucleo.dato(nodo.get("_frontmatter") or {}, "description") or ""
        base_nota = base_de_nota(cerebro, nodo, descripcion)
        for a, grupo in sorted(anclas_de_nodo(nodo).items()):
            b = cuerpo.find("\n", a)
            b = len(cuerpo) if b < 0 else b
            inicio, fin = contexto_de(cuerpo, a, b)
            texto = cuerpo[inicio:fin]
            h = cuerpo.rfind("\n#", 0, a)
            encabezado = cuerpo[h + 1:cuerpo.find("\n", h + 1)] if h >= 0 else ""
            base = base_de_linea(texto, encabezado, base_nota)
            cuentas["citadas"] += len(grupo)
            if base is None:
                cuentas["otroProyecto"] += len(grupo)
                continue
            propios = identificadores_propios(cuerpo, inicio, fin, grupo)
            for ancla in grupo:
                lista = archivos_del_ancla(codigo, base, ancla, texto, nodo["ruta"])
                if len(lista) > 1 and propios[id(ancla)]:
                    lista = codigo.por_nombres(lista, propios[id(ancla)])
                if not lista:
                    cuentas["sinArchivo"] += 1
                    continue
                if len(lista) > 1:
                    cuentas["ambiguas"] += 1
                    continue
                ruta = lista[0]
                llave = (nodo["id"], nucleo.normalizar(ruta), ancla["desde"], ancla["hasta"])
                if llave in vistas:
                    continue
                vistas.add(llave)
                datos = codigo.archivo(ruta)
                if datos is None:
                    cuentas["sinArchivo"] += 1
                    continue
                cuentas["revisadas"] += 1
                buscados = propios[id(ancla)]
                if buscados:
                    cuentas["conNombre"] += 1
                estado, propuesta, por, competidores = estado_del_ancla(codigo, datos, ancla, buscados, resumida)
                registro = {
                    "nota": nodo["id"], "linea": linea_en(nodo, ancla["inicio"]), "cita": ancla["cita"],
                    "archivo": ruta, "desde": ancla["desde"], "hasta": ancla["hasta"], "largo": datos["total"],
                    "estado": estado, "por": por, "propuesta": propuesta, "competidores": competidores,
                    "buscados": [c for c, _ in buscados], "base": base, "_nota_ruta": nodo["ruta"],
                    "_resumida": resumida,
                }
                if estado is not None:
                    marcadas.append(registro)
                elif not buscados:
                    sin_nombre.append(registro)
    for registro, nueva, detalle in anclas_movidas(sin_nombre):
        registro.update(estado="movida", propuesta=nueva, competidores=[{"por": "", "linea": n} for n in detalle["opciones"]],
                        _corrimiento=detalle["corrimiento"], _largo=detalle["largo"], _motivo=detalle["motivo"])
        marcadas.append(registro)
    return marcadas, cuentas


def identificadores_propios(cuerpo, inicio, fin, grupo):
    clausula = clausulas(cuerpo, inicio, fin)
    propios = {id(x): [] for x in grupo}
    for c_inicio, c_fin, crudo, busqueda in buscables(cuerpo, inicio, fin):
        if any(x["inicio"] <= c_inicio < x["fin"] for x in grupo):
            continue
        if busqueda[0] == "palabra" and len(busqueda[1]) < MINIMO_PALABRA_SUELTA and not RE_PARECE_CODIGO.search(crudo) \
                and not crudo.startswith("["):
            continue
        cercana = ancla_del_identificador(grupo, c_inicio, c_fin, clausula)
        if cercana is not None and busqueda[1].lower() != cercana["nombre"].lower():
            propios[id(cercana)].append((crudo, busqueda))
    return propios


def estado_del_ancla(codigo, datos, ancla, buscados, resumida):
    ventanas = [(ancla["desde"], ancla["hasta"])] + [(e, e) for e in ancla["extras"]]
    estado, propuesta, por, competidores = None, None, None, []
    if buscados and not any(codigo.aparece(datos, bq, d - VENTANA_ANCLA, h + VENTANA_ANCLA)
                            for _, bq in buscados for d, h in ventanas):
        envuelven = [any(codigo.declarada_arriba(datos, bq, d) for d, _ in ventanas) for _, bq in buscados]
        especificos = [(crudo, bq) for (crudo, bq), envuelve in zip(buscados, envuelven) if not envuelve]
        hallados = []
        if any(codigo.en_metodo_citado(datos, bq, d, h) for _, bq in especificos for d, h in ventanas):
            bien = True
        elif resumida:
            bien = any(envuelven)
        else:
            hallados = [(crudo, bq, codigo.ubicaciones(datos, bq)) for crudo, bq in especificos]
            hallados = [x for x in hallados if x[2]]
            bien = any(envuelven) and not hallados
        opciones = []
        loose = []
        if resumida and not bien:
            estado = "corrida"
        elif not bien:
            separation = 2 * VENTANA_ANCLA + ancla["hasta"] - ancla["desde"]
            for crudo, bq, encontradas in hallados:
                safe = codigo.safe_places(datos, crudo, bq, encontradas)
                places = agrupar_opciones([(abs(n - ancla["desde"]), n, crudo) for n in sorted(set(safe or encontradas))],
                                          separation)
                if safe and len(places) == 1:
                    opciones.append(min(places[0]))
                else:
                    loose.extend(min(g) for g in places)
        if opciones:
            estado = "corrida"
            grupos = agrupar_opciones(opciones, separation)
            if len(grupos) > 1 and len(grupos[0]) == len(grupos[1]):
                competidores = [{"por": c, "linea": m} for _, m, c in sorted(min(g) for g in grupos)[:MAX_COMPETITORS]]
            else:
                _, propuesta, por = min(grupos[0])
        elif loose:
            estado = "corrida"
            competidores = [{"por": c, "linea": m} for _, m, c in sorted(loose)[:MAX_COMPETITORS]]
    if estado is None and max([ancla["hasta"]] + ancla["extras"]) > datos["total"]:
        estado = "fuera"
    return estado, propuesta, por, competidores


def culpa_de_lineas(repo, nota, lineas):
    ordered = sorted(lineas)
    resultado = {}
    for start in range(0, len(ordered), BLAME_BATCH):
        argumentos = ["blame", "--line-porcelain"]
        for n in ordered[start:start + BLAME_BATCH]:
            argumentos += ["-L", f"{n},{n}"]
        salida = correr_git(repo, argumentos + ["--", os.path.relpath(nota, repo)], espera=BLAME_WAIT)
        if salida is not None:
            resultado.update(leer_culpa(salida))
    return resultado


def leer_culpa(salida):
    resultado = {}
    actual = None
    for linea in salida.split("\n"):
        if linea.startswith("\t"):
            if actual:
                resultado[actual[1]] = (actual[0], actual[2])
            actual = None
            continue
        partes = linea.split(" ")
        if actual is None and len(partes) >= 3 and re.fullmatch(r"[0-9a-f]{40}", partes[0]):
            actual = [partes[0], int(partes[2]), None]
        elif actual is not None and partes[0] == "committer-time" and len(partes) > 1 and partes[1].isdecimal():
            actual[2] = int(partes[1])
    return resultado


def historia_anclas(marcadas, repos=None):
    repos = repos_conocidos() if repos is None else repos
    por_nota = {}
    for ancla in marcadas:
        repo = repo_de(ancla["_nota_ruta"], repos)
        if repo:
            por_nota.setdefault((repo, ancla["_nota_ruta"]), set()).add(ancla["linea"])
    claves = sorted(por_nota)
    pedidos = {}
    for ancla in marcadas:
        repo = repo_de(ancla["archivo"], repos)
        if repo and repo_de(ancla["_nota_ruta"], repos):
            ancla["_repo"] = repo
            pedidos.setdefault(repo, set()).add(os.path.relpath(ancla["archivo"], repo).replace("\\", "/"))
    repos_log = sorted(pedidos)

    def log(repo):
        por_archivo = cached_commits_by_file(repo, pedidos[repo], repo_head(repo), espera=5.0, corto=True)
        if por_archivo is None:
            return None
        cambios = {}
        for archivo, commits in por_archivo.items():
            cambios.setdefault(archivo.lower(), []).extend(commits)
        return cambios

    blame = BlameCache(repo for repo, _ in claves)
    tareas = [lambda c=c: blame.lines(c[0], c[1], por_nota[c]) for c in claves] + [lambda r=r: log(r) for r in repos_log]
    resultados = en_paralelo(tareas, espera=BLAME_WAIT + 5)
    blame.save()
    culpas = resultados[:len(claves)]
    registros = dict(zip(repos_log, resultados[len(claves):]))
    fecha_de = {}
    for (repo, nota), culpa in zip(claves, culpas):
        for linea, (sha, tiempo) in (culpa or {}).items():
            if sha != SHA_VACIO and tiempo:
                fecha_de[(nucleo.normalizar(nota), linea)] = (sha[:7], tiempo)
    for ancla in marcadas:
        fecha = fecha_de.get((nucleo.normalizar(ancla["_nota_ruta"]), ancla["linea"]))
        repo = ancla.pop("_repo", None)
        if not fecha or registros.get(repo) is None:
            continue
        relativa = os.path.relpath(ancla["archivo"], repo).replace("\\", "/").lower()
        despues = sorted((t, h) for h, t in registros[repo].get(relativa, ()) if t > fecha[1])
        ancla["renglon"] = {"commit": fecha[0], "fecha": fecha_y_hora(fecha[1])}
        ancla["cambiosDespues"] = [{"commit": h, "fecha": fecha_y_hora(t)} for t, h in despues]
        ancla["_texto_historia"] = texto_historia(ancla, fecha, despues)
    return marcadas


def texto_historia(ancla, fecha, despues):
    nombre = Path(ancla["archivo"]).name
    cabeza = f" El renglón de la nota es del {dia(fecha[1])} ({fecha[0]})"
    if not despues:
        return (f"{cabeza} y {nombre} no tiene commits posteriores: el número pudo estar mal desde el principio "
                "o el cambio todavía no está commiteado.")
    nombrados = [f"{h} ({dia(t)})" for t, h in despues[:3]]
    resto = len(despues) - len(nombrados)
    if resto:
        nombrados.append(cantidad(resto, "commit más", "commits más"))
    return f"{cabeza}; después {nombre} cambió en {lista_humana(nombrados)}."


def rango(desde, hasta):
    return str(desde) if hasta == desde else f"{desde}-{hasta}"


def regla_anclas(cerebro):
    todas, cuentas = revisar_anclas(cerebro)
    marcadas = [a for a in todas if not a["_resumida"]]
    resumidas = {}
    for a in todas:
        if a["_resumida"]:
            resumidas[a["nota"]] = resumidas.get(a["nota"], 0) + 1
    historia_anclas(marcadas)
    salida = []
    for nota, veces in sorted(resumidas.items()):
        salida.append(hallazgo("anclas", nota, None, "info",
                               cantidad(veces, "ancla archivo:línea ya no coincide", "anclas archivo:línea ya no coinciden")
                               + " con el código. Es de la auditoría: registra cómo estaba el código cuando se escribió, "
                               "así que no se detallan.",
                               "Si se va a usar una de esas líneas, buscar el lugar por nombre antes de abrirla."))
    for ancla in marcadas:
        nombre = Path(ancla["archivo"]).name
        donde = corto(ancla["archivo"])
        largo = ancla.pop("_largo", ancla["hasta"] - ancla["desde"])
        propuesta = rango(ancla["propuesta"], ancla["propuesta"] + largo) if ancla["propuesta"] else None
        corrimiento = abs(ancla.pop("_corrimiento", 0) or 0)
        motivo = ancla.pop("_motivo", "")
        if ancla["estado"] == "movida" and not propuesta:
            if ancla["competidores"]:
                lugares = " o la ".join(str(c["linea"]) for c in ancla["competidores"])
                texto = (f'Cita {ancla["cita"]}, y desde que se escribió ese renglón el código de alrededor se movió, pero '
                         f"cerca de esa fecha hubo commits a {donde}: según cuál se haya mirado, hoy estaría en la {lugares}, "
                         "así que no propongo un número.")
            else:
                texto = (f'Cita {ancla["cita"]}, y según git el código de {donde} se corrió por lo menos '
                         f'{cantidad(corrimiento, "línea", "líneas")} desde que el renglón ya estaba, pero no sé de cuándo es '
                         f"la cita ({POR_QUE_SIN_FECHA.get(motivo, POR_QUE_SIN_FECHA['archivo'])}), así que no propongo un "
                         "número.")
            arreglo = "Revisar a mano a qué apunta la cita; si se corrige, citar por nombre para que no se vuelva a correr."
        elif ancla["estado"] == "corrida" and ancla["competidores"]:
            lugares = [f'{citar(c["por"], LARGO_CITA)} en la {c["linea"]}' for c in ancla["competidores"]]
            if len(lugares) == 1:
                texto = (f'Cita {ancla["cita"]}, pero ningún nombre de la cita aparece cerca ni en el bloque que la '
                         f"contiene: en {donde} solo hay algo parecido ({lugares[0]}), así que no propongo un número.")
            else:
                texto = (f'Cita {ancla["cita"]}, pero ningún nombre de la cita aparece cerca ni en el bloque que la '
                         f"contiene: en {donde} aparece en varios lugares ({lista_humana(lugares)}), así que no propongo "
                         "un número.")
            if ancla["hasta"] > ancla["largo"]:
                texto += f' Además el archivo tiene {ancla["largo"]} líneas.'
            arreglo = "Revisar a mano a qué apunta la cita; si se corrige, citar por nombre para que no se vuelva a correr."
        elif ancla["estado"] == "corrida":
            texto = (f'Cita {ancla["cita"]} por {citar(ancla["por"], LARGO_CITA)}, que ya no está cerca de esa línea: en {donde} '
                     f"está en la {propuesta}.")
            if ancla["hasta"] > ancla["largo"]:
                texto += f' Además el archivo tiene {ancla["largo"]} líneas.'
            arreglo = f"Revisar y poner {nombre}:{propuesta}, o citar por nombre para que no se vuelva a correr."
        elif ancla["estado"] == "movida":
            texto = (f'Cita {ancla["cita"]}, y desde que se escribió ese renglón el código de alrededor se movió: según '
                     f"git, esa línea de {donde} hoy está en la {propuesta}.")
            arreglo = f"Revisar y poner {nombre}:{propuesta}, o citar por nombre para que no se vuelva a correr."
        else:
            texto = f'Cita {ancla["cita"]}, pero {donde} tiene {ancla["largo"]} líneas.'
            arreglo = "Revisar a qué apuntaba y poner la línea actual, o citar por nombre."
        texto += ancla.pop("_texto_historia", "")
        ancla.pop("_nota_ruta", None)
        ancla.pop("_resumida", None)
        ancla["archivo"] = donde
        ancla["propuesta"] = propuesta
        salida.append(hallazgo("anclaCorrida", ancla["nota"], ancla["linea"], "revisar", texto, arreglo))
    cerebro.anclas = marcadas
    if cuentas["citadas"]:
        partes = [f'{cuentas["revisadas"]} comprobadas contra el código ({cuentas["conNombre"]} con un nombre para buscar)']
        if cuentas["ambiguas"]:
            partes.append(f'{cuentas["ambiguas"]} salteadas porque hay varios archivos con ese nombre')
        if cuentas["sinArchivo"]:
            partes.append(f'{cuentas["sinArchivo"]} sin un archivo de código con ese nombre')
        arreglo = ""
        if cuentas["otroProyecto"] and not CODIGO:
            partes.append(f'{cuentas["otroProyecto"]} salteadas porque ningún proyecto de config.json dice dónde está su código')
            arreglo = "Para que las compare con el código, sumá sus carpetas en «codigo» de cada proyecto, en config.json."
        elif cuentas["otroProyecto"]:
            nombres = [p["alias"] for p in CODIGO]
            por = f'habla del {" y del ".join(nombres)}' if len(nombres) == 2 else "nombra más de un proyecto"
            partes.append(f'{cuentas["otroProyecto"]} salteadas porque el renglón {por}')
        salida.append(hallazgo("anclas", indice_principal(cerebro), None, "info",
                               f'Anclas archivo:línea: {cuentas["citadas"]} citadas fuera de los históricos; '
                               f'{", ".join(partes)}; {len(marcadas)} para revisar.', arreglo))
    return salida


class Huerfano(Exception):
    pass


def leer_hechos(ruta=HECHOS):
    if not os.path.exists(ruta):
        return [], None
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        return [], str(error)
    lista = datos.get("hechos") if isinstance(datos, dict) else datos
    if not isinstance(lista, list):
        return [], "no tiene una lista «hechos»"
    return [h for h in lista if isinstance(h, dict)], None


def nodo_de_nota(cerebro, nota):
    if not isinstance(nota, str) or not nota:
        return None
    clave = nucleo.normalizar(nota)
    if clave in cerebro.por_ruta:
        return cerebro.por_ruta[clave]
    if nota in cerebro.por_id:
        return nota
    nombre = nota.lower()
    candidatos = [n["id"] for n in cerebro.nodos if nombre in (Path(n["ruta"]).name.lower(), Path(n["ruta"]).stem.lower())]
    return candidatos[0] if len(candidatos) == 1 else None


def recorrer(como):
    carpeta = como.get("carpeta")
    if not isinstance(carpeta, str) or not os.path.isdir(carpeta):
        raise Huerfano(f"no existe la carpeta {carpeta}")
    extensiones = tuple(e.lower() for e in como.get("extensiones", ()))
    excluir = re.compile(como["excluir"], re.I) if como.get("excluir") else None
    excluir_carpetas = {c.lower() for c in como.get("excluir_carpetas", ())}
    for raiz, subcarpetas, archivos in os.walk(carpeta):
        if como.get("recursivo"):
            subcarpetas[:] = [s for s in subcarpetas if s.lower() not in excluir_carpetas]
        else:
            subcarpetas[:] = []
        for nombre in archivos:
            if extensiones and not nombre.lower().endswith(extensiones):
                continue
            ruta = os.path.join(raiz, nombre)
            relativa = os.path.relpath(ruta, carpeta)
            if excluir and excluir.search(relativa):
                continue
            yield relativa, ruta


def es_utf8(ruta):
    with open(ruta, "rb") as f:
        datos = f.read()
    if datos.isascii():
        return True
    try:
        datos.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def decode_source(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def leer_codigo(archivo):
    try:
        with open(archivo, "rb") as f:
            return f.read()
    except (OSError, TypeError, ValueError):
        raise Huerfano(f"no existe {archivo}")


def contar(como):
    tipo = como.get("tipo")
    if tipo == "lineas":
        datos = leer_codigo(como.get("archivo"))
        return datos.count(b"\n") + (1 if datos and not datos.endswith(b"\n") else 0), None
    if tipo == "archivos":
        nombres = [r for r, _ in recorrer(como)]
        return len(nombres), nombres
    if tipo == "no_utf8":
        nombres = []
        for relativa, ruta in recorrer(como):
            try:
                if not es_utf8(ruta):
                    nombres.append(relativa)
            except OSError:
                continue
        return len(nombres), nombres
    if tipo == "carpetas":
        carpeta = como.get("carpeta")
        if not isinstance(carpeta, str) or not os.path.isdir(carpeta):
            raise Huerfano(f"no existe la carpeta {carpeta}")
        excluir = re.compile(como["excluir"], re.I) if como.get("excluir") else None
        con_archivo = como.get("con_archivo")
        nombres = [e.name for e in os.scandir(carpeta) if e.is_dir()
                   and not (excluir and excluir.search(e.name))
                   and not (con_archivo and not os.path.exists(os.path.join(e.path, con_archivo)))]
        return len(nombres), nombres
    if tipo == "cadenas_en_bloque":
        texto = decode_source(leer_codigo(como.get("archivo")))
        desde = como.get("desde") or ""
        hasta = como.get("hasta") or ""
        i = texto.find(desde) if desde else -1
        if i < 0:
            raise Huerfano(f'{citar(desde, LARGO_CITA)} ya no aparece en {Path(como["archivo"]).name}')
        j = texto.find(hasta, i + len(desde)) if hasta else -1
        if j < 0:
            raise Huerfano(f"después de {citar(desde, LARGO_CITA)} no aparece {citar(hasta, LARGO_CITA)}")
        return len(RE_CADENA_CS.findall(texto, i + len(desde), j)), None
    raise Huerfano(f'el tipo {citar(tipo, LARGO_CITA)} no existe (valen: {", ".join(TIPOS_HECHO)})')


def nombres_en_bloque(texto, inicio):
    fin = texto.find("\n\n", inicio)
    fin = len(texto) if fin < 0 else fin
    salida = []
    for m in RE_BACKTICK.finditer(texto, inicio, fin):
        c = m.group(1).strip()
        if c.endswith(("\\", "/")) or ":" in c or not re.search(r"\.\w{2,5}$", c):
            continue
        salida.append(c.replace("/", "\\"))
    return salida


def numero_de(m):
    for grupo in m.groups() or (m.group(0),):
        if grupo:
            written = grupo.strip()
            if re.fullmatch(r"\d+|\d{1,3}(?:[.,\s]\d{3})+", written):
                return int(re.sub(r"\D", "", written))
    return None


def evaluar_hecho(cerebro, hecho, textos, cuentas):
    nota = hecho.get("nota")
    como = hecho.get("como_contar") if isinstance(hecho.get("como_contar"), dict) else {}
    que = hecho.get("que") or (f'{como.get("tipo")} de {como.get("archivo") or como.get("carpeta")}')
    base = {"notaTexto": nota, "que": que, "tipo": como.get("tipo"), "nota": None, "linea": None, "dice": None,
            "disco": None, "sobra": [], "falta": [], "estado": "ok", "motivo": ""}

    def huerfano(motivo, linea=None):
        return [dict(base, estado="huerfano", motivo=motivo, linea=linea)]

    identificador = nodo_de_nota(cerebro, nota)
    if identificador is None:
        return huerfano(f"la nota {citar(nota, LARGO_CITA)} no está en el cerebro")
    base["nota"] = identificador
    try:
        patron = re.compile(hecho.get("patron") or "", re.M)
    except re.error as error:
        return huerfano(f"el patrón no es una expresión regular válida ({error})")
    if not hecho.get("patron"):
        return huerfano("falta el patrón")
    ruta = cerebro.por_id[identificador]["ruta"]
    if ruta not in textos:
        try:
            with open(ruta, encoding="utf-8-sig", errors="replace") as f:
                textos[ruta] = f.read()
        except OSError:
            textos[ruta] = ""
    texto = textos[ruta]
    coincidencias = [m for m in patron.finditer(texto) if numero_de(m) is not None]
    if not coincidencias:
        return huerfano("la nota ya no dice eso: el patrón no aparece")
    try:
        llave = json.dumps(como, sort_keys=True)
        if llave not in cuentas:
            try:
                cuentas[llave] = contar(como)
            except (Huerfano, OSError, re.error) as error:
                cuentas[llave] = error
        if isinstance(cuentas[llave], Exception):
            raise cuentas[llave]
        disco, nombres = cuentas[llave]
    except Huerfano as error:
        return huerfano(str(error), texto.count("\n", 0, coincidencias[0].start()) + 1)
    except (OSError, re.error) as error:
        return huerfano(f"{type(error).__name__}: {error}", texto.count("\n", 0, coincidencias[0].start()) + 1)
    suma = hecho.get("suma") if isinstance(hecho.get("suma"), int) else 0
    salida = []
    for m in coincidencias:
        registro = dict(base, linea=texto.count("\n", 0, m.start()) + 1, dice=numero_de(m) + suma, disco=disco)
        if hecho.get("lista") and nombres is not None:
            en_nota = {n.lower(): n for n in nombres_en_bloque(texto, m.start())}
            en_disco = {n.lower(): n for n in nombres}
            registro["sobra"] = sorted(en_nota[k] for k in set(en_nota) - set(en_disco))
            registro["falta"] = sorted(en_disco[k] for k in set(en_disco) - set(en_nota))
        if registro["dice"] != disco or registro["sobra"] or registro["falta"]:
            registro["estado"] = "distinto"
        salida.append(registro)
    return salida


def lista_humana(nombres, tope=6):
    if len(nombres) > tope:
        return f'{", ".join(nombres[:tope])} y {len(nombres) - tope} más'
    if len(nombres) > 1:
        return f'{", ".join(nombres[:-1])} y {nombres[-1]}'
    return nombres[0]


def regla_hechos(cerebro, ruta=HECHOS):
    hechos, error = leer_hechos(ruta)
    salida = []
    if error:
        cerebro.hechos = []
        return [hallazgo("hechoHuerfano", indice_principal(cerebro), None, "revisar",
                         f"No pude leer {ruta}: {error}.", "Corregir el JSON de hechos.json.")]
    textos = {}
    cuentas = {}
    registros = []
    base = Path(ruta).parent
    for hecho in hechos:
        como = hecho.get("como_contar")
        if isinstance(como, dict):
            como = {k: nucleo.configuracion.resolver(v, base) if k in ("archivo", "carpeta") and isinstance(v, str) and v else v
                    for k, v in como.items()}
            hecho = dict(hecho, como_contar=como)
        registros += evaluar_hecho(cerebro, hecho, textos, cuentas)
    for r in registros:
        if r["estado"] == "ok":
            continue
        if r["estado"] == "huerfano":
            salida.append(hallazgo("hechoHuerfano", r["nota"] or indice_principal(cerebro), r["linea"], "revisar",
                                   f'Hecho huérfano ({r["que"]}): {r["motivo"]}.',
                                   f"Actualizar o sacar ese hecho de {ruta}."))
            continue
        if r["dice"] != r["disco"]:
            texto = f'Dice {r["dice"]} ({r["que"]}) y hoy son {r["disco"]}.'
        else:
            texto = f'El número coincide ({r["disco"]}, {r["que"]}), pero la lista no.'
        if r["sobra"]:
            texto += f' Nombra y ya no está: {lista_humana(r["sobra"])}.'
        if r["falta"]:
            texto += f' Falta: {lista_humana(r["falta"])}.'
        salida.append(hallazgo("hecho", r["nota"], r["linea"], "revisar", texto,
                               f"Revisar y actualizar la nota (lo decide {QUIEN}). "
                               "Si cambió el criterio, ajustar el hecho en hechos.json."))
    cerebro.hechos = [r for r in registros if r["estado"] != "ok"]
    return salida


def orden(cerebro, h):
    nodo = cerebro.por_id.get(h["nota"]) if h["nota"] else None
    grupo = PRIORIDAD_GRUPO.get(nodo["grupo"], 2) if nodo else 2
    return (TONOS.index(h["tono"]), grupo, h["regla"], nodo["id"] if nodo else "", h["linea"] or 0)


def renglon_actual(cerebro, h, leidos):
    nodo = cerebro.por_id.get(h["nota"]) if h["nota"] else None
    if not nodo:
        return None
    if h.get("discardKey"):
        return h["discardKey"]
    if not h["linea"]:
        return h["texto"]
    if nodo["ruta"] not in leidos:
        try:
            leidos[nodo["ruta"]] = Path(nodo["ruta"]).read_text(encoding="utf-8", errors="replace").split("\n")
        except OSError:
            leidos[nodo["ruta"]] = []
    lineas = leidos[nodo["ruta"]]
    return lineas[h["linea"] - 1].strip() if 0 < h["linea"] <= len(lineas) else None


def clave_descarte(cerebro, h, leidos):
    renglon = renglon_actual(cerebro, h, leidos)
    if renglon is None or h["tono"] not in TONOS_DESCARTABLES:
        return None
    return (h["regla"], nucleo.normalizar(cerebro.por_id[h["nota"]]["ruta"]),
            hashlib.sha1(renglon.encode("utf-8")).hexdigest()[:16])


def cargar_descartados(ruta=None):
    lista = leer_objeto_json(ruta or DESCARTADOS).get("descartados")
    return [d for d in lista if isinstance(d, dict) and all(isinstance(d.get(k), str) for k in ("regla", "ruta", "huella"))] \
        if isinstance(lista, list) else []


def clave_guardada(d):
    return d["regla"], nucleo.normalizar(d["ruta"]), d["huella"]


def en_familia(clave):
    return clave and (clave[0], RE_FAMILIA.sub("", clave[1]), clave[2])


def separar_descartados(cerebro, hallazgos, descartados=None):
    descartados = cargar_descartados() if descartados is None else descartados
    if not descartados:
        return hallazgos, []
    claves = {en_familia(clave_guardada(d)) for d in descartados}
    leidos = {}
    vigentes, aparte = [], []
    for h in hallazgos:
        (aparte if en_familia(clave_descarte(cerebro, h, leidos)) in claves else vigentes).append(h)
    return vigentes, aparte


def revisar(cerebro, saltos=None, filtrar=True):
    if saltos is None:
        saltos = alcance(cerebro)
    GIT_TIMEOUTS.clear()
    rutas = Rutas(cerebro)
    en_fondo = {}

    def fondo(nombre, regla):
        def correr():
            try:
                en_fondo[nombre] = regla(cerebro)
            except Exception as error:
                en_fondo[nombre] = error
        hilo = threading.Thread(target=correr, daemon=True)
        hilo.start()
        return hilo

    hilos = [fondo("commits", regla_commits), fondo("hechos", regla_hechos), fondo("resuelto", regla_resuelto)]
    hallazgos = []
    hallazgos += regla_indice(cerebro)
    hallazgos += regla_ambiguas(cerebro)
    hallazgos += regla_frontmatter(cerebro)
    hallazgos += rule_expiry(cerebro)
    hallazgos += regla_rutas(cerebro, rutas)
    hallazgos += regla_tamano(cerebro)
    hallazgos += regla_claude_de_subcarpeta(cerebro)
    hallazgos += regla_partes(cerebro)
    hallazgos += regla_copias_de_conflicto(cerebro)
    hallazgos += regla_datos_rotos(cerebro)
    hallazgos += regla_cifras(cerebro)
    hallazgos += regla_tiempo_relativo(cerebro)
    hallazgos += regla_probado(cerebro)
    hallazgos += regla_huerfanas(cerebro, saltos)
    hallazgos += regla_memorias_parecidas(cerebro)
    try:
        hallazgos += regla_repite_claude(cerebro)
    except Exception as error:
        hallazgos.append(hallazgo("repiteClaude", indice_principal(cerebro), None, "info",
                                  f"La revisión de lo que repite CLAUDE.md falló: {type(error).__name__}: {error}.", ""))
    try:
        hallazgos += regla_anclas(cerebro)
    except Exception as error:
        hallazgos.append(hallazgo("anclas", indice_principal(cerebro), None, "info",
                                  f"La revisión de anclas falló: {type(error).__name__}: {error}.", ""))
    for hilo in hilos:
        hilo.join()
    if isinstance(en_fondo.get("commits"), Exception):
        error = en_fondo["commits"]
        hallazgos.append(hallazgo("commitInexistente", indice_principal(cerebro), None, "info",
                                  f"La revisión de commits falló: {type(error).__name__}: {error}.", ""))
    else:
        hallazgos += en_fondo.get("commits") or []
    if isinstance(en_fondo.get("hechos"), Exception):
        error = en_fondo["hechos"]
        hallazgos.append(hallazgo("hechoHuerfano", indice_principal(cerebro), None, "info",
                                  f"La revisión de hechos.json falló: {type(error).__name__}: {error}.", ""))
    else:
        hallazgos += en_fondo.get("hechos") or []
    if isinstance(en_fondo.get("resuelto"), Exception):
        error = en_fondo["resuelto"]
        hallazgos.append(hallazgo("yaResuelto", indice_principal(cerebro), None, "info",
                                  f"La revisión de problemas ya resueltos falló: {type(error).__name__}: {error}.", ""))
    else:
        hallazgos += en_fondo.get("resuelto") or []
    if GIT_TIMEOUTS:
        slow = ", ".join(sorted(Path(r).name for r in GIT_TIMEOUTS))
        hallazgos.append(hallazgo(
            "commits", indice_principal(cerebro), None, "info",
            f"git no contestó a tiempo en {slow}: lo que depende de sus commits (ya resuelto, anclas corridas, fechas de "
            "renglones) puede estar incompleto.", "Volver a correr --salud con la PC más libre."))
    hallazgos.sort(key=lambda h: orden(cerebro, h))
    if filtrar:
        hallazgos, cerebro.descartados = separar_descartados(cerebro, hallazgos)
    return hallazgos


ETIQUETA = {"peligro": "GRAVE  ", "aviso": "AVISO  ", "revisar": "REVISAR", "info": "INFO   "}
NOMBRE_DEL_TONO = {"peligro": ("grave", "graves"), "aviso": ("aviso", "avisos"), "revisar": ("para revisar", "para revisar"),
                   "info": ("dato", "datos")}
SIEMPRE_EN_CONSOLA = {"presupuestoIndice"}
NOMBRE_EN_GRUPO = {"anclaCorrida": ("ancla corrida", "anclas corridas"),
                   "ambigua": ("mención ambigua", "menciones ambiguas"),
                   "rutaVieja": ("ruta que ya no existe", "rutas que ya no existen"),
                   "commitInexistente": ("commit que no existe", "commits que no existen"),
                   "huellaProbable": ("huella que parece un commit", "huellas que parecen commits"),
                   "yaResuelto": ("problema que quizás ya está resuelto", "problemas que quizás ya están resueltos"),
                   "cifras": ("cifra que no coincide", "cifras que no coinciden"),
                   "vencida": ("nota vencida", "notas vencidas"),
                   "fechaInvalida": ("fecha de vencimiento inválida", "fechas de vencimiento inválidas"),
                   "tiempoRelativo": ("fecha relativa («ayer», «mañana»)", "fechas relativas («ayer», «mañana»)"),
                   "hecho": ("cifra de control que cambió", "cifras de control que cambiaron")}
RENGLONES_A_LA_VISTA = 4
LARGO_EJEMPLO = 160


def uso_de_notas(cerebro):
    try:
        import aprender_comun
        import aprender_pista
        aprendido = aprender_pista.cargar() if aprender_comun.prendido() else None
    except Exception:
        return {}
    if aprendido is None:
        return {}
    uso = {}
    for nodo in cerebro.nodos:
        if nodo.get("ruta"):
            c = aprender_comun.clave(nodo["ruta"])
            uso[nodo["id"]] = aprendido.veces.get(c, 0.0) + (aprendido.pistas.get(c) or (0.0, 0.0))[0]
    return uso


def arreglos_listos():
    try:
        import dormir
        propuestas = dormir.leer(nucleo.DATOS).get("propuestas") or []
    except Exception:
        return {}
    listos = {}
    for p in propuestas:
        if isinstance(p, dict) and p.get("tipo") != "mirar" and isinstance(p.get("numero"), int) and p.get("ruta"):
            listos.setdefault((nucleo.normalizar(p["ruta"]), p.get("linea") or 0), p["numero"])
    return listos


def filas_juntas(hallazgos, uso):
    filas, primera = {}, {}
    for i, h in enumerate(hallazgos):
        clave = (h["tono"], h["regla"], h["nota"]) if h["nota"] else (i,)
        filas.setdefault(clave, []).append(h)
        primera.setdefault(clave, i)
    return [filas[c] for c in sorted(filas, key=lambda c: (TONOS.index(filas[c][0]["tono"]),
                                                           -uso.get(filas[c][0]["nota"], 0.0), primera[c]))]


def texto_fila(cerebro, fila, listos):
    h = fila[0]
    nodo = cerebro.por_id.get(h["nota"]) if h["nota"] else None
    ruta = nodo["ruta"] if nodo else "(general)"
    numeros = sorted({listos[k] for g in fila for k in [(nucleo.normalizar(ruta), g["linea"] or 0)] if k in listos}) \
        if nodo else []
    lista = ",".join(map(str, numeros))
    if len(fila) == 1:
        texto = f'{ETIQUETA[h["tono"]]} {ruta}' + (f':{h["linea"]}' if h["linea"] else "") + f' — {h["texto"]}'
        if h["arreglo"]:
            texto += f' → {h["arreglo"]}'
        if numeros:
            texto += (f" Arreglo listo de la pasada de cada noche: {configuracion.comando()} --aplicar {lista} "
                      f"(lo decide {QUIEN}).")
        return texto
    renglones = sorted({g["linea"] for g in fila if g["linea"]})
    cuales = ", ".join(map(str, renglones[:RENGLONES_A_LA_VISTA]))
    if len(renglones) > RENGLONES_A_LA_VISTA:
        cuales += f" y {len(renglones) - RENGLONES_A_LA_VISTA} más"
    nombre = NOMBRE_EN_GRUPO.get(h["regla"], (f'hallazgo «{h["regla"]}»', f'hallazgos «{h["regla"]}»'))
    texto = (f'{ETIQUETA[h["tono"]]} {ruta} — {cantidad(len(fila), *nombre)}'
             + (f" (renglón {cuales})" if len(renglones) == 1 else f" (renglones {cuales})" if renglones else "")
             + f'. El primero: {recortar(h["texto"], LARGO_EJEMPLO)}')
    if numeros:
        texto += (f' → {cantidad(len(numeros), "tiene", "tienen")} el arreglo listo de la pasada de cada noche: '
                  f"{configuracion.comando()} --aplicar {lista} (lo decide {QUIEN}).")
    return texto


def informe(cerebro, hallazgos, maximo=30, segundos=None, avisos_aparte=0):
    cuentas = {t: sum(1 for h in hallazgos if h["tono"] == t) for t in TONOS}
    cuentas["aviso"] += avisos_aparte
    cabeza = f"Médico de la memoria: {cantidad(len(cerebro.nodos), 'nota revisada', 'notas revisadas')}"
    if segundos is not None:
        cabeza += f" en {decimal(segundos)} s"
    cabeza += ". " + ", ".join(cantidad(cuentas[t], *NOMBRE_DEL_TONO[t]) for t in TONOS) + "."
    lineas = [cabeza]
    apartados = len(getattr(cerebro, "descartados", None) or ())
    pie = [f"Descartados a mano (no se muestran): {cantidad(apartados, 'aviso', 'avisos')}; "
           f"{configuracion.comando()} --descartados los lista."] if apartados else []
    if not cerebro.nodos:
        lineas.append(nucleo.donde_busque())
    if not hallazgos:
        if cerebro.nodos:
            lineas.append("En las notas no encontré nada." if avisos_aparte else "No encontré nada.")
        return lineas + pie
    if cuentas["revisar"]:
        pie.append(f"Si un «para revisar» ya está comprobado y la nota no necesita cambios: "
                   f"{configuracion.comando()} --descartar-aviso RUTA:LÍNEA (vuelve si el renglón cambia).")
    uso = uso_de_notas(cerebro) if maximo else {}
    filas = filas_juntas(hallazgos, uso) if maximo else [[h] for h in hallazgos]
    lugar = maximo - 1 if maximo else len(filas)
    if len(filas) <= lugar:
        mostrar = filas
    else:
        fijas = [f for f in filas if f[0]["regla"] in SIEMPRE_EN_CONSOLA]
        resto = [f for f in filas if f[0]["regla"] not in SIEMPRE_EN_CONSOLA]
        elegidas = {id(f) for f in fijas + resto[:max(0, lugar - 1 - len(fijas))]}
        mostrar = [f for f in filas if id(f) in elegidas]
    listos = arreglos_listos() if maximo else {}
    for fila in mostrar:
        lineas.append(texto_fila(cerebro, fila, listos))
    if any(len(f) > 1 for f in mostrar):
        pie.insert(0, "Los del mismo tipo en una misma nota van en un renglón"
                      + (", y primero las notas que la pista más usa" if uso else "")
                      + f"; {configuracion.comando()} --salud --todo los muestra uno por uno.")
    vistos = {id(h) for f in mostrar for h in f}
    if len(vistos) < len(hallazgos):
        afuera = {}
        for h in hallazgos:
            if id(h) not in vistos:
                afuera[h["regla"]] = afuera.get(h["regla"], 0) + 1
        detalle = ", ".join(f"{n} {regla}" for regla, n in sorted(afuera.items(), key=lambda x: (-x[1], x[0])))
        lineas.append(f"… y {len(hallazgos) - len(vistos)} más: {detalle}. "
                      f"Para verlos todos acá: {configuracion.comando()} --salud --todo.")
    return lineas + pie


def lugar_pedido(texto):
    texto = texto.strip().strip("\"'")
    ruta, _, linea = texto.rpartition(":")
    if len(ruta) > 1 and linea.isdigit():
        return ruta, int(linea)
    return texto, None


def donde_esta(cerebro, h):
    return cerebro.por_id[h["nota"]]["ruta"] + (f':{h["linea"]}' if h["linea"] else "")


def guardar_descartados(lista, ruta=None):
    escribir_atomico(ruta or DESCARTADOS, json.dumps({"descartados": lista}, ensure_ascii=False, indent=1) + "\n")


def descartados_rotos():
    error = json_roto(DESCARTADOS)
    if error:
        print(f"Error: {DESCARTADOS} no es un JSON válido ({error}). No lo piso, porque tiene los avisos que ya "
              "descartaste: arreglalo (o borralo, si no lo querés) y probá de nuevo.")
    return bool(error)


def lock_discards():
    fd = tomar_candado(str(DESCARTADOS.with_suffix(".lock")), DISCARD_LOCK_WAIT)
    if fd is None and hay_candados():
        print("Error: otro descarte está guardando y no terminó; volvé a probar en un momento.")
        return False, None
    return True, fd


def main_descartar_aviso(lugares, motivo=""):
    if descartados_rotos():
        return 2
    lugares = [lugares] if isinstance(lugares, str) else list(lugares)
    similar_needed = any(lugar_pedido(lugar)[1] is None for lugar in lugares)
    cerebro = nucleo.desde_disco(con_parecidas=similar_needed, con_entidades=False)
    todos = revisar(cerebro, filtrar=False)
    leidos = {}
    elegidos = []
    failed = False
    for lugar in lugares:
        ruta, linea = lugar_pedido(lugar)
        clave = nucleo.normalizar(ruta)
        aca = [h for h in todos if h["nota"] in cerebro.por_id and h["linea"] == linea
               and nucleo.normalizar(cerebro.por_id[h["nota"]]["ruta"]) == clave]
        nuevos = [(h, c) for h in aca for c in [clave_descarte(cerebro, h, leidos)] if c]
        elegidos += nuevos
        if not nuevos:
            failed = True
            print("Error: " + ("solo se descartan los «para revisar» (las sospechas del médico); los avisos y los graves "
                               "son problemas concretos y se arreglan en la nota (si una ruta falta a propósito, decilo en "
                               "el mismo renglón)." if aca else
                               f"el médico no marca nada en {lugar.strip()}. Copiá RUTA:LÍNEA tal como sale en "
                               f"{configuracion.comando()} --salud."))
    if not elegidos:
        return 2
    locked, fd = lock_discards()
    if not locked:
        return 2
    try:
        if descartados_rotos():
            return 2
        lista = cargar_descartados()
        ya = {clave_guardada(d) for d in lista}
        for h, c in elegidos:
            if c not in ya:
                ya.add(c)
                lista.append({"regla": h["regla"], "ruta": cerebro.por_id[h["nota"]]["ruta"], "linea": h["linea"] or 0,
                              "huella": c[2], "motivo": motivo.strip()[:300], "fecha": time.strftime("%Y-%m-%d")})
            print(f'Descartado: {ETIQUETA[h["tono"]].strip()} {donde_esta(cerebro, h)} — {citar(h["texto"], 160)} '
                  "Ya no sale en --salud, la página ni la pista; si ese renglón cambia, vuelve a revisarse.")
        guardar_descartados(lista)
    finally:
        soltar_candado(fd)
    return 2 if failed else 0


def main_descartados():
    lista = cargar_descartados()
    if not lista:
        print("No hay avisos del médico descartados a mano.")
        return 0
    cerebro = nucleo.desde_disco(con_parecidas=any(d["regla"] == "memoriasParecidas" for d in lista),
                                 con_entidades=False)
    leidos = {}
    vigentes = {}
    for h in revisar(cerebro, filtrar=False):
        clave = clave_descarte(cerebro, h, leidos)
        if clave:
            vigentes.setdefault(en_familia(clave), []).append((clave[1], h))
    print(f"Avisos del médico descartados a mano: {len(lista)}.")
    for d in lista:
        propia = clave_guardada(d)
        hallados = vigentes.get(en_familia(propia), [])
        estado = ("callado" if any(ruta == propia[1] for ruta, _ in hallados)
                  else "callado; el renglón pasó a " + ", ".join(
                      f'{Path(cerebro.por_id[h["nota"]]["ruta"]).name}:{h["linea"]}' for _, h in hallados) if hallados
                  else "ya no aplica (el renglón cambió o el médico dejó de marcarlo)")
        motivo = f' · motivo: {citar(d["motivo"], 160)}' if d.get("motivo") else ""
        donde = d["ruta"] + (f':{d["linea"]}' if d.get("linea") else "")
        print(f'  {donde} · {d["regla"]} · {d.get("fecha", "")} · {estado}{motivo}')
    print(f"Para que uno vuelva a salir: {configuracion.comando()} --recuperar-aviso RUTA:LÍNEA.")
    return 0


def main_recuperar_aviso(lugar):
    if descartados_rotos():
        return 2
    ruta, linea = lugar_pedido(lugar)
    clave = nucleo.normalizar(ruta)
    locked, fd = lock_discards()
    if not locked:
        return 2
    try:
        lista = cargar_descartados()
        quedan = [d for d in lista
                  if not (nucleo.normalizar(d["ruta"]) == clave and (d.get("linea") or None) == linea)]
        if len(quedan) == len(lista):
            print(f"Error: no hay ningún aviso descartado en {lugar.strip()} "
                  f"({configuracion.comando()} --descartados los lista).")
            return 2
        guardar_descartados(quedan)
    finally:
        soltar_candado(fd)
    print(f"Listo: {cantidad(len(lista) - len(quedan), 'aviso vuelve', 'avisos vuelven')} a salir en {lugar.strip()}.")
    return 0
