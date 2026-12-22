CREATE TABLE categories (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(40) NOT NULL UNIQUE
);

CREATE TABLE tasks (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(100) NOT NULL,
    description VARCHAR(500) NOT NULL DEFAULT '',
    priority    VARCHAR(6) NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high')),
    due_date    DATE,
    category_id INTEGER REFERENCES categories (id) ON DELETE SET NULL,
    done        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE activity (
    id         SERIAL PRIMARY KEY,
    message    VARCHAR(200) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE visits (total INTEGER NOT NULL);
INSERT INTO visits VALUES (0);

INSERT INTO categories (name) VALUES ('DevOps'), ('University'), ('Personal');

INSERT INTO tasks (title, description, priority, due_date, category_id, done) VALUES
    ('Write Dockerfiles', 'One for each tier', 'high', CURRENT_DATE - 2, 1, TRUE),
    ('Deploy to Kubernetes', 'Use images from Docker Hub', 'high', CURRENT_DATE + 1, 1, FALSE),
    ('Prepare viva notes', '', 'medium', CURRENT_DATE, 2, FALSE),
    ('Submit lab report', 'Zip file named by registration number', 'low', CURRENT_DATE + 3, 2, FALSE);

INSERT INTO activity (message) VALUES ('Database created with sample data');
