# 🚀 DevOps TP — Usine Logicielle Complète

Pipeline CI/CD complet avec FastAPI, Jenkins, SonarQube, Docker, Trivy, Terraform, Ansible, Kubernetes, Prometheus et Grafana.

## 📁 Structure du projet

```
devops-tp/
├── app/
│   ├── main.py              # Application FastAPI
│   └── requirements.txt     # Dépendances Python
├── tests/
│   └── test_main.py         # Tests unitaires pytest
├── k8s/
│   ├── manifests.yml        # Deployment + Service + ServiceMonitor
│   └── monitoring.yml       # PrometheusRule + AlertmanagerConfig
├── terraform/
│   └── main.tf              # Infrastructure Kubernetes (provider K8s)
├── ansible/
│   ├── inventory/
│   │   └── minikube.ini     # Inventaire local
│   └── playbooks/
│       └── deploy.yml       # Playbook de déploiement
├── Dockerfile               # Multi-stage build
├── Jenkinsfile              # Pipeline complet (Ex 1→3)
├── sonar-project.properties # Config SonarQube
└── README.md
```

## 🔧 Prérequis à installer

| Outil | Version min | Commande de vérification |
|-------|-------------|--------------------------|
| Python | 3.12+ | `python3 --version` |
| Docker | 24+ | `docker --version` |
| Minikube | 1.33+ | `minikube version` |
| kubectl | 1.29+ | `kubectl version --client` |
| Terraform | 1.6+ | `terraform version` |
| Ansible | 2.16+ | `ansible --version` |
| Jenkins | 2.440+ | (via Docker) |

## 🚀 Démarrage rapide

### 1. Lancer Minikube
```bash
minikube start --cpus=4 --memory=8192
minikube addons enable ingress
minikube addons enable metrics-server
```

### 2. Lancer l'application localement (test rapide)
```bash
cd app
pip install -r requirements.txt
uvicorn main:app --reload
# → http://localhost:8000
# → http://localhost:8000/docs  (Swagger)
```

### 3. Lancer Jenkins (via Docker)
```bash
docker run -d \
  --name jenkins \
  -p 8080:8080 \
  -p 50000:50000 \
  -v jenkins_home:/var/jenkins_home \
  -v /var/run/docker.sock:/var/run/docker.sock \
  jenkins/jenkins:lts
```

### 4. Lancer SonarQube (via Docker)
```bash
docker run -d \
  --name sonarqube \
  -p 9000:9000 \
  sonarqube:community
# → http://localhost:9000 (admin/admin)
```

### 5. Configurer Jenkins

Dans Jenkins → Manage Jenkins :

**Plugins à installer :**
- Pipeline
- Git
- SonarQube Scanner
- Docker Pipeline
- HTML Publisher
- JUnit

**Credentials à créer :**
```
ID: dockerhub-credentials  → Username/Password (Docker Hub)
ID: sonarqube-token        → Secret text (token SonarQube)
```

**SonarQube Server :**
```
Manage Jenkins → Configure System → SonarQube servers
Name: SonarQube
URL: http://localhost:9000
Token: sonarqube-token
```

### 6. Terraform — Initialiser et déployer
```bash
cd terraform
terraform init
terraform plan -var="docker_image=ton-username/devops-tp-api:1"
terraform apply -var="docker_image=ton-username/devops-tp-api:1"
```

### 7. Exercice 4 — Stack Monitoring
```bash
# Installer kube-prometheus-stack via Helm
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

helm install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --set grafana.adminPassword=admin123

# Appliquer les règles de monitoring
kubectl apply -f k8s/monitoring.yml -n devops-tp

# Accéder à Grafana
kubectl port-forward svc/kube-prometheus-stack-grafana 3000:80 -n monitoring
# → http://localhost:3000 (admin / admin123)
```

## 📊 Dashboard Grafana suggéré

Importer le dashboard ID **15661** (Kubernetes Cluster Monitoring) puis ajouter des panels :
- **Panel 1** : `kube_pod_status_ready{namespace="devops-tp"}` → Santé des pods
- **Panel 2** : `rate(container_cpu_usage_seconds_total{namespace="devops-tp"}[5m])` → CPU
- **Panel 3** : `rate(app_requests_total[5m])` → Trafic entrant
- **Panel 4** : `kube_pod_container_status_restarts_total{namespace="devops-tp"}` → Restarts

## 🧪 Tests en local
```bash
# Installer les dépendances de test
pip install -r app/requirements.txt

# Lancer les tests avec couverture
pytest tests/ -v --cov=app --cov-report=html

# Voir le rapport de couverture
open reports/coverage-html/index.html
```

## 📸 Livrables attendus

1. ✅ Dashboard SonarQube (Quality Gate vert)
2. ✅ Image publiée sur Docker Hub : `username/devops-tp-api:BUILD_NUMBER`
3. ✅ Application accessible : `http://$(minikube ip):30080`
4. ✅ Dashboard Grafana actif avec métriques en temps réel
