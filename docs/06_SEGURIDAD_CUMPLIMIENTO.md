# 06 — Seguridad, Privacidad y Cumplimiento

## Reglas obligatorias
1. Todos los endpoints, excepto autenticación básica y healthcheck, requieren usuario autenticado.
2. JWT con duración máxima de 1 hora.
3. JWT almacenado en base de datos únicamente como hash SHA-256.
4. Un solo JWT activo por usuario.
5. Logout revoca/elimina sesión activa.
6. Swagger solo en desarrollo y restringido a IP local o específica.
7. Producción siempre por HTTPS.
8. Filtros controlados por allowlist de columnas.
9. Frontend con rutas protegidas para usuarios autenticados.
10. Uso de pnpm y auditoría de paquetes vulnerables/críticos.

## Privacidad de pacientes
### Prohibido almacenar o mostrar
- Nombre del paciente.
- Cédula o identificación.
- Número de expediente.
- Teléfono.
- Correo.
- Dirección.
- Cualquier identificador directo.

### Permitido
- Conteos agrupados por fecha, sede, modalidad, tipo de paciente, estudio, equipo, estado.
- Métricas agregadas de tiempos y cumplimiento.
- Productividad de personal clínico interno si el hospital lo aprueba.

## Prevención de reidentificación
- No mostrar grupos con menos de `MIN_GROUP_SIZE=5` registros cuando haya combinaciones muy específicas.
- Limitar combinaciones de filtros excesivamente granulares.
- No permitir exportaciones de datos a nivel de estudio si contienen riesgo de identificación indirecta.
- Las tablas deben ser agregadas, no transaccionales.

## Autenticación
- Password hashing con bcrypt/argon2.
- Política mínima sugerida:
  - 10 caracteres.
  - Mayúscula, minúscula, número y símbolo.
  - No reutilizar últimas N contraseñas si se implementa historial.
- Bloqueo temporal después de múltiples intentos fallidos.

## Sesiones
Tabla `auth.user_sessions`:
- `token_hash` SHA-256.
- `expires_at <= issued_at + 60 minutos`.
- `revoked_at` para logout.
- índice único para una sesión activa por usuario.

## Autorización RBAC
- `admin`: usuarios, ETL, dashboards.
- `radiologia_manager`: dashboards y exportaciones agregadas.
- `viewer`: dashboards sin administración.

## Seguridad API
- Rate limiting en login y forgot password.
- CORS restringido.
- Headers seguros:
  - `Strict-Transport-Security`.
  - `X-Content-Type-Options`.
  - `X-Frame-Options`.
  - `Referrer-Policy`.
- Validación Pydantic estricta.
- SQLAlchemy con parámetros, nunca SQL concatenado desde filtros del usuario.

## Swagger/OpenAPI
```python
if settings.APP_ENV == 'prod':
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
else:
    app = FastAPI()
```

## Auditoría
Registrar:
- Login exitoso/fallido.
- Logout.
- Creación/edición/desactivación de usuarios.
- Exportaciones.
- Corridas ETL.
- Cambios de configuración.

No registrar:
- Passwords.
- Tokens.
- Información de pacientes.

## Dependencias
Frontend:
```bash
pnpm audit
pnpm outdated
```

Backend:
```bash
pip-audit
python -m pip list --outdated
```

## Checklist antes de producción
- [ ] HTTPS activo.
- [ ] Swagger deshabilitado.
- [ ] CORS restringido.
- [ ] JWT máximo 60 minutos.
- [ ] Sesión única por usuario.
- [ ] Logout revoca token.
- [ ] Todos los endpoints protegidos.
- [ ] Filtros con allowlist.
- [ ] No existen campos de paciente en respuestas.
- [ ] No existen tablas frontend de pacientes.
- [ ] Auditoría activada.
- [ ] Backups de PostgreSQL configurados.
- [ ] Pruebas de restauración realizadas.
- [ ] Auditoría pnpm y pip-audit sin vulnerabilidades críticas.
