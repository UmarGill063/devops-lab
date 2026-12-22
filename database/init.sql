CREATE TABLE tasks (
    id    SERIAL PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    done  BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE visits (total INTEGER NOT NULL);
INSERT INTO visits VALUES (0);

INSERT INTO tasks (title, done) VALUES
    ('Write Dockerfiles', TRUE),
    ('Deploy to Kubernetes', FALSE);
