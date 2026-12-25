import json
import os
import re
import subprocess
import sys
from pathlib import Path

import archivos
import configuracion
import donde
import permisos
import procesos

OPTIONS = ("--auto", "--si", "--forzar")
DEFAULT_AGENT_TOKENS_PER_HOUR = 10000000
GIT_TIMEOUT = 5.0
MAX_TRIES = 3
RE_TOKENS = re.compile(r"\d+|\d{1,3}(?:[.,]\d{3})+")
HELP_TEXT = """Uso: neuromapa init [--auto] [--forzar]

Arma tu config.json sin editar JSON: propone la carpeta de git en la que estás como proyecto y te pregunta, con la
respuesta recomendada al apretar Enter, si quieres el freno de agentes (por defecto no) y su tope.

  --auto, --si   no pregunta nada: agrega el proyecto y no activa el freno (también pasa solo si no hay una terminal)
  --forzar       empieza de cero en vez de mezclar con tu config.json (antes deja una copia en respaldos/)

Si ya tienes un config.json, lo mezcla: agrega el proyecto si falta y no toca lo demás."""


def detect_repository(folder):
    try:
        process = procesos.correr(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], timeout=GIT_TIMEOUT,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                  errors="replace")
    except (OSError, subprocess.SubprocessError):
        return None
    top = (process.stdout or "").strip()
    return top if process.returncode == 0 and top and os.path.isdir(top) else None


def has_terminal():
    stream = sys.stdin
    try:
        if stream is None or not stream.isatty():
            return False
        if os.name != "nt":
            return True
        import ctypes
        import msvcrt
        mode = ctypes.c_ulong()
        return bool(ctypes.windll.kernel32.GetConsoleMode(msvcrt.get_osfhandle(stream.fileno()), ctypes.byref(mode)))
    except (AttributeError, OSError, ValueError):
        return False


def fold_path(path):
    folded = os.path.normcase(os.path.realpath(path))
    return folded.casefold() if sys.platform in ("win32", "darwin") else folded


def same_path(a, b):
    return fold_path(a) == fold_path(b)


def in_plugin_cache(folder):
    parts = [p.lower() for p in Path(folder).parts]
    return any(parts[i:i + 2] == ["plugins", "cache"] for i in range(len(parts)))


def target_path():
    chosen = os.environ.get("CEREBRO_CONFIG", "").strip()
    path = Path(donde.config()[0])
    if chosen or donde.del_plugin() or not in_plugin_cache(donde.CODIGO) or not same_path(path.parent, donde.CODIGO):
        return path, ""
    if path.is_file():
        return path, "in_cache"
    if donde.apuntada():
        return path, ""
    data = os.path.join(donde.carpeta_de_claude(), "plugins", "data", f"{donde.PLUGIN}-{donde.PLUGIN}")
    return Path(data) / "config.json", "redirected"


def ask(question, label, input_fn):
    try:
        answer = input_fn(f"{question} [{label}]: ")
    except EOFError:
        return ""
    return (answer or "").strip()


def ask_yes_no(question, default_yes, input_fn):
    label = "S/n" if default_yes else "s/N"
    for _ in range(MAX_TRIES):
        answer = ask(question, label, input_fn).lower()
        if not answer:
            return default_yes
        if answer in ("s", "si", "sí", "y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Responde s o n (o Enter para la recomendada).")
    return default_yes


def ask_tokens(input_fn):
    for _ in range(MAX_TRIES):
        answer = ask("Tope de tokens de los agentes por hora", f"{DEFAULT_AGENT_TOKENS_PER_HOUR:,}".replace(",", "."),
                     input_fn).replace(" ", "")
        if not answer:
            return DEFAULT_AGENT_TOKENS_PER_HOUR
        if RE_TOKENS.fullmatch(answer):
            value = int(re.sub(r"[.,]", "", answer))
            if value > 0:
                return value
        print("Tiene que ser un número entero mayor que cero, como 10000000 o 10.000.000.")
    return None


def read_existing(path):
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise configuracion.ConfigInvalida(f"{path} no se puede leer como JSON ({error}); arréglalo, o corre "
                                           "«neuromapa init --forzar» para empezar de cero (antes deja una copia)")
    if not isinstance(data, dict):
        raise configuracion.ConfigInvalida(f"{path} tiene que ser un objeto JSON; arréglalo, o corre "
                                           "«neuromapa init --forzar» para empezar de cero (antes deja una copia)")
    return data


def merge_config(existing, repository, agent_tokens, base):
    data = dict(existing)
    summary = {"project_added": False, "brake": "sin freno"}
    if repository:
        projects = data.get("proyectos")
        if not isinstance(projects, list):
            projects = [] if projects is None else None
        if projects is None:
            raise configuracion.ConfigInvalida("«proyectos» del config.json tiene que ser una lista; arréglalo antes de "
                                               "seguir")
        known = any(isinstance(p, dict) and isinstance(p.get("raiz"), str) and p["raiz"]
                    and same_path(configuracion.resolver(p["raiz"], base), repository) for p in projects)
        if not known:
            projects = projects + [{"raiz": Path(repository).as_posix(), "alias": Path(repository).name}]
            summary["project_added"] = True
        data["proyectos"] = projects
    if data.get("freno") is not None:
        summary["brake"] = "el que ya tenías"
    elif agent_tokens:
        data["freno"] = {"tokens_de_agentes_por_hora": agent_tokens, "workflow_siempre": False}
        summary["brake"] = f"tope de {agent_tokens:,} tokens por hora".replace(",", ".")
    elif "freno" in data:
        summary["brake"] = "tu config tenía «freno» vacío (null): sigue sin freno"
    return data, summary


def check_command():
    command = configuracion.comando()
    return "neuromapa chequeo" if command == "neuromapa" else f"{command} --chequeo"


def run(arguments, input_fn=input, interactive=None, folder=None):
    if "--help" in arguments or "-h" in arguments:
        print(HELP_TEXT)
        return 0
    unknown = [a for a in arguments if a not in OPTIONS]
    if unknown:
        print(f"neuromapa init no conoce {' '.join(unknown)}. Opciones: {', '.join(OPTIONS)}.", file=sys.stderr)
        return 2
    automatic = "--auto" in arguments or "--si" in arguments
    if interactive is None:
        interactive = has_terminal()
    if not automatic and not interactive:
        print("No hay una terminal para preguntarte: sigo con los valores recomendados (--auto).")
        automatic = True
    path, where = target_path()
    repository = detect_repository(folder or os.getcwd())
    try:
        existing = {} if "--forzar" in arguments else read_existing(path)
    except configuracion.ConfigInvalida as error:
        print(f"Neuromapa init no pudo seguir: {error}.", file=sys.stderr)
        return 1
    add_project, want_brake, agent_tokens = bool(repository), False, 0
    if not automatic:
        try:
            print("Neuromapa init: armo tu config.json. Enter acepta lo recomendado.")
            if repository:
                add_project = ask_yes_no(f"¿Agregar el proyecto {repository}?", True, input_fn)
            else:
                print("No estás dentro de un repositorio git: no hay proyecto que proponer (puedes correr esto de nuevo "
                      "desde la carpeta de uno).")
            want_brake = ask_yes_no("¿Activar el freno de agentes (pregunta antes de lanzar agentes cuando ya gastaron "
                                    "mucho)?", False, input_fn)
            agent_tokens = ask_tokens(input_fn) if want_brake else 0
        except KeyboardInterrupt:
            print("\nCancelado: no escribí nada.", file=sys.stderr)
            return 130
        if want_brake and agent_tokens is None:
            print("No activé el freno: el tope no era un número válido. Puedes volver a correr init.")
    elif not repository:
        print("No estás dentro de un repositorio git: no agrego ningún proyecto.")
    if not want_brake or not agent_tokens:
        agent_tokens = 0
    try:
        data, summary = merge_config(existing, repository if add_project else None, agent_tokens, path.parent)
        configuracion.armar(data, path.parent)
    except configuracion.ConfigInvalida as error:
        print(f"Neuromapa init no escribió nada: {error}.", file=sys.stderr)
        return 1
    try:
        on_disk = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else None
    except (OSError, ValueError):
        on_disk = None
    if on_disk == data:
        print(f"{path} ya estaba como lo quieres: no hacía falta cambiar nada.")
        return 0
    backup = None
    if path.is_file():
        backup = archivos.backup_state_file(path, force=True)
        if backup is None:
            print(f"Neuromapa init no escribió nada: no pude dejar una copia de {path} antes de cambiarlo.",
                  file=sys.stderr)
            return 1
    permisos.crear(path.parent)
    archivos.escribir_atomico(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    try:
        loaded = configuracion.cargar(path)
    except configuracion.ConfigInvalida as error:
        print(f"Escribí {path}, pero no pasa la validación: {error}.", file=sys.stderr)
        return 1
    if where == "redirected":
        try:
            archivos.escribir_atomico(path.parent / donde.APUNTE, f"{path.parent}\n")
        except OSError:
            print(f"El config quedó en {path}, pero no pude dejar el apunte: la consola puede no encontrarlo.")
    elif where == "in_cache":
        print(f"Ojo: este config.json vive dentro de la carpeta del plugin ({path.parent}) y se pierde al actualizarlo.")
    if backup:
        print(f"Copia del config anterior: {backup}")
    names = ", ".join(p["alias"] for p in loaded["proyectos"]) or "ninguno"
    added = "agregado" if summary["project_added"] else "sin cambios"
    print(f"Listo, escribí {path}: proyectos {names} ({added}); freno: {summary['brake']}.")
    print(f"Para ver cómo quedó todo, corre: {check_command()}")
    return 0


def main():
    return run(sys.argv[1:])
