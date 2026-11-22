# Widget «Uso de IA»

Enseña en la pantalla el **% usado** de los límites de tu asistente de IA de terminal (la ventana de 5 horas y la semanal) y cuándo se reinicia cada una.

El dato no lo busca el dashboard: se lo manda el PC. Así funciona con cualquier herramienta que pueda llamar a un script con un JSON, y el dashboard nunca ve tus credenciales.

## Cómo funciona

- Algunas herramientas de IA para la terminal tienen una **status line** configurable: en cada actualización ejecutan un comando y le pasan por stdin un JSON con el estado de la sesión. Si ese JSON trae `rate_limits`, [`pc/statusline.py`](../pc/statusline.py) lo aprovecha:
  - no pinta nada en la terminal;
  - si el uso ha cambiado, lo manda al dashboard (`POST /api/uso` con un token).
- El servidor lo guarda en `datos/uso.json` y lo enseña en el widget. La cuenta atrás y el reinicio los calcula la web sola.

El formato que espera el script por stdin:

```json
{
  "rate_limits": {
    "five_hour": { "used_percentage": 20, "resets_at": 1763049600 },
    "seven_day": { "used_percentage": 41, "resets_at": 1763500000 }
  }
}
```

`resets_at` son segundos Unix. Cualquiera de las dos ventanas puede faltar.

## Mandar el dato sin status line

Si tu herramienta no tiene status line, puedes mandar el dato tú mismo desde cualquier script:

```bash
curl -X POST http://192.168.1.50/api/uso \
  -H "X-Token: <token>" -H "Content-Type: application/json" \
  -d '{"sesion": {"usado": 20, "reinicio": 1763049600}, "semana": null}'
```

`usado` va de 0 a 100 (se admite hasta 1000) y `reinicio` son segundos Unix. Si una ventana no tiene dato, va `null`.

## Configurarlo en el PC

1. Abre el dashboard (por ejemplo `http://192.168.1.50`) → ⚙ → **Cuentas** (con el PIN) → **Uso de IA**. Copia el bloque de configuración.
2. Guárdalo en `~/.dashboard-uso.json` (en Windows, `C:\Users\<tú>\.dashboard-uso.json`). Queda así:

   ```json
   {"url": "http://192.168.1.50", "token": "…"}
   ```

   Usa la IP, no `dashboard.local`: en Windows resolver el nombre puede tardar y frenar la status line.
   Si prefieres otra ruta, indícala con la variable de entorno `DASHBOARD_USO_CONFIG`.
3. En la configuración de tu herramienta, pon como comando de la status line:

   ```
   python /ruta/a/pi-dashboard/pc/statusline.py
   ```

   El script solo usa la librería estándar de Python 3.10+.
4. Sigue usando la herramienta. Tras la siguiente respuesta, el widget se actualiza.

Límites:

- Solo se actualiza cuando la herramienta refresca su status line (normalmente, con cada respuesta).
- Si el dashboard no responde, el script deja de intentarlo durante un minuto para no frenar la terminal.

## Si algo falla

- **El widget no se actualiza**: prueba el script a mano (no imprime nada; mira si el widget cambia):
  `echo '{"rate_limits":{"five_hour":{"used_percentage":20,"resets_at":1763049600}}}' | python pc/statusline.py`
- **El widget dice «Aún no ha llegado ningún dato del PC»**: revisa la `url` y el `token` de `~/.dashboard-uso.json` y que el dashboard responda en esa IP.
- **«Token no válido»**: el token cambió (por ejemplo, si se borró `datos/`). Copia el bloque otra vez desde Cuentas.
