from humo import (base, ajustes, aprendizaje, busqueda, casos_raros, citas_de_ruta, consola, diagnostico, edit_notices, en_vivo,
                  ignorados, inicio, instalacion, ordenar_notas, pagina, partir, pasada, pista, plugin, propiedades,
                  server_fixes, versiones)
from humo.base import *
from humo.ajustes import *
from humo.aprendizaje import *
from humo.busqueda import *
from humo.casos_raros import *
from humo.citas_de_ruta import *
from humo.consola import *
from humo.diagnostico import *
from humo.edit_notices import *
from humo.en_vivo import *
from humo.ignorados import *
from humo.inicio import *
from humo.instalacion import *
from humo.ordenar_notas import *
from humo.pagina import *
from humo.partir import *
from humo.pasada import *
from humo.pista import *
from humo.plugin import *
from humo.propiedades import *
from humo.server_fixes import *
from humo.versiones import *

base.PARTES.extend([ajustes, aprendizaje, busqueda, casos_raros, citas_de_ruta, consola, diagnostico, edit_notices, en_vivo,
                    ignorados, inicio, instalacion, ordenar_notas, pagina, partir, pasada, pista, plugin, propiedades, server_fixes,
                    versiones])


def paso(nombre, funcion, *argumentos):
    try:
        return funcion(*argumentos)
    except Exception as error:
        print(traceback.format_exc().rstrip())
        probar(f"{nombre} corrió entero", False, f"{type(error).__name__}: {error}")
        return None


def run_path_checks(t):
    paso("neuromapa init", check_init_wizard, t)
    paso("las notas citadas por un enlace", check_note_through_link, t)
    paso("el costo de las rutas citadas", check_cited_path_cost, t)
    paso("las citas con rutas de Windows", check_path_citations, t)
    paso("la pestaña Historial de una nota", check_note_history_route, t)


def main():
    parser = argparse.ArgumentParser(description="Arma un cerebro con notas inventadas y revisa que todo responda.")
    parser.add_argument("--dejar", action="store_true", help="no borra la carpeta de prueba, para mirarla")
    parser.add_argument("--behind-alias", action="store_true", help=argparse.SUPPRESS)
    argumentos = parser.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    comienzo = time.perf_counter()
    t = Path(tempfile.mkdtemp(prefix="cerebro-humo-"))
    print(f"Prueba de humo de Neuromapa · carpeta de prueba: {t}")
    try:
        armar_carpeta(t)
        con_git = crear_repo(t / "proyecto")
        aislado = paso("el aislamiento", lambda: aislar(t) or revisar_aislamiento(t))
        if not aislado:
            print("\nFrené acá: algo apunta a las carpetas reales y la prueba podría escribir en ellas.")
        elif argumentos.behind_alias:
            run_path_checks(t)
        else:
            paso("el hook", revisar_hook, t)
            paso("el candado en Mac y Linux", revisar_candado_posix, t)
            paso("los permisos de las carpetas", revisar_permisos, t)
            paso("exportar", revisar_exportar, t)
            paso("el chequeo de la instalación", revisar_chequeo, t)
            paso("neuromapa init", check_init_wizard, t)
            paso("las bibliotecas locales", revisar_librerias, t)
            paso("Python 3.10", revisar_python_310)
            datos, html = paso("la página", generar_pagina, t) or ({}, "")
            paso("el cerebro", revisar_cerebro, datos)
            paso("la vista resumen y lo deducido", revisar_resumen_y_deducidas, html)
            paso("la configuración", revisar_configuracion, t)
            paso("los handoffs", revisar_handoffs, t)
            cerebro = paso("el armado del cerebro", armar_cerebro, t)
            if cerebro is not None:
                paso("el médico", revisar_medico, cerebro, con_git)
                paso("los problemas ya resueltos", revisar_resuelto, t)
                paso("las anclas movidas", revisar_anclas_movidas, t)
                paso("los descartes de parecidas", check_similar_notes_discard, t)
                paso("los números de los hechos", check_fact_numbers, t)
                paso("los tramos de código", check_code_spans_reuse, t)
                paso("los avisos de la lectura anterior", check_stale_listing_notices, t)
                paso("el candado del historial", check_history_lock, t)
                paso("las notas citadas por un enlace", check_note_through_link, t)
                paso("el costo de las rutas citadas", check_cited_path_cost, t)
                paso("los enlaces del índice con espacios", check_index_links_with_spaces, t)
                paso("las anclas corridas dudosas", check_shifted_anchor_guesses, t)
                paso("las citas con rutas de Windows", check_path_citations, t)
                paso("los archivos de datos rotos", revisar_datos_rotos, cerebro, t)
                paso("el buscador", revisar_buscador, cerebro, t)
                paso("el orden de la pista", revisar_orden_pista, cerebro, t)
                paso("las fichas", revisar_fichas, cerebro, t)
                paso("el conector de la app", revisar_conector, t)
                paso("parecidas y entidades", revisar_parecidas_y_entidades, cerebro, t)
                paso("las rutas de red", revisar_rutas_de_red, t)
                paso("los topes de tamaño", revisar_topes_de_tamano, t)
                paso("los procesos de fondo", revisar_procesos_de_fondo, t)
                paso("el candado del registro ocupado", revisar_candado_ocupado, t)
                paso("las semillas de Python", revisar_semillas, t)
                paso("las rutas de una carpeta temporal", revisar_rutas_temporales, t)
                paso("las copias de conflicto", revisar_copias_de_conflicto, t)
                paso("los acentos NFC y NFD", revisar_acentos, t)
                paso("las notas gemelas por mayúsculas", revisar_gemelas, t)
                paso("el archivo .neuromapaignore", check_ignore_file, t)
                paso("las propiedades de Obsidian", check_obsidian_properties, t)
                paso("los enlaces con la ruta completa", revisar_enlace_con_ruta_completa, t)
                paso("las fechas relativas", revisar_tiempo_relativo, t)
                paso("las funciones como entidades", revisar_simbolos, t)
                paso("los detalles de lectura", revisar_detalles_de_lectura, t)
                paso("un enlace a una nota fuera del mapa", revisar_enlace_afuera, t)
                paso("la misma memoria en otra carpeta", revisar_invariancia, t)
                paso("las notas mal guardadas", revisar_codificaciones, t)
                paso("las carpetas sin alias", revisar_raices_sin_alias, t)
                paso("una carpeta sin permiso", revisar_carpeta_sin_permiso, t)
                paso("una fecha de archivo rara", revisar_fecha_rara, t)
                paso("la escritura segura", revisar_escritura_segura, t)
                paso("el respaldo del estado", check_state_backups, t)
                paso("el tope de tiempo de git", revisar_tope_de_procesos, t)
                paso("dormir", revisar_dormir, t)
                paso("aplicar con copia", check_apply_backup, t)
                paso("dormir con Claude", revisar_dormir_claude, t)
            paso("el mapa", revisar_mapa, t)
            paso("el JavaScript", revisar_js, t, html)
            paso("las parecidas a la vista", check_similar_top, t, html)
            paso("copiar para Claude y solo problemas", check_claude_context, t, html)
            paso("la página abierta", revisar_pagina_abierta, t, datos, html)
            paso("los registros", revisar_registros, t)
            paso("el servidor", revisar_servidor, t)
            paso("lo en vivo", revisar_vivo, t)
            paso("las rutas detrás de un enlace", check_behind_alias, t)
            paso("la demo", revisar_demo, t)
            paso("la demo en inglés", revisar_demo_en, t)
            paso("los hechos aprobados", check_fact_list_end, t)
            paso("la memoria con pruebas", revisar_pruebas, t)
            paso("el hook que sirve el Cerebro", revisar_servir, t)
            paso("una nota que intenta meter órdenes", revisar_pista_hostil, t)
            paso("los problemas arreglados", revisar_arreglados, t)
            paso("el aprendizaje", revisar_aprender, t)
            paso("los choques entre chats", revisar_choques, t)
            paso("el aviso al editar código", revisar_recuerdo, t)
            paso("recordar guardar", revisar_guardar, t)
            paso("historial de la memoria", revisar_historial, t)
            paso("la pestaña Historial de una nota", check_note_history_route, t)
            paso("qué dato cambió y cuándo", revisar_vigencia, t)
            paso("ordenar una nota larga", revisar_ordenar, t)
            paso("cambiarle el nombre a una nota", revisar_renombrar, t)
            paso("los bytes al reescribir notas", revisar_bytes_al_reescribir, t)
            paso("una bóveda de Obsidian", revisar_obsidian, t)
            paso("renglones del índice con varias notas", revisar_indice_juntado, t)
            paso("partir sola la memoria casi llena", revisar_partir_sola, t)
            paso("una memoria que se llena durante el día", revisar_memoria_llena, t)
            paso("partir sola aunque no haya nada viejo", revisar_partir_siempre, t)
            paso("lo pendiente no se archiva", check_pending_stays, t)
            paso("releer solo si hace falta", check_reload_only_when_needed, t)
            paso("lo resuelto con condición", check_qualified_settled, t)
            paso("salvo, resta y no se probó", check_except_forms, t)
            paso("nunca más resuelto que antes", check_never_more_settled, t)
            paso("un renglón enorme", check_long_line_speed, t)
            paso("reservas y oraciones partidas", check_stricter_words_and_split_sentences, t)
            paso("partes en una carpeta con espacios", check_spaced_part_link, t)
            paso("archivar con espacios, ida y vuelta", check_spaced_round_trip, t)
            paso("velocidad de las expresiones de enlaces", check_link_patterns_speed, t)
            paso("una nota con paréntesis", check_parenthesis_link, t)
            paso("los mismos enlaces que antes", check_link_patterns_equivalence, t)
            paso("un cambio de nombre trabado", check_stuck_rename, t)
            paso("las historias en orden", check_history_order, t)
            paso("un renglón del índice por nota", check_one_line_per_note, t)
            paso("dos procesos a la vez", check_two_writers, t)
            paso("el corte y las tablas", check_table_cuts, t)
            paso("lo hecho a medias", check_unfinished_words, t)
            paso("más maneras de decir pendiente", check_more_pending_words, t)
            paso("partir sola en varias partes", revisar_partir_en_varias, t)
            paso("un renglón más grande que una lectura", revisar_renglon_gigante, t)
            paso("tablero de pendientes", revisar_pendientes, t)
            paso("reglas por carpeta", revisar_reglas, t)
            paso("recetas que pueden ser skills", revisar_recetas, t)
            paso("buscar en las charlas viejas", revisar_buscar_charlas, t)
            paso("ver y olvidar lo aprendido", revisar_olvidar, t)
            paso("el gasto y el freno de mano", revisar_gasto, t)
            paso("los topes y filtros de respaldo", revisar_respaldos, t)
            paso("las lecciones", revisar_lecciones, t)
            paso("el plugin", revisar_plugin, t)
            paso("las opciones que se nombran", revisar_opciones_nombradas, t)
            paso("lo que se le pasa a una skill", revisar_argumentos_de_skills, t)
            paso("las listas espejo", revisar_tablas_espejo, t)
            paso("el puerto ocupado", check_busy_port_fallback, t)
            paso("el tiempo de la primera lectura de charlas", check_chat_import_budget, t)
            paso("lo aprendido guardado compacto", check_compact_learned_file, t)
            paso("una firma con una hora enorme", check_huge_signature, t)
            paso("los restos en pendientes", check_orphan_pending, t)
            paso("un nombre de evento que no es texto", check_odd_event_name, t)
            paso("una firma repetida", check_signature_reuse, t)
            paso("una conexión que se queda callada", check_idle_connection, t)
            paso("los temporales huérfanos", check_orphan_temps, t)
            paso("la poda de registros dentro del hook", check_prune_in_hook, t)
            paso("una consulta larga al servidor", check_long_query, t)
            paso("lo que carga el hook", check_light_hook_imports, t)
            paso("el tiempo de la pista sin servidor", check_slow_index_budget, t)
            paso("el tiempo del aviso de dato viejo", check_slow_index_old_fact, t)
            paso("la firma de las búsquedas", check_single_use_queries, t)
            paso("el aviso de MCP y la pregunta", check_server_notice_line, t)
    finally:
        if argumentos.dejar:
            print(f"\nLa carpeta de prueba queda en {t}")
        elif not borrar_carpeta(t):
            print(f"\nNo pude borrar del todo la carpeta de prueba: {t}")
    bien = sum(resultados)
    segundos = format(time.perf_counter() - comienzo, ".1f").replace(".", ",")
    print(f"\n{bien} de {len(resultados)} pruebas bien ({segundos} s).")
    if salteadas:
        print(f"Sin probar en esta compu ({len(salteadas)}): {'; '.join(salteadas)}.")
    return 0 if resultados and bien == len(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
