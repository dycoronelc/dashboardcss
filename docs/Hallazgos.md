**Hallazgos preliminares de seguridad - Aplicación Dashboard**

**Fecha de revisión:** 20 de mayo de 2026.

**Alcance.** Revisión estática del paquete entregado del Dashboard, incluye: Backend FastAPI, frontend React/Vite, ETL Oracle/PostgreSQL, exportaciones y privacidad analítica.

**Limitaciones.** Revisión estática del código fuente y documentación local. No sustituye una prueba dinámica, revisión de infraestructura ni una prueba de intrusión con credenciales válidas.

**Resumen.** La revisión encontró una base técnica razonable en hashing de contraseñas, sesiones revocables, RBAC y filtros allowlist. Sin embargo, el sistema depende demasiado de una configuración perfecta y hoy conserva varios comportamientos fail-open. Los riesgos de mayor prioridad son: exposición de tokens de reset por defaults inseguros, ausencia de enforcement de must_change_password, y bypass de privacidad/autorización de métricas de staff desde la API.

**Prioridad inmediata.** Los riesgos de mayor prioridad son: exposición de tokens de reset por defaults inseguros, ausencia de enforcement de must_change_password, y bypass de privacidad/autorización de métricas de staff desde la API.

**Librerías con vulnerabilidades conocidas**

Zod está afectada por 2 vulnerabilidades. Para solucionar todas estas vulnerabilidades, actualice zod en dashboard a la versión 4.4.0. Referencias

o <https://intel.aikido.dev/cve/AIKIDO-2026-10707>

o <https://intel.aikido.dev/cve/AIKIDO-2026-10706>

| **Hallazgos identificados ID** | | | **Sev.** | | **Hallazgo** | | | **Evidencia** | | | **Impacto** | |
| --- | | | --- | | --- | | | --- | | | --- | |
| F-01 | | | Critico | | Cambiar defaults, quitar dev_reset_token público, validar secretos al arranque. | | | Ver detalle. | | | Si alguien despliega sin endurecer variables de entorno, un atacante puede pedir reset de una cuenta válida y usar el token recibido para tomar la cuenta. | |
| F-02 | | | Alto | | Inserción dinámica de nombre de vista/tabla en query SQL. | | | Ver detalle. | | | Un atacante podría alterar la consulta SQL inyectando fragmentos como joins, condiciones, comentarios o subconsultas. | |
| F-03 | | | Alto | | Imponer<br><br>must_change_password<br><br>en backend y frontend<br><br>. | | | Ver detalle. | | | Una contraseña temporal, por defecto o emitida por admin da acceso completo al dashboard. | |
| F-04 | | | Alto | | Restringir filtros/listas de staff en backend y aplicar min_group_size fuera de productividad. | | | Ver detalle. | | | Eso permite reconstruir productividad y tiempos por individuo con llamadas directas a la API | |
| F-05 | | | Medio | | Parámetros generados para filtros SQL no son devueltos ni usados. | | | Ver detalle. | | | Puede causar errores de ejecución por parámetros faltantes. Además, aumenta el riesgo de que otro desarrollador intente "resolver" el problema interpolando valores directamente en la query, introduciendo SQL injection en futuras modificaciones. | |
| F-06 | | | Medio | | Corregir confianza en X-Forwarded-For y mover rate limit a store compartido. | | | Ver detalle. | | | Eso permite evadir límites, provocar bloqueos a terceros y crecer el diccionario interno sin control. | |
| F-07 | | | Medio | | Eliminar token de reset del path y reducir exposición de bearer token. | | | Ver detalle. | | | Cualquier XSS futura o logging de URL puede exponer secretos completos de autenticación o recuperación | |
| F-08 | | | Medio | | Sanear celdas CSV contra fórmula. | | | Ver detalle. | | | Los CSV exportados escriben texto crudo. Si algún valor de origen empieza con =, +, - o @, Excel puede interpretarlo como fórmula al abrir el archivo. | |
| F-09 | | Bajo | | | | Uso de .format() para ensamblar SQL requiere controles estrictos. | | | El uso de .format() para SQL aumenta la probabilidad de introducir SQLi en cambios futuros si se insertan valores no parametrizados. | | |
| F-10 | Bajo | | | Reducir detalle de /health y corregir auditoría de filtros. | | | Ver detalle. | | | El health público devuelve demasiados detalles, la auditoría de export no registra filtros reales, y login puede diferenciar correos válidos por tiempo si una atacante toma suficientes muestras. | |
| F-11 | Bajo | | | Forzar<br><br>STAFF_HASH_SALT<br><br>robusto y reactivar strict<br><br>\-<br><br>ssl<br><br>. | | | Ver detalle. | | | STAFF_HASH_SALT tiene default predecible y el frontend desactiva strict SSL para instalaciones de dependencias. | |

**Detalle y remediación**

**F-01. Cerrar defaults fail-open y eliminar exposición de tokens de reset.**

**Severidad: Critico**

**Riesgo:** El proyecto arranca con defaults de desarrollo que permiten exponer el token real de restablecimiento y mantener Swagger habilitado. Si alguien despliega sin endurecer variables de entorno, un atacante puede pedir reset de una cuenta válida y usar el token recibido para tomar la cuenta.

**Evidencia:**

- backend/app/core/config.py:22-29 define APP_ENV='local', jwt_secret='change-me' y Swagger dependiente de ese modo.

backend/app/core/config.py:84-85 activa password_reset_expose_token_in_local=True por

defecto.

backend/app/auth/service.py:93-128 retorna el token plano cuando APP_ENV=local.

backend/app/users/service.py:195-196 retorna el token plano también en force-password-reset.

backend/app/auth/router.py:82-93 expone dev_reset_token al cliente del endpoint público

forgot-password.

backend/app/main.py:27-31 habilita docs/redoc/openapi cuando swagger_enabled es true.

.env.example:2-10 y 41-46 refuerza el arranque con APP_ENV=local y PASSWORD_RESET_EXPOSE_TOKEN_IN_LOCAL=true.

**Remediación**

- Cambiar el default de APP_ENV a 'prod' y hacer que el servicio falle al arrancar si detecta secretos inseguros o vacíos.
- Eliminar dev_reset_token de los contratos públicos de forgot-password y force-password-reset.
- Permitir exposición del token solo en herramientas de soporte internas o pruebas controladas, nunca en la respuesta HTTP normal.
- Agregar validadores de configuración para JWT_SECRET, STAFF_HASH_SALT y SEED_ADMIN_PASSWORD fuera de local.
- Separar el switch de Swagger del entorno y dejarlo apagado salvo override explícito.

**F-02. Inserción dinámica de nombre de vista/tabla en query SQL**

**Severidad: Alto**

**Riesgo:** Un atacante podría alterar la consulta SQL inyectando fragmentos como joins, condiciones, comentarios o subconsultas. Esto podría permitir lectura no autorizada de datos, evasión de filtros, exposición de información sensible o ejecución de consultas no previstas, dependiendo de los privilegios de la conexión a base de datos.

- **Evidencia:**
- Se usa LEFT JOIN {reporting_view} vrt ON vrt.sps_id = swl.sps_id.
- El valor reporting_view se inserta mediante .format().
- Los identificadores SQL no pueden protegerse con bind variables como :param.

Si reporting_view proviene de configuración externa, input de usuario, variable de entorno o fuente modificable, podría manipular la estructura de la consulta.

- **Remediación**
- Reemplazar el uso libre de reporting_view por una allowlist de vistas permitidas.
- Rechazar cualquier valor que no coincida exactamente con nombres esperados.
- No construir nombres de tablas/vistas a partir de input externo.
- Mantener la cuenta de base de datos con privilegios mínimos.

**F-03. Hacer obligatorio must_change_password y bloquear contraseñas temporales**

**Severidad: Alto**

**Riesgo:** Hoy must_change_password existe en modelo y respuestas, pero no bloquea acceso. Una contraseña temporal, por defecto o emitida por admin da acceso completo al dashboard.

**Evidencia:**

backend/scripts/seed.py:71-89 crea el admin inicial con must_change_password=True.

backend/app/users/service.py:64-70 crea usuarios nuevos con must_change_password=True.

backend/app/auth/router.py:51-55 devuelve el flag en login.

frontend/src/pages/auth/LoginPage.tsx:38-43 ignora el flag y redirige al dashboard.

frontend/src/components/ProtectedRoute.tsx:5-21 solo comprueba autenticación, no must_change_password.

Hoy must_change_password existe en modelo y respuestas, pero no bloquea acceso. Una contraseña temporal, por defecto o emitida por admin da acceso completo al dashboard.

- **Remediación**

Crear endpoint POST /api/v1/auth/change-password que exija current_password y limpie must_change_password.

Bloquear todos los endpoints salvo /me, /logout y /change-password cuando must_change_password=true.

Redirigir desde login a una pantalla dedicada de cambio obligatorio de contraseña.

Revocar sesiones activas luego del cambio para que el usuario reinicie con la nueva credencial.

**F-04. Mover controles de privacidad y RBAC de staff al backend**

**Severidad: Alto**

**Riesgo:** La UI oculta filtros de personal a viewers, pero la API sigue entregando IDs y métricas por radiólogo/técnico. Eso permite reconstruir productividad y tiempos por individuo con llamadas directas a la API.

- **Evidencia:**
- frontend/src/components/FilterBar.tsx:79 y 193-210 oculta filtros de staff cuando el usuario no es admin/manager.
- backend/app/dashboard/service.py:86-101 entrega listas radiologists y technologists en filter options a cualquier usuario autenticado.
- backend/app/dashboard/schemas.py:19-28 expone radiologists y technologists en FilterOptionsResponse.

backend/app/dashboard/filters.py:45-47 y 76-95 acepta radiologist_id y technologist_id como filtros válidos.

backend/app/dashboard/service.py:149-250 y 358-410 devuelve summary y timeliness usando fact table cuando hay filtro de staff.

backend/app/dashboard/service.py:499 y 539 aplica min_group_size solo en endpoints de productividad, no en summary, timeliness o exportaciones.

- **Remediación**
- Restringir listas y filtros de staff a roles admin y radiologia_manager en el backend, no solo en el frontend.
- Vaciar radiologists y technologists en filter-options para viewers.
- Rechazar consultas con radiologist_id/technologist_id si el rol no está autorizado.
- Aplicar min_group_size también a consultas filtradas por staff en summary, timeliness y exportaciones.
- Si el negocio no necesita nombres reales, evaluar anonymize_staff=true por defecto fuera de local.

**F-05. Parámetros generados para filtros SQL no son devueltos ni usados**

**Severidad: Medio**

**Riesgo:** Puede causar errores de ejecución por parámetros faltantes. Además, aumenta el riesgo de que otro desarrollador intente "resolver" el problema interpolando valores directamente en la query, introduciendo SQL injection en futuras modificaciones..

- **Evidencia:**
- \- build_modality_filter(excluded) devuelve SQL y parámetros, pero se descarta el diccionario con \_.
- build_patient_class_filter(patient_class_keys) también devuelve SQL y parámetros, pero se descarta el diccionario con \_.
- El SQL resultante puede contener placeholders como :excl0, :pc0, etc., sin que la función principal entregue los valores correspondientes para ejecutarlos.

**Remediación**

Cambiar las funciones principales para devolver (sql, params).

Combinar los diccionarios de parámetros generados por cada filtro.

Ejecutar siempre con cursor.execute(sql, params) o equivalente.

Agregar pruebas unitarias que validen que cada placeholder tiene un valor asociado.

**F-06. Corregir rate limiting y confianza en X-Forwarded-For**

**Severidad: Medio**

**Riesgo:** El rate limit público se basa en una IP controlable por el cliente y vive en memoria del proceso. Eso permite evadir límites, provocar bloqueos a terceros y crecer el diccionario interno sin control.

**Evidencia:**

backend/app/core/deps.py:77-88 usa X-Forwarded-For sin validar si el request viene de un proxy confiable.

backend/app/auth/router.py:20-23 limita login usando solo key = f'login:{ip}'.

backend/app/auth/router.py:84-87 limita forgot-password usando solo key = f'forgot:{ip}'.

backend/app/core/rate_limit.py:10-31 implementa el limitador en memoria por proceso.

**Remediación**

Confiar X-Forwarded-For solo cuando request.client.host pertenezca a una allowlist de proxies confiables.

Combinar IP con hash de email en login y forgot-password.

Migrar a Redis o almacenamiento compartido para producción.

Agregar límites de tamaño o TTL por clave para evitar crecimiento descontrolado de memoria.

**F-07. Reducir exposición de tokens en frontend y sacar reset token de la URL**

**Severidad: Medio**

**Riesgo:** La sesión se guarda en localStorage y el token de reset viaja en el path de la URL. Cualquier XSS futura o logging de URL puede exponer secretos completos de autenticación o recuperación.

**Evidencia:**

- frontend/src/api/client.ts:10-19 guarda el bearer token en localStorage.
- frontend/src/context/AuthContext.tsx:30 reutiliza el token persistido al arrancar la SPA.

frontend/src/App.tsx:23-25 define la ruta /reset-password/:token.

frontend/src/pages/auth/ResetPasswordPage.tsx:29-45 lee el token desde useParams.

frontend/src/pages/auth/ForgotPasswordPage.tsx:49-55 construye un link directo con el token.

frontend/index.html:1-12 no define meta referrer ni CSP base del frontend.

**Remediación**

- Mover persistencia mínima a sessionStorage como medida corta; medida ideal: cookies HttpOnly + SameSite + CSRF token.
- Cambiar reset-password para leer el token desde el fragmento de URL (#token=...) o desde un flujo one-time en backend.
- Agregar Referrer-Policy en frontend y CSP más estricta en backend/hosting del frontend.

**F-08. Neutralizar CSV injection en exportaciones**

**Severidad: Media**

**Riesgo:** Los CSV exportados escriben texto crudo. Si algún valor de origen empieza con =, +, - o @, Excel puede interpretarlo como fórmula al abrir el archivo.

**Evidencia:**

backend/app/exports/csv_utils.py:8-14 escribe headers y rows sin saneamiento.

backend/app/exports/service.py:63-68, 84-102, 136-174 y 176-181 exporta campos textuales como site_name, modality_name, display_name y equipment_name.

**Remediación**

- Sanear todas las celdas string antes de escribir el CSV.
- Cubrir también headers por consistencia defensiva.
- Agregar tests específicos para fórmulas y prefijos peligrosos.

**F-09. Uso de .format() para ensamblar SQL requiere controles estrictos**

**Severidad: Baja**

**Riesgo:** El uso de .format() para SQL aumenta la probabilidad de introducir SQLi en cambios futuros si se insertan valores no parametrizados. También dificulta distinguir entre fragmentos estructurales seguros y datos que deberían ir como parámetros.

**Evidencia:**

La plantilla SQL se completa con .format().

Algunas partes insertadas son fragmentos SQL completos, como patient_class_filter y modality_filter.

Actualmente los filtros parecen construirse internamente, pero este patrón puede volverse riesgoso si en el futuro se aceptan fragmentos externos.

**Remediación**

Reservar .format() únicamente para fragmentos SQL internos y controlados.

Documentar explícitamente que nunca debe usarse para valores de usuario.

Preferir funciones constructoras que devuelvan SQL parametrizado junto con sus parámetros.

Revisar en code review cualquier cambio que agregue interpolación directa en SQL.

**F-10. Reducir detalle de /health y corregir auditoría de filtros**

**Severidad: Baja**

**Riesgo:** El health público devuelve demasiados detalles, la auditoría de export no registra filtros reales, y login puede diferenciar correos válidos por tiempo si un atacante toma suficientes muestras.

**Evidencia:**

backend/app/main.py:87-103 devuelve app_env, database y database_error en /health.

backend/app/exports/router.py:41-49 usa filters.base_params() para auditar filtros, pero base_params() solo devuelve date_from y date_to en backend/app/dashboard/filters.py:56-57.

backend/app/auth/service.py:31-36 retorna antes de bcrypt cuando el usuario no existe.

**Remediación**

Limitar /health en producción a status simple y, si se necesita, exponer detalle solo en endpoints internos.

Agregar un método audit_payload() a DashboardFilters para guardar todos los filtros aplicados.

Usar dummy bcrypt hash cuando el usuario no existe para reducir la diferencia temporal observable.

**F-11. Endurecer ETL y cadena de suministro**

**Severidad: Baja**

**Riesgo:** STAFF_HASH_SALT tiene default predecible y el frontend desactiva strict SSL para instalaciones de dependencias. Eso reduce el margen de seguridad del ETL y abre riesgo de MITM en la cadena de suministro.

**Evidencia:**

backend/app/core/config.py:37 define staff_hash_salt='change-me-staff-salt'.

backend/app/etl/dimensions.py:145 usa esa sal para hashear source_person_key_hash.

frontend/.npmrc:1-6 configura strict-ssl=false.

**Remediación**

Hacer obligatoria una sal aleatoria y no vacía fuera de local.

Evaluar anonymize_staff=true por defecto en entornos no locales si negocio lo permite.

Reactivar strict-ssl y distribuir CA corporativa mediante cafile en lugar de desactivar validación TLS.