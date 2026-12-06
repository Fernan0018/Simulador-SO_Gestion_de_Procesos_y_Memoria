"""Texto de las métricas para consola y documentos."""


def _v(x, ancho):
    return f"{'-' if x is None else x!s:>{ancho}}"


def formatear_tabla_procesos(resumen: dict) -> str:
    cab = (f"{'PID':>4} {'llegada':>8} {'ráfaga':>7} {'1ª CPU':>7} {'fin':>5} "
           f"{'espera':>7} {'retorno':>8} {'respuesta':>10} {'fallos':>7} {'terminó por':>12}")
    filas = [cab]
    for f in resumen["procesos"]:
        filas.append(
            f"{f['pid']:>4} {f['llegada']:>8} {f['rafaga']:>7} {_v(f['primera_ejecucion'], 7)} "
            f"{_v(f['fin'], 5)} {f['espera']:>7} {_v(f['retorno'], 8)} {_v(f['respuesta'], 10)} "
            f"{f['fallos_pagina']:>7} {(f['causa_fin'] or f['estado']):>12}")
    return "\n".join(filas)


def formatear_globales(resumen: dict) -> str:
    g = resumen["globales"]
    return "\n".join([
        f"Resultado de la simulación : {g['razon']}",
        f"Tiempo total               : {g['tiempo_total']} ticks",
        f"Espera promedio            : {g['espera_promedio']}",
        f"Retorno promedio           : {g['retorno_promedio']}",
        f"Respuesta promedio         : {g['respuesta_promedio']}",
        f"Uso de CPU                 : {g['uso_cpu'] * 100:.1f}% "
        f"({g['cpu_util']} útiles, {g['ticks_perdidos']} perdidos por fallos, "
        f"{g['ticks_ociosos']} ociosos)",
        f"Rendimiento                : {g['rendimiento']} procesos/tick "
        f"({g['completados']} completados de {g['procesos']})",
        f"Cambios de contexto        : {g['cambios_contexto']}",
        f"Fallos de página           : {g['fallos_pagina']} (reemplazos: {g['reemplazos']})",
        f"Ticks LISTO/BLOQ./SUSP.    : {g['ticks_listo_total']} / {g['ticks_bloqueado_total']} / "
        f"{g['ticks_suspendido_total']} (suma de procesos)",
    ])
