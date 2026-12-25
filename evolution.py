import json
import math
import random
import time

import registro
from aprender_comun import (APOYO, CADA, CODE_SUPPORT, FUERZA_CODIGO, FUERZA_MINIMA, GENE_RANGES, GENES_FILE, HUECO, PESO_PISTA,
                            PESO_PROPIO, TOQUES, VENTANA, VIDA_MEDIA, clave, es_nota, lineas_de, pruebas, registros,
                            rutas_de, tabla, util, valid_genes)
from aprender_memoria import Memoria
from aprender_pista import Lazos
from archivos import escribir_atomico, leer_objeto_json
from registro import numero

DAY = 86400
TOP = 5
FOLLOW = 30 * 60
NIGHT_POPULATION = 8
NIGHT_GENERATIONS = 3
NIGHT_STEP = 0.25
TRAIN_DAYS = 7
TEST_DAYS = 3
HISTORY_DAYS = 45
MIN_TRIALS = 300
MIN_Z = 2.0
MIN_SESSIONS = 40
MIN_CHANGES = 20
MIN_GAIN = 0.01
MAX_CODE_DROP = 0.01
MAX_MORE_TEXT = 1.15
ADOPTION_ENABLED = False
CHECK_AFTER = 7 * DAY
CHECK_LIMIT = 21 * DAY
MIN_WITH = 100
MIN_WITHOUT = 25
ROLLBACK_Z = 2.0
KEEP_REJECTED = 10
SIMILAR = 0.05
KEEP_HISTORY = 30
VERSION = 1


def factory():
    return {"half_life": float(VIDA_MEDIA), "window": VENTANA, "gap": float(HUECO), "own_weight": PESO_PROPIO,
            "hint_weight": PESO_PISTA, "support": APOYO}


def relevant(ev):
    phase = ev.get("e", "post")
    if phase in ("usuario", "aviso"):
        return True
    return phase == "post" and (ev.get("k") in TOQUES or (ev.get("k") == "consulta" and ev.get("p") == "sobre"))


def load_events(folder, since=0):
    tests = frozenset(pruebas(folder))
    found = []
    for ev in registro.eventos(lineas_de(registros(folder, since)), since):
        if not isinstance(ev, dict) or not numero(ev.get("t")) or ev.get("z") or str(ev.get("s") or "") in tests:
            continue
        if relevant(ev):
            found.append(ev)
    found.sort(key=lambda ev: numero(ev.get("t")))
    return found


class LiveLike:
    def __init__(self, note_min=FUERZA_MINIMA, code_min=FUERZA_CODIGO):
        self.note_min = note_min
        self.code_min = code_min
        self.pending = {}
        self.counts = dict.fromkeys(("moments", "notes_shown", "notes_used", "code_shown", "code_used", "note1_shown",
                                     "note1_used", "code1_shown", "code1_used"), 0)

    def close(self, item):
        for kind, _, used in item["suggested"]:
            self.counts[kind + "_shown"] += 1
            self.counts[kind + "_used"] += 1 if used else 0

    def touch(self, key, t, files):
        alive = []
        for item in self.pending.get(key, []):
            if t - item["t"] > FOLLOW:
                self.close(item)
                continue
            item["suggested"] = [(kind, b, used or b in files) for kind, b, used in item["suggested"]]
            alive.append(item)
        self.pending[key] = alive

    def suggest(self, key, t, scored, files):
        notes = [b for f, b in scored if es_nota(b) and f >= self.note_min]
        code = [b for f, b in scored if not es_nota(b) and f >= self.code_min]
        suggested = [("notes", b, b in files) for b in notes] + [("code", b, b in files) for b in code]
        suggested += [("note1", b, b in files) for b in notes[:1]] + [("code1", b, b in files) for b in code[:1]]
        self.counts["moments"] += 1
        self.pending.setdefault(key, []).append({"t": t, "suggested": suggested})

    def finish(self):
        for items in self.pending.values():
            for item in items:
                self.close(item)
        self.pending = {}
        return dict(self.counts)


def replay(genes, events, score_from, score_to, nodes=None, keep_trials=False, probe=None):
    memory = Memoria(genes=genes)
    memory.contar = False
    support = genes.get("support", APOYO)
    live = LiveLike(genes.get("note_min", FUERZA_MINIMA), genes.get("code_min", FUERZA_CODIGO))
    seen = set()
    last_touch = {}
    hits = trials = 0
    reciprocal = 0.0
    outcomes = []
    last_age = last_prune = None
    for ev in events:
        t = numero(ev.get("t"))
        if t >= score_to:
            break
        if last_age is None:
            memory.hecho = memory.ahora = last_age = last_prune = t
        if t - last_age >= CADA:
            if nodes:
                nodes.age(memory.lazos, 0.5 ** ((t - memory.hecho) / memory.half_life))
            memory.envejecer(t)
            memory.hecho = t
            memory.cerrar(t)
            last_age = t
            if t - last_prune >= DAY:
                memory.podar()
                if nodes:
                    nodes.select()
                last_prune = t
        touch = ev.get("e", "post") == "post" and ev.get("k") in TOQUES
        key = f"{ev.get('s') or ''}|{ev.get('a') or ''}"
        files = [clave(path) for path in rutas_de(ev) if util(clave(path))] if touch else []
        if probe and touch and t >= score_from:
            probe(memory, support, key, t, files)
        if touch and t >= score_from:
            live.touch(key, t, set(files))
        if touch and (t >= score_from or nodes):
            previous, when = last_touch.get(key, (None, 0.0))
            if previous and t - when <= FOLLOW:
                scored = Lazos(memory.lazos, memory.veces, support).vecinos(previous, apoyo=support)
                if t >= score_from and es_nota(previous):
                    code_support = genes.get("code_support", CODE_SUPPORT)
                    if code_support != support:
                        code_scored = Lazos(memory.lazos, memory.veces, code_support).vecinos(previous, apoyo=code_support)
                        mixed = [x for x in scored if es_nota(x[1])] + [x for x in code_scored if not es_nota(x[1])]
                        live.suggest(key, t, mixed, set(files))
                    else:
                        live.suggest(key, t, scored, set(files))
                if nodes:
                    for _, b in scored:
                        nodes.ensure(b, memory.lazos)
                    scored = nodes.rank(scored, genes.get("direct", 0.0))
                ranked = [b for _, b in scored[:TOP]]
                if nodes:
                    nodes.observe(ranked, {clave(path) for path in rutas_de(ev)})
                for path in rutas_de(ev) if t >= score_from else ():
                    c = clave(path)
                    if not util(c) or c == previous or c not in seen:
                        continue
                    trials += 1
                    hit = c in ranked
                    if keep_trials:
                        outcomes.append((key, hit))
                    if hit:
                        hits += 1
                        reciprocal += 1.0 / (ranked.index(c) + 1)
        if touch:
            for path in rutas_de(ev):
                c = clave(path)
                seen.add(c)
                if util(c):
                    last_touch[key] = (c, t)
        try:
            memory.anotar(ev)
        except (TypeError, ValueError, AttributeError, KeyError):
            pass
    result = {"hit_rate": hits / trials if trials else 0.0, "mrr": reciprocal / trials if trials else 0.0,
              "hits": hits, "trials": trials, "live": live.finish()}
    if keep_trials:
        result["outcomes"] = outcomes
    return result


def score(result):
    return result["hit_rate"] + 0.1 * result["mrr"]


def clamp(name, value):
    low, high, kind = GENE_RANGES[name]
    value = min(high, max(low, value))
    return int(round(value)) if kind == "int" else value


def mutate(genes, rng, strength):
    child = dict(genes)
    for name, (low, high, kind) in GENE_RANGES.items():
        if rng.random() > 0.5:
            continue
        if kind == "log":
            child[name] = clamp(name, child[name] * math.exp(rng.gauss(0, strength)))
        elif kind == "int":
            child[name] = clamp(name, child[name] + rng.choice((-1, 1)))
        else:
            child[name] = clamp(name, child[name] + rng.gauss(0, strength * (high - low) / 2))
    return child


def crossover(a, b, rng):
    return {name: (a if rng.random() < 0.5 else b)[name] for name in GENE_RANGES}


def _hit(x):
    return x[1] if isinstance(x, tuple) else bool(x)


def paired_z(new, old):
    better = sum(1 for x, y in zip(new, old) if _hit(x) and not _hit(y))
    worse = sum(1 for x, y in zip(new, old) if _hit(y) and not _hit(x))
    return better, worse, (better - worse) / math.sqrt(better + worse) if better + worse else 0.0


def session_z(new, old):
    diffs = {}
    for x, y in zip(new, old):
        key = x[0] if isinstance(x, tuple) else ""
        diffs[key] = diffs.get(key, 0) + int(_hit(x)) - int(_hit(y))
    values = list(diffs.values())
    n = len(values)
    if n < 2:
        return n, 0.0
    mean = sum(values) / n
    spread = math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1))
    return n, (mean / (spread / math.sqrt(n)) if spread else 0.0)


def precision(counts, kind):
    return counts[kind + "_used"] / counts[kind + "_shown"] if counts[kind + "_shown"] else 0.0


def gate(new, old):
    better, worse, z = paired_z(new["outcomes"], old["outcomes"])
    sessions, z_sessions = session_z(new["outcomes"], old["outcomes"])
    live_new, live_old = new["live"], old["live"]
    shown_new = live_new["notes_shown"] + live_new["code_shown"]
    shown_old = live_old["notes_shown"] + live_old["code_shown"]
    checks = {
        "preguntas": new["trials"] >= MIN_TRIALS,
        "charlas": sessions >= MIN_SESSIONS,
        "cambios": better - worse >= MIN_CHANGES,
        "mejora": new["hit_rate"] - old["hit_rate"] >= MIN_GAIN,
        "z_por_charla": z_sessions >= MIN_Z,
        "notas_usadas": live_new["note1_used"] >= live_old["note1_used"],
        "punteria_codigo": precision(live_new, "code1") >= precision(live_old, "code1") - MAX_CODE_DROP,
        "texto": shown_new <= shown_old * MAX_MORE_TEXT,
    }
    numbers = {"better": better, "worse": worse, "z": round(z, 2), "sessions": sessions, "z_sessions": round(z_sessions, 2),
               "live_new": live_new, "live_old": live_old}
    return all(checks.values()), checks, numbers


def day_moment(day):
    try:
        return time.mktime(time.strptime(day, "%Y-%m-%d"))
    except (TypeError, ValueError, OverflowError):
        return None


def lift(folder, start, end):
    days = tabla(leer_objeto_json(folder / "aprendido.json").get("dias"))
    sums = dict.fromkeys(("medidas_con", "sirvio_con", "medidas_sa", "sirvio_sa"), 0)
    for day, counts in days.items():
        moment = day_moment(day)
        if moment is not None and start <= moment < end:
            for name in sums:
                sums[name] += max(0, int(numero(tabla(counts).get(name))))
    return sums


def lift_change(before, after):
    def part(sums, arm):
        n = max(0, int(numero(sums.get(f"medidas_{arm}"))))
        p = min(1.0, max(0, int(numero(sums.get(f"sirvio_{arm}")))) / n) if n else 0.0
        return n, p, p * (1 - p) / n if n else 0.0

    parts = [part(s, arm) for s in (before, after) for arm in ("con", "sa")]
    if any(p[0] < (MIN_WITH if i % 2 == 0 else MIN_WITHOUT) for i, p in enumerate(parts)):
        return None
    (_, b_con, v1), (_, b_sa, v2), (_, a_con, v3), (_, a_sa, v4) = parts
    delta = (a_con - a_sa) - (b_con - b_sa)
    spread = math.sqrt(v1 + v2 + v3 + v4)
    return delta, (delta / spread if spread else 0.0)


def read_state(folder):
    data = leer_objeto_json(folder / GENES_FILE)
    return data if data.get("version") == VERSION else {}


def save_state(folder, state):
    state["version"] = VERSION
    state["history"] = state.get("history", [])[-KEEP_HISTORY:]
    state["rejected"] = state.get("rejected", [])[-KEEP_REJECTED:]
    escribir_atomico(folder / GENES_FILE, json.dumps(state, ensure_ascii=False, indent=1))


def similar(a, b):
    return all(abs(a.get(k, 0) - b.get(k, 0)) <= SIMILAR * max(abs(a.get(k, 0)), abs(b.get(k, 0)), 1e-9)
               for k in GENE_RANGES)


def revert(state, now, verdict):
    rejected = valid_genes(state.get("genes"))
    if rejected:
        state.setdefault("rejected", []).append(rejected)
    state["genes"] = valid_genes(state.get("previous")) or factory()
    state["previous"] = None
    state["since"] = None
    state["checked"] = now
    return verdict


def check_rollback(folder, state, now):
    since = numero(state.get("since"))
    if not since or state.get("checked") or now - since < CHECK_AFTER:
        return None
    before = tabla(state.get("baseline")) or lift(folder, since - CHECK_AFTER, since)
    after = lift(folder, since, since + CHECK_AFTER)
    change = lift_change(before, after)
    if change is None:
        if now - since < CHECK_LIMIT:
            return None
        verdict = revert(state, now, "sin datos para revisar: vuelve a las de antes por las dudas")
    elif change[1] <= -ROLLBACK_Z:
        verdict = revert(state, now, "vuelta atrás")
    else:
        state["checked"] = now
        verdict = "se queda"
    state.setdefault("history", []).append({"t": round(now), "check": verdict, "before": before, "after": after,
                                            "change": change})
    return verdict


def night(folder, now=None, population=NIGHT_POPULATION, generations=NIGHT_GENERATIONS, seed=None):
    now = time.time() if now is None else now
    state = read_state(folder)
    rollback = check_rollback(folder, state, now)
    if not ADOPTION_ENABLED:
        if rollback:
            save_state(folder, state)
        return {"adopted": False, "reason": "la adopción está apagada", "rollback": rollback}
    last_run = numero(state.get("last_run"))
    if last_run and now - last_run < TEST_DAYS * DAY:
        if rollback:
            save_state(folder, state)
        return {"adopted": False, "reason": "todavía no pasó una ventana de prueba entera", "rollback": rollback}
    current = dict(factory(), **valid_genes(state.get("genes")))
    events = load_events(folder, now - HISTORY_DAYS * DAY)
    state["last_run"] = now
    if not events:
        save_state(folder, state)
        return {"adopted": False, "reason": "sin eventos", "rollback": rollback}
    last = numero(events[-1].get("t"))
    test_from = last - TEST_DAYS * DAY
    train_from = test_from - TRAIN_DAYS * DAY
    rng = random.Random(int(now) if seed is None else seed)
    pool = [dict(current)] + [mutate(current, rng, NIGHT_STEP) for _ in range(population - 1)]
    ranked = [(dict(current), None)]
    for _ in range(max(1, generations)):
        ranked = sorted(((g, replay(g, events, train_from, test_from)) for g in pool), key=lambda x: -score(x[1]))
        elite = [g for g, _ in ranked[:2]]
        pool = elite + [dict(current)] + [mutate(crossover(rng.choice(elite), rng.choice(elite), rng), rng, NIGHT_STEP)
                                          for _ in range(max(0, population - 3))]
    best = ranked[0][0]
    report = {"t": round(now), "candidate": best, "current": current}
    adopted = False
    if best != current and not any(similar(best, r) for r in state.get("rejected", [])):
        new = replay(best, events, test_from, last + 1, keep_trials=True)
        old = replay(current, events, test_from, last + 1, keep_trials=True)
        passed, checks, numbers = gate(new, old)
        checks["sin_revision_pendiente"] = not (numero(state.get("since")) and not state.get("checked"))
        report.update(numbers, test_new=round(new["hit_rate"], 4), test_old=round(old["hit_rate"], 4),
                      trials=new["trials"], checks=checks)
        report["would_adopt"] = passed and checks["sin_revision_pendiente"]
        adopted = ADOPTION_ENABLED and report["would_adopt"]
        if adopted:
            state["previous"] = valid_genes(state.get("genes")) or factory()
            state["genes"] = best
            state["since"] = now
            state["baseline"] = lift(folder, now - CHECK_AFTER, now)
            state.pop("checked", None)
    report["adopted"] = adopted
    state.setdefault("history", []).append(report)
    save_state(folder, state)
    return dict(report, rollback=rollback)


def record_error(folder, error):
    try:
        state = read_state(folder)
        state["last_error"] = {"t": round(time.time()), "type": type(error).__name__, "message": str(error)[:200]}
        save_state(folder, state)
    except Exception:
        pass
