-- =====================================================================
-- Projet A — Répartition des services d'enseignement
-- Proposition H-002 + H-004 (voir CHANGELOG.md), statut : PROPOSÉ
-- Joué après init.sql au premier démarrage (voir docker-compose.yml).
-- =====================================================================

-- ---------------------------------------------------------------------
-- Départements (H-002)
-- ---------------------------------------------------------------------
CREATE TABLE departments (
    id   SERIAL PRIMARY KEY,
    code VARCHAR(20)  NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL
);

-- Une filière appartient à un département ; l'UE en hérite via program_id.
ALTER TABLE programs
    ADD COLUMN department_id INT REFERENCES departments(id) ON DELETE SET NULL;

-- ---------------------------------------------------------------------
-- Coefficient HETD par type de séance (H-002)
-- 1 h de CM = 1,5 HETD ; 1 h de TD ou de TP = 1 HETD
-- ---------------------------------------------------------------------
ALTER TABLE session_types
    ADD COLUMN hetd_coefficient NUMERIC(3,2) NOT NULL DEFAULT 1
        CHECK (hetd_coefficient >= 0);

UPDATE session_types SET hetd_coefficient = 1.5 WHERE code = 'CM';
UPDATE session_types SET hetd_coefficient = 1.0 WHERE code IN ('TD', 'TP');
UPDATE session_types SET hetd_coefficient = 0   WHERE code = 'EXAM';

-- ---------------------------------------------------------------------
-- Profil enseignant (H-002) — relation 1-1 avec users
-- ---------------------------------------------------------------------
CREATE TABLE teacher_profiles (
    user_id         INT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    department_id   INT REFERENCES departments(id) ON DELETE SET NULL,
    status          VARCHAR(20) NOT NULL
        CHECK (status IN ('PR', 'MCF', 'PRAG', 'PRCE', 'ATER', 'DOCTORANT', 'VACATAIRE')),
    reference_hours NUMERIC(6,2) NOT NULL DEFAULT 192 CHECK (reference_hours >= 0),  -- en HETD
    max_extra_hours NUMERIC(6,2) NOT NULL DEFAULT 0   CHECK (max_extra_hours >= 0),  -- plafond d'heures complémentaires
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Vœux d'enseignement (H-004)
-- Un vœu porte sur un volume (ex. le TD de l'UE X), pas sur l'UE entière.
-- ---------------------------------------------------------------------
CREATE TABLE teacher_wishes (
    id                SERIAL PRIMARY KEY,
    teacher_id        INT NOT NULL REFERENCES users(id)           ON DELETE CASCADE,
    subject_volume_id INT NOT NULL REFERENCES subject_volumes(id) ON DELETE CASCADE,
    requested_hours   NUMERIC(6,2) NOT NULL CHECK (requested_hours > 0),
    priority          SMALLINT NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 3),  -- 1 = fort, 3 = faible
    comment           TEXT,
    status            VARCHAR(20) NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'ACCEPTED', 'REJECTED')),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (teacher_id, subject_volume_id)
);

-- ---------------------------------------------------------------------
-- Exécutions de l'algorithme de répartition (H-004)
-- Sert à l'historique des versions de l'algo et aux métriques.
-- ---------------------------------------------------------------------
CREATE TABLE assignment_runs (
    id               SERIAL PRIMARY KEY,
    academic_year_id INT NOT NULL REFERENCES academic_years(id) ON DELETE CASCADE,
    department_id    INT REFERENCES departments(id) ON DELETE SET NULL,
    algorithm        VARCHAR(30) NOT NULL
        CHECK (algorithm IN ('GREEDY', 'MIN_COST_FLOW', 'SIMULATED_ANNEALING')),
    algorithm_version VARCHAR(20) NOT NULL DEFAULT 'v1',
    params           JSONB,
    score            NUMERIC(10,4),
    duration_ms      INT CHECK (duration_ms >= 0),
    uncovered_hours  NUMERIC(8,2),
    dry_run          BOOLEAN NOT NULL DEFAULT FALSE,
    created_by       INT REFERENCES users(id) ON DELETE SET NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Affectations de service (H-004)
-- group_id : NULL pour un CM en promo entière ; requis par le projet B.
-- Cycle de vie : DRAFT -> VALIDATED.
-- ---------------------------------------------------------------------
CREATE TABLE service_assignments (
    id                SERIAL PRIMARY KEY,
    teacher_id        INT NOT NULL REFERENCES users(id)           ON DELETE CASCADE,
    subject_volume_id INT NOT NULL REFERENCES subject_volumes(id) ON DELETE CASCADE,
    group_id          INT REFERENCES groups(id) ON DELETE CASCADE,
    assigned_hours    NUMERIC(6,2) NOT NULL CHECK (assigned_hours > 0),
    status            VARCHAR(20) NOT NULL DEFAULT 'DRAFT'
        CHECK (status IN ('DRAFT', 'VALIDATED')),
    source            VARCHAR(20) NOT NULL DEFAULT 'MANUAL'
        CHECK (source IN ('MANUAL', 'ALGORITHM')),
    run_id            INT REFERENCES assignment_runs(id) ON DELETE SET NULL,
    created_by        INT REFERENCES users(id) ON DELETE SET NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    validated_by      INT REFERENCES users(id) ON DELETE SET NULL,
    validated_at      TIMESTAMPTZ,
    UNIQUE NULLS NOT DISTINCT (subject_volume_id, group_id, teacher_id),
    CHECK (source = 'MANUAL' OR run_id IS NOT NULL),
    CHECK ((status = 'VALIDATED') = (validated_at IS NOT NULL))
);

CREATE INDEX idx_assignments_teacher ON service_assignments (teacher_id);
CREATE INDEX idx_assignments_volume  ON service_assignments (subject_volume_id);
CREATE INDEX idx_wishes_volume       ON teacher_wishes (subject_volume_id);

-- =====================================================================
-- Vues (calculées, jamais stockées)
-- =====================================================================

-- Bilan de service d'un enseignant par année : heures, HETD, écart.
CREATE VIEW v_teacher_service AS
SELECT
    tp.user_id                                         AS teacher_id,
    sem.academic_year_id,
    tp.reference_hours,
    tp.max_extra_hours,
    COALESCE(SUM(sa.assigned_hours), 0)                AS assigned_hours,
    COALESCE(SUM(sa.assigned_hours * st.hetd_coefficient), 0) AS hetd_hours,
    COALESCE(SUM(sa.assigned_hours * st.hetd_coefficient), 0) - tp.reference_hours AS delta_hours,
    CASE
        WHEN COALESCE(SUM(sa.assigned_hours * st.hetd_coefficient), 0) < tp.reference_hours THEN 'UNDER'
        WHEN COALESCE(SUM(sa.assigned_hours * st.hetd_coefficient), 0)
             > tp.reference_hours + tp.max_extra_hours                                     THEN 'OVER'
        ELSE 'OK'
    END                                                AS service_status
FROM teacher_profiles tp
JOIN service_assignments sa ON sa.teacher_id = tp.user_id
JOIN subject_volumes sv     ON sv.id = sa.subject_volume_id
JOIN session_types st       ON st.id = sv.session_type_id
JOIN subjects s             ON s.id = sv.subject_id
JOIN semesters sem          ON sem.id = s.semester_id
GROUP BY tp.user_id, sem.academic_year_id, tp.reference_hours, tp.max_extra_hours;

-- Couverture d'un volume : heures à couvrir vs heures affectées.
-- Hypothèse (à valider avec le groupe 1) : un CM se fait une fois pour la promo,
-- un TD/TP se répète pour chaque groupe du même type (group_type = code du type).
CREATE VIEW v_subject_coverage AS
SELECT
    sv.id                                   AS subject_volume_id,
    sv.subject_id,
    st.code                                 AS session_type,
    sem.academic_year_id,
    sv.planned_hours,
    CASE WHEN st.code = 'CM' THEN 1
         ELSE GREATEST((SELECT COUNT(*) FROM groups g
                        WHERE g.program_id = s.program_id
                          AND g.academic_year_id = sem.academic_year_id
                          AND g.group_type = st.code), 1)
    END                                     AS group_count,
    sv.planned_hours *
    CASE WHEN st.code = 'CM' THEN 1
         ELSE GREATEST((SELECT COUNT(*) FROM groups g
                        WHERE g.program_id = s.program_id
                          AND g.academic_year_id = sem.academic_year_id
                          AND g.group_type = st.code), 1)
    END                                     AS required_hours,
    COALESCE((SELECT SUM(sa.assigned_hours) FROM service_assignments sa
              WHERE sa.subject_volume_id = sv.id), 0) AS assigned_hours
FROM subject_volumes sv
JOIN session_types st ON st.id = sv.session_type_id
JOIN subjects s       ON s.id = sv.subject_id
JOIN semesters sem    ON sem.id = s.semester_id;

-- =====================================================================
-- Données de référence
-- =====================================================================
INSERT INTO departments (code, name) VALUES
    ('INFO', 'Informatique'),
    ('MATH', 'Mathématiques');
