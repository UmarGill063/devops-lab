# DevOps Lab App

Three-tier task manager: Nginx frontend, Flask API, PostgreSQL. Tasks with priority, due date and category; search, filters, editing, dashboard and activity log.

The database schema loads only into an empty volume. After changing `database/init.sql`, run `docker compose down -v` (this deletes the app data).
Run all commands in PowerShell from this folder. Save screenshots in `Screenshots/final/`.

## 0. One-time setup

1. Install Docker Desktop: `winget install -e --id Docker.DockerDesktop`, restart, open it.
2. Docker Desktop > Settings > Kubernetes > Enable Kubernetes.
3. Create a free Docker Hub account and an access token (Account settings > Personal access tokens, Read & Write).
4. Create an empty GitHub repository.

## A. Containers

```powershell
docker compose up -d --build --wait
docker compose ps
```

App: http://localhost:8080. Screenshot `docker compose ps` as `A-containers.png`.

## B. CI/CD

In the GitHub repository: Settings > Secrets and variables > Actions, add
`DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`. Add the secrets **before** the first push.

```powershell
git init -b main
git add .
git commit -m "Terminal lab: 3-tier app with CI/CD"
git remote add origin https://github.com/YOUR-GITHUB-USER/devops-lab.git
git push -u origin main
```

Open the Actions tab, wait for all four stages, screenshot as `B-pipeline.png`.

## C. Kubernetes

After the pipeline has pushed the images, put your Docker Hub username in `k8s/kustomization.yaml`, then:

```powershell
kubectl config use-context docker-desktop
kubectl apply -k k8s
kubectl -n devops-lab get pods
kubectl -n devops-lab get svc
```

App: http://localhost:8081, or `http://<your Wi-Fi IPv4 address>:8081` (see `ipconfig`).
Screenshot as `C-pods.png`, `C-services.png`, `C-app.png`.

## D. Selenium

With the Compose stack running:

```powershell
python -m pip install pytest selenium
python -m pytest tests/selenium -v
```

Screenshot the result as `D-selenium.png`.

## E. Report and zip

```powershell
python -m pip install python-docx
python scripts/make_report.py "Your Name" YOUR-REG-NO
```
