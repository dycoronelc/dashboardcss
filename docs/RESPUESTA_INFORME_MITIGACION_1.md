# Respuesta — Informe de seguridad Dashboard mitigación 1

**Documento origen:** `docs/Informe_Seguridad_Dashboard_Mitigacion_1.pdf` (2 de junio de 2026).

**Resultado del informe:** Sin hallazgos críticos ni altos. Un hallazgo **medio** de configuración pendiente.

---

## Resumen

| Severidad | Área | Hallazgo | Estado |
|-----------|------|----------|--------|
| Medio | Configuración | `DATABASE_URL` con credenciales previsibles por defecto | **Cumplido** |

**Controles positivos** confirmados en el informe (sin acción requerida): `must_change_password`, `sessionStorage`, middleware `Authorization`, CSV sanitization, headers/CSP en producción.

---

## Hallazgo — `DATABASE_URL` insegura por defecto

### Recomendación del informe

1. Eliminar el valor por defecto y exigir `DATABASE_URL` explícita fuera de `local`.
2. Rechazar en el arranque credenciales placeholder (`postgres/postgres`, contraseñas débiles).
3. Ajustar documentación con placeholders seguros.

### Implementación

| Cambio | Archivo |
|--------|---------|
| Default `database_url` vacío (sin `postgres:postgres` en código) | `backend/app/core/config.py` |
| `database_url_validation_error()` + validación en `validate_settings()` | `backend/app/core/startup.py` |
| Rechazo de `postgres/postgres` y contraseñas placeholder en **local**, **dev** y **prod** | `startup.py` |
| `DATABASE_URL` obligatoria en **dev** y **prod** | `startup.py` |
| Tests con `TEST_DATABASE_URL` o URL no placeholder | `backend/tests/conftest.py` |
| Pruebas unitarias de validación | `backend/tests/test_security.py` |
| `.env.example` sin credenciales utilizables | `.env.example` |

### Comportamiento al arrancar

La API **no inicia** si:

- `APP_ENV=dev` o `prod` y `DATABASE_URL` está vacía.
- La URL usa `postgres/postgres`.
- El usuario `postgres` tiene contraseña placeholder (`cambiar`, `changeme`, vacía, etc.).
- La contraseña está vacía o es placeholder genérico.

En `APP_ENV=local`, `DATABASE_URL` puede omitirse (conexión fallará hasta definirla), pero si se define **no** puede ser placeholder.

### Acción en despliegue

Actualice el `.env` del servidor con un usuario dedicado:

```env
DATABASE_URL=postgresql+psycopg://dashboard_app:<PASSWORD_FUERTE>@localhost:5432/pacifica_radiologia
```

**No** use `postgres/postgres`.

Reinicie la API:

```bash
sudo systemctl restart pacifica-dashboard-api
```

### Tests locales

Si su `.env` tenía `postgres/postgres`, defina una URL válida o exporte:

```bash
export TEST_DATABASE_URL=postgresql+psycopg://dashboard_app:****@localhost:5432/pacifica_radiologia
pytest tests/ -q
```

---

## Recomendaciones del informe sin cambio de código

| Recomendación | Estado |
|---------------|--------|
| Mantener `sessionStorage`; evaluar cookies HttpOnly + anti-CSRF más adelante | Roadmap (F-07 parcial) |
| Pruebas dinámicas de autenticación y revisión de servidor real | Pendiente operativo / infra |

---

## Referencias

- Informe PDF: `docs/Informe_Seguridad_Dashboard_Mitigacion_1.pdf`
- Normativas: `docs/SEGURIDAD.md`
- Despliegue: `docs/Deploy_Debian.md`
- Respuesta técnica: este documento (`docs/RESPUESTA_INFORME_MITIGACION_1.md`)
