# One-command local deployment: test -> build -> deploy -> verify
# Works with Docker Desktop Kubernetes (default) or minikube (-Minikube).
param(
    [switch]$Minikube,
    [string]$Tag = (Get-Date -Format "yyyyMMddHHmmss")
)
$ErrorActionPreference = "Continue"   # native tools write to stderr; we check $LASTEXITCODE instead
Set-Location (Split-Path $PSScriptRoot -Parent)
$image = "task-api:$Tag"

Write-Host "==> [CI] Running lint + unit tests" -ForegroundColor Cyan
if (-not (Test-Path .venv)) { python -m venv .venv }
& .venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements-dev.txt
& .venv\Scripts\python -m flake8 app tests; if ($LASTEXITCODE) { throw "lint failed" }
& .venv\Scripts\python -m pytest -q; if ($LASTEXITCODE) { throw "tests failed" }

Write-Host "==> [CI] Building Docker image $image" -ForegroundColor Cyan
docker build --build-arg APP_VERSION=$Tag -t $image -t task-api:latest .
if ($LASTEXITCODE) { throw "docker build failed" }
if ($Minikube) { minikube image load $image; if ($LASTEXITCODE) { throw "image load failed" } }

Write-Host "==> [CD] Deploying to Kubernetes ($(kubectl config current-context))" -ForegroundColor Cyan
foreach ($path in "k8s/namespace.yaml", "k8s/", "monitoring/k8s/") {
    kubectl apply -f $path
    if ($LASTEXITCODE) { throw "kubectl apply -f $path failed" }
}
kubectl -n devops-demo set image deployment/task-api task-api=$image
kubectl -n devops-demo rollout status deployment/task-api --timeout=180s
if ($LASTEXITCODE) {
    Write-Host "Rollout failed - rolling back" -ForegroundColor Red
    kubectl -n devops-demo rollout undo deployment/task-api
    exit 1
}
kubectl -n devops-demo rollout status deployment/prometheus --timeout=180s
kubectl -n devops-demo rollout status deployment/grafana --timeout=180s

Write-Host "==> Deployed resources" -ForegroundColor Cyan
kubectl -n devops-demo get deploy,pods,svc,hpa

$base = "http://localhost"
if ($Minikube) { $base = "http://$(minikube ip)" }
Write-Host ""
Write-Host "Task API   : ${base}:31080"           -ForegroundColor Green
Write-Host "Prometheus : ${base}:31090"           -ForegroundColor Green
Write-Host "Grafana    : ${base}:31300  (admin/admin)" -ForegroundColor Green
Write-Host "(minikube on Docker driver: use 'minikube service -n devops-demo <name>' instead)"
