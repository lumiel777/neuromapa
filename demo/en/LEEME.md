# Demo en inglés de Neuromapa

Las mismas notas inventadas de «Alex» que la demo de `demo/`, pero escritas en inglés. Dos proyectos de mentira:

- **nursery**: el sistema de un vivero (riego automático con una Raspberry, stock de plantas, cobros con Stripe y avisos
  por mensaje de texto). Código C# de ejemplo en `proyectos/nursery/src`.
- **trailbot**: un bot de Telegram que recomienda una caminata para hoy, con código Python de ejemplo.

## Cómo abrirla

```
sh bin/neuromapa abrir --demo-en
sh bin/neuromapa --demo-en --salud
sh bin/neuromapa --demo-en --sobre "watering"
```

(En Windows: `bin\neuromapa.cmd`. Desde el repositorio: `python cerebro.py --demo-en …` o
`python servidor.py --demo-en --sin-navegador --puerto 8799`.) La página y el registro quedan acá adentro
(`demo/en/cerebro.html` y `demo/en/en-vivo/`). `--demo` a secas sigue abriendo la demo en español.

## Qué trae

73 notas en 7 grupos, como la otra demo, con un `config.json`, un `hechos.json` y un `sugerencias.json` propios.

## Los problemas puestos a propósito

| Problema | Dónde |
|---|---|
| El índice apunta a una nota que no existe (grave) | `MEMORY.md` de trailbot → `old-roadmap.md` |
| Al frontmatter le falta el tipo | `telegram-commands.md` |
| Repite lo que ya dice el `CLAUDE.md` | `small-prs.md` |
| Memoria que el índice no lista | `idea-mobile-app.md` |
| Nota que nadie nombra | `docs/loose-notes.md` de nursery |
| Nombra un archivo que ya no existe | `docs/old/INITIAL-PLAN.md` → `docs/irrigation-v1.md` |
| Ancla `archivo.cs:línea` corrida | `irrigation-scheduler.md` → `Scheduler.cs:36` (`ShouldWater` está en la 59) |
| Ancla `archivo.py:línea` corrida, y más allá del final | `weather-provider.md` → `weather.py:40` |
| La descripción y el cuerpo dicen cifras distintas | `stock-plants.md` (3 y 4 states) |
| Descripción que no dice nada | `database.md` |
| El `name` no coincide con el archivo | `weather-provider.md` |
| Línea del índice sin gancho | `MEMORY.md` de nursery → `fix-daylight-saving.md` |
| Dos memorias que cuentan lo mismo | `fix-duplicate-webhook.md` y `repeated-payment-notices.md` |
| «Sin probar» contra «probado» (el médico lo reconoce también en inglés) | `pending.md` contra `fix-double-watering.md` |
| Cifra vieja, controlada por `hechos.json` | `CLAUDE.md` de nursery (dice 5 módulos y hay 6) |
| Enlace roto | `peak-season.md` → `[[sales-calendar]]` |

`fix-negative-stock.md` cita un commit que el médico no puede verificar (la demo no tiene repositorio propio).
