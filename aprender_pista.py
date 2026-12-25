import math
import time

import registro
from archivos import es_sensible, leer_objeto_json
from registro import numero

from aprender_comun import (APOYO, ARCHIVO, A_MANO, CODE_SUPPORT, COLA, FUERZA_CODIGO, FUERZA_MINIMA, HISTORY_WEIGHT, MEDIA_RECIENTE,
                            MINIMO_PROYECTO,
                            MOSTRADAS_MINIMAS, PARTES_CORTO, PARTE_PROYECTO, PESO_GENERAL, PESO_RECIENTE, PREMIO_PISTA,
                            READABLE_VERSIONS, RECIENTE, TOQUES, VECINOS, clave, en_vivo, es_de_codigo, es_nota, es_temporal, nombre, prendido,
                            learned_genes, proyecto_de, pruebas, raices, raiz_de, rutas_de, util)
from aprender_memoria import Memoria


class Lazos:
    def __init__(self, lazos, veces, support=APOYO):
        self.lazos = lazos
        self.veces = veces
        self.support = support

    def fuerza(self, a, b):
        w = self.lazos.get(a, {}).get(b, 0.0)
        if not w:
            return 0.0
        juntas = min(1.0, w / math.sqrt(max(self.veces.get(a, 0.0), w) * max(self.veces.get(b, 0.0), w)))
        return juntas * w / (w + self.support)

    def usados(self, a):
        vecinos = self.lazos.get(a, {})
        if len(vecinos) <= VECINOS:
            return vecinos
        return dict(sorted(vecinos.items(), key=lambda x: (-x[1], x[0]))[:VECINOS])

    def vecinos(self, a, filtro=None, apoyo=None):
        apoyo = self.support if apoyo is None else apoyo
        salida = [(self.fuerza(a, b), b) for b, w in self.usados(a).items()
                  if w >= apoyo and (filtro is None or filtro(b))]
        return sorted((x for x in salida if x[0] > 0), key=lambda x: (-x[0], x[1]))

    def pares(self, apoyo=None):
        apoyo = self.support if apoyo is None else apoyo
        vistos = set()
        salida = []
        for a in self.lazos:
            for b, w in self.usados(a).items():
                if w >= apoyo and (b, a) not in vistos:
                    vistos.add((a, b))
                    salida.append((self.fuerza(a, b), a, b))
        return sorted(salida, key=lambda x: (-x[0], x[1], x[2]))


class Aprendido(Lazos):
    def __init__(self, datos=None, memoria=None):
        memoria = memoria if memoria is not None else Memoria(datos)
        super().__init__(memoria.lazos, memoria.veces, memoria.support)
        self.viejo = Lazos(memoria.viejo_lazos, memoria.viejo_veces, memoria.support)
        self.half_life = memoria.half_life
        self.charlas = memoria.charlas
        self.pistas = memoria.pistas
        self.codigo = memoria.codigo
        self.rutas = memoria.rutas
        self.dias = memoria.dias
        self.hecho = memoria.hecho
        self.proyectos = memoria.proyectos
        self._delicados = {}

    def delicado(self, c):
        if c not in self._delicados:
            self._delicados[c] = es_sensible(self.rutas.get(c, c))
        return self._delicados[c]

    def pares(self, apoyo=None):
        return [x for x in super().pares(apoyo) if not self.delicado(x[1]) and not self.delicado(x[2])
                and not es_temporal(x[1]) and not es_temporal(x[2])]

    @classmethod
    def de_memoria(cls, memoria):
        return cls(memoria=memoria)

    def tasa_general(self):
        if not hasattr(self, "_tasa"):
            mostradas = sum(par[0] for par in self.pistas.values())
            self._tasa = None if mostradas < MOSTRADAS_MINIMAS else sum(par[1] for par in self.pistas.values()) / mostradas
        return self._tasa

    def parte(self, chat, donde):
        cuenta = self.proyectos.get(chat, {})
        total = sum(cuenta.values())
        return cuenta.get(donde, 0.0) / total if total >= MINIMO_PROYECTO else 1.0

    def vecinos(self, a, filtro=None, apoyo=None, respaldo=True, minimo=0.0, support=None):
        if self.delicado(a):
            return []

        def limpio(b):
            return not self.delicado(b) and (filtro is None or filtro(b))

        mine = Lazos(self.lazos, self.veces, support) if support else super()
        old = Lazos(self.viejo.lazos, self.viejo.veces, support) if support else self.viejo
        apoyo = support if support and apoyo is None else apoyo
        propios = [x for x in mine.vecinos(a, limpio, apoyo) if x[0] >= minimo]
        if propios or not respaldo:
            return self.by_history(propios)
        return self.by_history([x for x in old.vecinos(a, limpio, apoyo) if x[0] >= minimo])

    def track_record(self, b):
        record = self.pistas.get(b) or self.codigo.get(b) or self.codigo.get(nombre(b))
        if not record:
            return 1.0
        shown = max(0.0, record[0])
        used = min(shown, max(0.0, record[1]))
        return (((used + 1.0) / (shown + 2.0)) / 0.5) ** HISTORY_WEIGHT

    def by_history(self, scored):
        if not HISTORY_WEIGHT:
            return scored
        return sorted(scored, key=lambda x: (-x[0] * self.track_record(x[1]), x[1]))

    def visible(self, c):
        ruta = self.rutas.get(c, c)
        partes = ruta.replace("\\", "/").rstrip("/").split("/")
        return "/".join(partes[-2:]) if len(partes) > 1 else ruta

    def corto(self, c):
        if getattr(self, "_por_nombre", None) is None:
            self._por_nombre = {}
            for x in self.rutas:
                self._por_nombre.setdefault(nombre(x), []).append(x.split("/"))
        partes = self.rutas.get(c, c).replace("\\", "/").rstrip("/").split("/")
        mias = c.split("/")
        otras = [x for x in self._por_nombre.get(nombre(c), ()) if x != mias]
        k = 1
        while k < min(len(partes), PARTES_CORTO) and any(x[-k:] == mias[-k:] for x in otras):
            k += 1
        return "/".join(partes[-k:])


def cola_de(archivo, largo):
    try:
        with open(archivo, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - largo))
            return f.read()
    except OSError:
        return b""


def cola_del_registro(carpeta, ahora):
    crudo = cola_de(carpeta / "eventos.jsonl", COLA)
    if len(crudo) < COLA:
        rotados = []
        for archivo in carpeta.glob("eventos-*.jsonl"):
            try:
                fecha = archivo.stat().st_mtime
            except OSError:
                continue
            if ahora - fecha <= RECIENTE:
                rotados.append((fecha, archivo))
        if rotados:
            crudo = cola_de(max(rotados)[1], COLA - len(crudo)) + b"\n" + crudo
    return crudo


def eventos_recientes(carpeta, ahora):
    crudo = cola_del_registro(carpeta, ahora)
    return list(registro.eventos(crudo.split(b"\n"), ahora - RECIENTE)) if crudo else []


def compactada(eventos, sesion):
    return max((numero(ev.get("t")) for ev in eventos if ev.get("e") == "compacta" and ev.get("s") == sesion), default=0.0)


def leidas_por(eventos, sesion):
    sesion = str(sesion or "")[:8]
    if not sesion:
        return {}
    desde = compactada(eventos, sesion)
    salida = {}
    for ev in eventos:
        if ev.get("s") != sesion or ev.get("e", "post") != "post" or ev.get("k") not in ("leer", "crear") \
                or numero(ev.get("t")) <= desde:
            continue
        r = ev.get("r")
        parcial = isinstance(r, list) and len(r) == 3 and all(type(x) is int for x in r) and 0 < r[1] < r[2]
        tramo = (r[0], r[0] + r[1] - 1) if parcial else None
        for ruta in rutas_de(ev):
            c = clave(ruta)
            if es_nota(c):
                salida.setdefault(c, []).append(tramo)
    return salida


def servidas_por(eventos, sesion):
    sesion = str(sesion or "")[:8]
    if not sesion:
        return set()
    desde = compactada(eventos, sesion)
    salida = set()
    for ev in eventos:
        if ev.get("s") == sesion and ev.get("e") == "aviso" and numero(ev.get("t")) > desde:
            for campo in ("fs", "na"):
                lista = ev.get(campo)
                salida.update(clave(r) for r in (lista if isinstance(lista, list) else ()) if isinstance(r, str))
    return salida


def tramos_servidos_por(eventos, sesion):
    sesion = str(sesion or "")[:8]
    if not sesion:
        return set()
    desde = compactada(eventos, sesion)
    salida = set()
    for ev in eventos:
        fs, fp = ev.get("fs"), ev.get("fp")
        if ev.get("s") != sesion or ev.get("e") != "aviso" or numero(ev.get("t")) <= desde \
                or not isinstance(fs, list) or not isinstance(fp, list) or len(fs) != len(fp):
            continue
        for ruta, motivo in zip(fs, fp):
            if isinstance(ruta, str) and isinstance(motivo, list) and len(motivo) >= 3:
                salida.add((clave(ruta), motivo[1], motivo[2]))
    return salida


def recientes(carpeta, cwd, lista, ahora=None, sesion="", eventos=None):
    ahora = time.time() if ahora is None else ahora
    eventos = eventos_recientes(carpeta, ahora) if eventos is None else eventos
    if not eventos:
        return {}
    raiz = raiz_de(clave(cwd), lista)
    de_prueba = pruebas(carpeta)
    sesion = str(sesion or "")[:8]
    comprimida = compactada(eventos, sesion)
    salida = {}
    for ev in eventos:
        t = numero(ev.get("t"))
        if ev.get("z") or str(ev.get("s") or "") in de_prueba or ev.get("e", "post") != "post" \
                or ev.get("k") not in TOQUES or raiz_de(clave(ev.get("c") or ""), lista) != raiz:
            continue
        if sesion and ev.get("s") == sesion and t > comprimida and ahora - t <= A_MANO:
            continue
        peso = 0.5 ** (max(0.0, ahora - t) / MEDIA_RECIENTE)
        for ruta in rutas_de(ev):
            c = clave(ruta)
            if util(c) and peso > salida.get(c, 0.0):
                salida[c] = peso
    return salida


class Contexto:
    def __init__(self, aprendido, cercanos=None, proyecto=None, lista=(), leidas=None, cwd="", servidas=None, tramos=None):
        self.aprendido = aprendido
        self.recientes = cercanos or {}
        self.proyecto = proyecto
        self.lista = list(lista)
        self.leidas = leidas or {}
        self.cwd = clave(cwd).rstrip("/") if cwd else ""
        self.servidas = servidas or set()
        self.tramos = tramos or set()

    def ya_servida(self, ruta):
        return clave(ruta) in self.servidas

    def ya_servido_igual(self, ruta, linea, fin):
        return (clave(ruta), linea, fin) in self.tramos

    def arriba_del_chat(self, ruta):
        carpeta = clave(ruta).rsplit("/", 1)[0]
        return not self.cwd or self.cwd == carpeta or self.cwd.startswith(carpeta + "/")

    def ya_leido(self, ruta, desde, hasta):
        return any(t is None or (t[0] <= desde and hasta <= t[1]) for t in self.leidas.get(clave(ruta), ()))

    def de_aca(self, c):
        return es_de_codigo(c) and (self.proyecto is None or
                                    self.aprendido.parte(self.proyecto, proyecto_de(c, self.lista)) >= PARTE_PROYECTO)

    def factor(self, ruta):
        c = clave(ruta)
        f = 1.0
        par = self.aprendido.pistas.get(c) if self.aprendido else None
        general = self.aprendido.tasa_general() if self.aprendido else None
        if par and par[0] >= MOSTRADAS_MINIMAS and general is not None and general < 1:
            tasa = (par[1] + PESO_GENERAL * general) / (par[0] + PESO_GENERAL)
            if tasa > general:
                f *= 1 + PREMIO_PISTA * min(1.0, (tasa - general) / (1 - general))
        return f * (1 + PESO_RECIENTE * self.recientes.get(c, 0.0))

    def junto_con(self, ruta, valida):
        if not self.aprendido:
            return []
        return self.aprendido.vecinos(clave(ruta), lambda b: es_nota(b) and valida(b), minimo=FUERZA_MINIMA)

    def codigo_de_nota(self, ruta):
        if not self.aprendido:
            return {}
        salida = {}
        for f, b in self.aprendido.vecinos(clave(ruta), es_de_codigo, support=CODE_SUPPORT):
            salida[nombre(b)] = max(f, salida.get(nombre(b), 0.0))
        return salida

    def codigo_con(self, rutas):
        if not self.aprendido:
            return []
        suma = {}
        for ruta in rutas:
            for f, b in self.aprendido.vecinos(clave(ruta), self.de_aca, minimo=FUERZA_CODIGO, support=CODE_SUPPORT):
                previo = suma.get(b, (0.0, ruta))
                suma[b] = (previo[0] + f, previo[1] if previo[0] >= f else ruta)
        return sorted(((f, b, self.aprendido.rutas.get(b, b), semilla) for b, (f, semilla) in suma.items()),
                      key=lambda x: (-x[0], x[1]))


def contexto(cwd=None, sesion="", sin_aprendido=False):
    if not prendido():
        return None
    try:
        carpeta = en_vivo()
        aprendido = None if sin_aprendido else cargar(carpeta)
        lista = raices()
        eventos = eventos_recientes(carpeta, time.time()) if cwd or sesion else []
        cercanos = recientes(carpeta, cwd, lista, sesion=sesion, eventos=eventos) if cwd else {}
        leidas = leidas_por(eventos, sesion)
        servidas = servidas_por(eventos, sesion)
        tramos = tramos_servidos_por(eventos, sesion)
    except Exception:
        return None
    return Contexto(aprendido, cercanos, proyecto_de(clave(cwd), lista) if cwd else None, lista, leidas, cwd or "",
                    servidas, tramos)


_cache = {}


def cargar(carpeta=None):
    carpeta = carpeta or en_vivo()
    ruta = carpeta / ARCHIVO
    try:
        firma = ruta.stat().st_mtime_ns
    except OSError:
        return None
    guardado = _cache.get(str(ruta))
    if guardado and guardado[0] == firma:
        return guardado[1]
    datos = leer_objeto_json(ruta)
    try:
        aprendido = (Aprendido(memoria=Memoria(datos, genes=learned_genes(carpeta)))
                     if datos.get("version") in READABLE_VERSIONS else None)
    except (TypeError, ValueError, AttributeError):
        aprendido = None
    _cache[str(ruta)] = (firma, aprendido)
    return aprendido
