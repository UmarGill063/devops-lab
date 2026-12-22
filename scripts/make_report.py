"""Build the Word report and submission zip.

Usage: python scripts/make_report.py "Your Name" FA23-BCS-000
Needs: pip install python-docx
"""
import pathlib
import sys
import zipfile

from docx import Document
from docx.shared import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHOTS = ROOT / "Screenshots" / "final"

SECTIONS = [
    ("Project overview",
     "DevOps Lab App is a task manager with priorities, due dates, categories, search, editing and a dashboard. It has three tiers: an Nginx frontend (HTML, CSS, JavaScript), "
     "a Flask REST API and a PostgreSQL database. Nginx forwards /api requests to the backend, "
     "and the backend reads and writes the database.", [], []),
    ("Section A: Containerization",
     "Each tier has its own Dockerfile. Docker Compose starts all three on one network (appnet), "
     "waits for health checks and keeps database data in the pgdata volume.",
     ["frontend/Dockerfile", "backend/Dockerfile", "database/Dockerfile", "docker-compose.yml"],
     ["A-containers"]),
    ("Section B: CI/CD automation",
     "GitHub Actions runs on every push to main and on pull requests. Stages: build, automated tests, "
     "Docker build and push to Docker Hub, and deployment to a temporary Kubernetes (kind) staging "
     "cluster. Pull requests run only the build and test stages.",
     [".github/workflows/ci-cd.yml"], ["B-pipeline"]),
    ("Section C: Kubernetes",
     "The application runs in the devops-lab namespace using images from Docker Hub. The frontend "
     "Service is a LoadBalancer on port 8081.",
     ["k8s/kustomization.yaml", "k8s/database.yaml", "k8s/backend.yaml", "k8s/frontend.yaml"],
     ["C-pods", "C-services", "C-app"]),
    ("Section D: Selenium testing",
     "Eight test cases: homepage loads; frontend reaches backend and database; empty form validation; "
     "saving and deleting a task; editing; search and status filter; dashboard navigation; categories.",
     ["tests/selenium/test_ui.py"], ["D-selenium"]),
]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    name, reg = sys.argv[1], sys.argv[2]

    missing = [s for *_, shots in SECTIONS for s in shots if not (SHOTS / f"{s}.png").exists()]
    if missing:
        sys.exit(f"Add these screenshots to {SHOTS} first: " + ", ".join(f"{m}.png" for m in missing))

    doc = Document()
    doc.add_heading("DevOps for Cloud Computing (CSC418): Terminal Lab", 0)
    doc.add_paragraph(f"Name: {name}\nReg. No.: {reg}\nInstructor: Dr. M. Hasanain Ch")
    for heading, text, files, shots in SECTIONS:
        doc.add_heading(heading, 1)
        doc.add_paragraph(text)
        for relative in files:
            doc.add_heading(relative, 2)
            run = doc.add_paragraph().add_run((ROOT / relative).read_text(encoding="utf-8"))
            run.font.name = "Consolas"
            run.font.size = Pt(8)
        for shot in shots:
            doc.add_picture(str(SHOTS / f"{shot}.png"), width=Inches(6))
    report = ROOT / f"{reg}.docx"
    doc.save(report)

    include = ["frontend", "backend", "database", "k8s", ".github", "tests", "scripts", "Screenshots",
               "docker-compose.yml", "README.md", report.name]
    archive = ROOT / f"{reg}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for entry in include:
            path = ROOT / entry
            files = [path] if path.is_file() else sorted(path.rglob("*"))
            for file in files:
                if file.is_file() and not {"__pycache__", ".pytest_cache"} & set(file.parts):
                    bundle.write(file, pathlib.Path(reg) / file.relative_to(ROOT))
    print(f"Created {report.name} and {archive.name}")


if __name__ == "__main__":
    main()
