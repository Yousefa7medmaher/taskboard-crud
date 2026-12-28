<p align="center"><img src="./.github/assets/header.svg" width="100%" alt="Taskboard. A small Flask task manager used to prove the deployment pipeline: health check, rollback and all."/></p>

> A small Flask task manager used as a real deployment canary for the reusable GitHub Actions pipeline.

Taskboard is intentionally simple: it gives you a visible web UI, a working CRUD flow, a health endpoint, a Docker image, and a complete EC2 deployment workflow. Once this example deploys successfully, you can replace the app code with a real service while keeping the deployment system.

## <img src="./.github/assets/icon-features.svg" width="30" align="top" alt=""/> What It Includes

| Capability | Details |
| --- | --- |
| Web UI | Add, complete, and delete tasks from a browser |
| API | `GET /api/tasks` returns the current tasks as JSON |
| Health check | `GET /healthz` is used by the deployment pipeline |
| Storage | SQLite database at `/data/taskboard.db` |
| Container | Gunicorn on internal port `8080` |
| Deployment port | EC2 loopback port `18081` |
| CI/CD | Build, push, SSH deploy, Nginx routing, and rollback |

## <img src="./.github/assets/icon-api.svg" width="30" align="top" alt=""/> Application Routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/` | Taskboard web interface |
| `POST` | `/tasks` | Create a task |
| `POST` | `/tasks/<id>/toggle` | Toggle a task between `todo` and `done` |
| `POST` | `/tasks/<id>/delete` | Delete a task |
| `GET` | `/api/tasks` | List tasks as JSON |
| `GET` | `/healthz` | Lightweight deployment health check |

## <img src="./.github/assets/icon-structure.svg" width="30" align="top" alt=""/> Project Structure

```text
sample-python-app/
├── .github/workflows/deploy.yml   # Application deployment workflow
├── static/styles.css               # Web UI styles
├── templates/index.html            # Web UI template
├── app.py                          # Flask app and SQLite CRUD logic
├── Dockerfile                      # Production container image
├── requirements.txt                # Python dependencies
├── .env.example                    # Local/runtime configuration template
└── README.md
```

## <img src="./.github/assets/icon-usage.svg" width="30" align="top" alt=""/> Run Locally with Python

From this directory:

### Windows PowerShell

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```

### macOS/Linux

```bash
python3 -m pip install -r requirements.txt
cp .env.example .env
python3 app.py
```

Open the application at:

```text
http://127.0.0.1:8080/
```

The local SQLite file is created at `./data/taskboard.db` when using the default local configuration. The `data/` directory is ignored by Git.

## <img src="./.github/assets/icon-docker.svg" width="30" align="top" alt=""/> Run Locally with Docker

Build the image:

```bash
docker build -t taskboard-crud:local .
```

Run it with a named volume so tasks survive container recreation:

```bash
docker run --rm -d \
  --name taskboard-local \
  -v taskboard-data:/data \
  -p 127.0.0.1:18081:8080 \
  taskboard-crud:local
```

Verify the health endpoint and API:

```bash
curl http://127.0.0.1:18081/healthz
curl http://127.0.0.1:18081/api/tasks
```

Then open `http://127.0.0.1:18081/` in your browser.

Stop the local container:

```bash
docker rm -f taskboard-local
```

## <img src="./.github/assets/icon-cicd.svg" width="30" align="top" alt=""/> Deploy to EC2 with GitHub Actions

The application workflow is already included at:

```text
.github/workflows/deploy.yml
```

It uses the reusable tooling repository:

```text
Yousefa7medmaher/github-reusable-deployments
```

The workflow currently references `main` so it can run without requiring a release tag. For production, replace `@main` and `tooling_ref: main` with an immutable release tag such as `v1.0.0`.

### 1. Prepare the Application Repository

This folder is intended to become the root of a separate application repository. GitHub only discovers `.github/workflows/deploy.yml` when this folder is the repository root.

Before the first push, update these placeholders in `.github/workflows/deploy.yml`:

```text
YOUR_DOCKERHUB_USERNAME
example.com
```

Use your real Docker Hub namespace for the image and your real DNS domain for the public hostname.

### 2. Configure GitHub Secrets

Add these under **Settings → Secrets and variables → Actions → Secrets**:

| Secret | Value |
| --- | --- |
| `DOCKERHUB_USERNAME` | Docker Hub username |
| `DOCKERHUB_TOKEN` | Docker Hub access token, not your account password |
| `DEPLOY_SSH_PRIVATE_KEY` | Private key matching the `ci-deploy` key on EC2 |
| `APP_ENV_FILE` | Runtime environment variables for the container |

Example `APP_ENV_FILE`:

```env
APP_NAME=Taskboard CRUD
APP_MESSAGE=Hello from the testing EC2 deployment!
APP_VERSION=1.0.0
DATABASE_PATH=/data/taskboard.db
PORT=8080
```

### 3. Configure GitHub Variables

Add these under **Settings → Secrets and variables → Actions → Variables**:

| Variable | Example |
| --- | --- |
| `DEPLOY_SSH_HOST` | `203.0.113.10` |
| `DEPLOY_SSH_USER` | `ci-deploy` |

Create a GitHub Environment named `testing` if you want environment-scoped secrets and deployment history.

### 4. Prepare the EC2 Instance

On the EC2 instance, install Docker and Nginx, then create the deployment user:

```bash
sudo useradd --system --create-home --shell /bin/bash ci-deploy
sudo usermod -aG docker ci-deploy
```

Install the required packages:

```bash
sudo apt-get update
sudo apt-get install -y docker.io nginx gettext-base curl certbot python3-certbot-nginx
sudo systemctl enable --now docker nginx
```

Add the matching public key to:

```text
/home/ci-deploy/.ssh/authorized_keys
```

Verify the key before running CI:

```bash
ssh -i deploy_docker_host ci-deploy@<EC2_PUBLIC_IP> "docker ps"
```

Allow inbound traffic in the EC2 Security Group:

| Port | Source |
| --- | --- |
| `22` | Your administration IP or GitHub runner access path |
| `80` | Internet, for HTTP/Nginx |
| `443` | Internet, for HTTPS/Nginx |

The application port `18081` should remain private. The deploy script binds the container to `127.0.0.1` only.

### 5. Configure DNS and TLS

Point your domain or wildcard domain to the EC2 public IP:

```text
*.example.com -> <EC2_PUBLIC_IP>
```

The tag below produces this non-production hostname:

```text
deploy-taskboard.crud.testing.1.0.0
        │         │    │       │
        │         │    │       └── version
        │         │    └────────── environment
        │         └─────────────── project
        └──────────────────────── service
```

The resulting hostname is:

```text
crud-taskboard-testing.example.com
```

After the first deployment, provision TLS on EC2:

```bash
sudo certbot --nginx \
  -d crud-taskboard-testing.example.com \
  --non-interactive \
  --agree-tos \
  -m you@example.com
```

### 6. Trigger a Deployment

```bash
git add .
git commit -m "Deploy Taskboard CRUD"
git push origin main
git tag deploy-taskboard.crud.testing.1.0.0
git push origin deploy-taskboard.crud.testing.1.0.0
```

The pipeline performs:

```text
Parse tag
  → Build Docker image
  → Push image to Docker Hub
  → SSH to EC2
  → Run container on 127.0.0.1:18081
  → Configure Nginx
  → Run public HTTPS health check
```

Open:

```text
https://crud-taskboard-testing.example.com/
```

## <img src="./.github/assets/icon-config.svg" width="30" align="top" alt=""/> Deployment Configuration

| Setting | Value |
| --- | --- |
| Internal container port | `8080` |
| EC2 host port | `18081` |
| Health path | `/healthz` |
| Container data path | `/data` |
| Docker volume | `taskboard-data:/data` |
| Tunnel mode | Disabled by default |

The workflow uses:

```yaml
extra_docker_args: "-v taskboard-data:/data"
```

This named volume keeps the SQLite database when the deployment replaces the container. For a real production application, use PostgreSQL or a managed database instead of SQLite inside a single EC2 instance.

## <img src="./.github/assets/icon-warning.svg" width="30" align="top" alt=""/> Test Rollback

The reusable `deploy.sh` script keeps the previous container until the new container passes its local health check. If the new version fails:

1. The new container is removed.
2. The previous container is started again.
3. The previous container is renamed back to its original name.
4. The GitHub Actions job fails visibly.

To inspect a failed deployment on EC2:

```bash
docker ps
docker logs --tail 100 crud-taskboard-testing
```

## <img src="./.github/assets/icon-warning.svg" width="30" align="top" alt=""/> Destroy a Testing Deployment

Only use this for non-production environments:

```bash
git tag destroy-taskboard.crud.testing.1.0.0
git push origin destroy-taskboard.crud.testing.1.0.0
```

The destroy workflow disables the Nginx vhost and removes the Docker container. Production destruction is blocked by the reusable workflow.

## <img src="./.github/assets/icon-warning.svg" width="30" align="top" alt=""/> Troubleshooting

### The tag is rejected

Use lowercase names and strict semantic versioning:

```text
deploy-taskboard.crud.testing.1.0.0
```

### The local health check fails

Check the application and container first:

```bash
docker logs taskboard-local
curl http://127.0.0.1:18081/healthz
```

### The EC2 deployment succeeds locally but the public check fails

Check DNS, Nginx, and TLS:

```bash
sudo nginx -t
sudo nginx -T | grep -A10 crud-taskboard-testing
curl -v https://crud-taskboard-testing.example.com/healthz
```

### A tooling change is not used

The workflow checks out `Yousefa7medmaher/github-reusable-deployments` at `tooling_ref`. If the application uses `main`, changes on `main` are required. For production, create a release tag and update the application workflow deliberately.

## <img src="./.github/assets/icon-roadmap.svg" width="30" align="top" alt=""/> Next Step

Once this canary deploys successfully, replace `app.py` and the UI with your real service. Keep the health endpoint, container port contract, and deployment workflow stable while you evolve the application.
