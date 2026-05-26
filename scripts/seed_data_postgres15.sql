-- =============================================================================
-- Datos iniciales — equivalente a: python -m scripts.seed
--
-- Inserta:
--   1) Catálogo de modalidades (analytics.dim_modality)
--   2) Reglas SLA por modalidad (analytics.sla_rules)
--   3) Usuario administrador (auth.users)
--
-- Uso en pgAdmin 4: Query Tool sobre pacifica_radiologia → F5
-- Requisito: extensión pgcrypto (ya creada en init_schema_postgres15.sql)
--
-- IMPORTANTE: Ajuste email, nombre y contraseña abajo si en el servidor
-- el archivo .env usa otros valores (SEED_ADMIN_*).
-- =============================================================================

SET search_path TO public, auth, analytics, etl;

-- -----------------------------------------------------------------------------
-- Parámetros del usuario admin (edite si su .env es distinto)
-- -----------------------------------------------------------------------------
-- Email y contraseña deben coincidir con SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD
-- del .env del backend para poder iniciar sesión en la aplicación.

-- -----------------------------------------------------------------------------
-- 1) Modalidades
-- -----------------------------------------------------------------------------
INSERT INTO analytics.dim_modality (modality_code, modality_name)
VALUES
    ('CR', 'Rayos X / CR'),
    ('DX', 'Rayos X / DX'),
    ('CT', 'Tomografía (CT)'),
    ('MR', 'Resonancia (MR)'),
    ('US', 'Ultrasonido'),
    ('MG', 'Mamografía'),
    ('NM', 'Medicina nuclear'),
    ('XA', 'Angiografía'),
    ('RF', 'Fluoroscopía')
ON CONFLICT (modality_code) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 2) Reglas SLA (minutos) — sin tipo de paciente (patient_class_id NULL)
--    CR/DX: 24 h  |  Resto: 48 h
-- -----------------------------------------------------------------------------
INSERT INTO analytics.sla_rules (modality_id, patient_class_id, sla_minutes)
SELECT m.modality_id, NULL, v.sla_minutes
FROM analytics.dim_modality m
JOIN (
    VALUES
        ('CR', 1440),
        ('DX', 1440),
        ('CT', 2880),
        ('MR', 2880),
        ('US', 2880),
        ('MG', 2880),
        ('NM', 2880),
        ('XA', 2880),
        ('RF', 2880)
) AS v (modality_code, sla_minutes)
    ON v.modality_code = m.modality_code
WHERE NOT EXISTS (
    SELECT 1
    FROM analytics.sla_rules s
    WHERE s.modality_id = m.modality_id
      AND s.patient_class_id IS NULL
);

-- -----------------------------------------------------------------------------
-- 3) Usuario administrador
--    Contraseña por defecto del .env.example: ChangeMe!2026
--    Hash bcrypt vía pgcrypto (compatible con la API Python)
-- -----------------------------------------------------------------------------
INSERT INTO auth.users (
    email,
    full_name,
    password_hash,
    role,
    is_active,
    must_change_password
)
SELECT
    'admin@pacificasalud.com'::public.citext,
    'Administrador Radiología',
    crypt('ChangeMe!2026', gen_salt('bf', 12)),
    'admin',
    true,
    true
WHERE NOT EXISTS (
    SELECT 1
    FROM auth.users u
    WHERE u.email = 'admin@pacificasalud.com'::public.citext
);

-- -----------------------------------------------------------------------------
-- Verificación (opcional)
-- -----------------------------------------------------------------------------
-- SELECT modality_code, modality_name FROM analytics.dim_modality ORDER BY 1;
-- SELECT m.modality_code, s.sla_minutes FROM analytics.sla_rules s
--   JOIN analytics.dim_modality m ON m.modality_id = s.modality_id
--   WHERE s.patient_class_id IS NULL ORDER BY 1;
-- SELECT email, full_name, role, must_change_password FROM auth.users;

-- Fin — Login en la app con el email y contraseña configurados arriba.
-- Debe cambiar la contraseña en el primer acceso (must_change_password = true).
