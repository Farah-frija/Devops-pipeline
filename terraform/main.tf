# ═══════════════════════════════════════════════════════════════
#  Terraform — Provisionnement Kubernetes Local (Minikube)
#  Provider : kubernetes (interagit avec le cluster via kubeconfig)
# ═══════════════════════════════════════════════════════════════

terraform {
  required_version = ">= 1.6.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.27"
    }
  }
}

# ── Provider ────────────────────────────────────────────────────
provider "kubernetes" {
  # Utilise le contexte Minikube du kubeconfig local
  config_path    = "~/.kube/config"
  config_context = "minikube"
}

# ── Variables ───────────────────────────────────────────────────
variable "docker_image" {
  description = "Image Docker à déployer (ex: username/app:42)"
  type        = string
}

variable "app_namespace" {
  description = "Namespace Kubernetes"
  type        = string
  default     = "devops-tp"
}

variable "replicas" {
  description = "Nombre de réplicas"
  type        = number
  default     = 2
}

# ── Namespace ───────────────────────────────────────────────────
resource "kubernetes_namespace" "devops_tp" {
  metadata {
    name = var.app_namespace
    labels = {
      managed-by  = "terraform"
      environment = "local"
    }
  }
}

# ── Deployment ──────────────────────────────────────────────────
resource "kubernetes_deployment" "api" {
  metadata {
    name      = "devops-tp-api"
    namespace = kubernetes_namespace.devops_tp.metadata[0].name
    labels = {
      app        = "devops-tp-api"
      managed-by = "terraform"
    }
  }

  spec {
    replicas = var.replicas

    selector {
      match_labels = { app = "devops-tp-api" }
    }

    # Stratégie de mise à jour sans interruption de service
    strategy {
      type = "RollingUpdate"
      rolling_update {
        max_unavailable = "1"
        max_surge       = "1"
      }
    }

    template {
      metadata {
        labels = {
          app = "devops-tp-api"
        }
        annotations = {
          # Prometheus va scraper ce pod automatiquement
          "prometheus.io/scrape" = "true"
          "prometheus.io/port"   = "8000"
          "prometheus.io/path"   = "/metrics"
        }
      }

      spec {
        container {
          name  = "api"
          image = var.docker_image
          image_pull_policy = "Always"

          port {
            container_port = 8000
            name           = "http"
          }

          # Limites de ressources
          resources {
            requests = {
              cpu    = "100m"
              memory = "128Mi"
            }
            limits = {
              cpu    = "500m"
              memory = "256Mi"
            }
          }

          # Probe de démarrage (évite les faux-positifs au boot)
          startup_probe {
            http_get {
              path = "/health"
              port = 8000
            }
            failure_threshold     = 30
            period_seconds        = 3
          }

          # Probe de vivacité (redémarre si bloqué)
          liveness_probe {
            http_get {
              path = "/health"
              port = 8000
            }
            initial_delay_seconds = 10
            period_seconds        = 15
            failure_threshold     = 3
          }

          # Probe de disponibilité (retire du LB si pas prêt)
          readiness_probe {
            http_get {
              path = "/health"
              port = 8000
            }
            initial_delay_seconds = 5
            period_seconds        = 10
          }
        }
      }
    }
  }
}

# ── Service (NodePort pour accès depuis l hôte Minikube) ────────
resource "kubernetes_service" "api" {
  metadata {
    name      = "devops-tp-service"
    namespace = kubernetes_namespace.devops_tp.metadata[0].name
  }

  spec {
    selector = { app = "devops-tp-api" }
    type     = "NodePort"

    port {
      name        = "http"
      port        = 80
      target_port = 8000
      node_port   = 30080
    }
  }
}

# ── Outputs (utilisés par Ansible) ──────────────────────────────
output "namespace" {
  value = var.app_namespace
}

output "service_node_port" {
  value = 30080
}

output "deployment_name" {
  value = kubernetes_deployment.api.metadata[0].name
}
