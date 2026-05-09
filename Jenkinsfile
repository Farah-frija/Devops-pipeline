// ═══════════════════════════════════════════════════════════════════════════
//  Jenkinsfile — Pipeline CI/CD complet
//  Exercices 1 → 3 : CI, Docker/Trivy, IaC (Terraform + Ansible + K8s)
// ═══════════════════════════════════════════════════════════════════════════
pipeline {

    // L'agent 'any' utilise n'importe quel nœud Jenkins disponible
    agent any

    // ── Variables globales ────────────────────────────────────────────────
    environment {
        // Credentials configurés dans Jenkins → Manage Credentials
        DOCKERHUB_CREDS  = credentials('dockerhub-credentials')   // username/password
        SONAR_TOKEN      = credentials('sonarqube-token')          // secret text

        // Paramètres du projet (à adapter)
        DOCKER_IMAGE     = "ton-username/devops-tp-api"
        DOCKER_TAG       = "${BUILD_NUMBER}"                       // ex: 42
        SONAR_URL        = "http://localhost:9000"
        APP_URL          = "http://$(minikube ip):30080"
    }

    // ── Options globales du pipeline ──────────────────────────────────────
    options {
        buildDiscarder(logRotator(numToKeepStr: '10'))  // Garder 10 builds max
        timeout(time: 30, unit: 'MINUTES')               // Timeout global
        timestamps()                                      // Horodatage dans les logs
    }

    stages {

        // ══════════════════════════════════════════════════════════════════
        // EXERCICE 1 — CI & Qualité du Code
        // ══════════════════════════════════════════════════════════════════

        stage('📥 Checkout') {
            steps {
                echo '=== Récupération du code source ==='
                checkout scm  // Clone le repo Git configuré dans le job Jenkins
                sh 'git log --oneline -5'  // Affiche les 5 derniers commits
            }
        }

        stage('📦 Install Dependencies') {
            steps {
                echo '=== Installation des dépendances Python ==='
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install --upgrade pip
                    pip install -r app/requirements.txt
                '''
            }
        }

        stage('🧪 Unit Tests') {
            steps {
                echo '=== Exécution des tests unitaires ==='
                sh '''
                    . venv/bin/activate
                    pytest tests/ -v \
                        --junitxml=reports/junit.xml \
                        --cov=app \
                        --cov-report=xml:reports/coverage.xml \
                        --cov-report=html:reports/coverage-html
                '''
            }
            post {
                always {
                    // Publication des résultats dans l'interface Jenkins
                    junit 'reports/junit.xml'
                    publishHTML([
                        reportDir: 'reports/coverage-html',
                        reportFiles: 'index.html',
                        reportName: 'Coverage Report'
                    ])
                }
            }
        }

        stage('🔍 SonarQube Analysis') {
            steps {
                echo '=== Analyse statique du code avec SonarQube ==='
                withSonarQubeEnv('SonarQube') {  // Nom configuré dans Jenkins → Configure System
                    sh '''
                        sonar-scanner \
                            -Dsonar.projectKey=devops-tp-api \
                            -Dsonar.projectName="DevOps TP API" \
                            -Dsonar.sources=app \
                            -Dsonar.tests=tests \
                            -Dsonar.python.coverage.reportPaths=reports/coverage.xml \
                            -Dsonar.python.version=3.12 \
                            -Dsonar.host.url=${SONAR_URL} \
                            -Dsonar.login=${SONAR_TOKEN}
                    '''
                }
            }
        }

        stage('🚦 Quality Gate') {
            steps {
                echo '=== Vérification du Quality Gate SonarQube ==='
                // Attend le résultat de SonarQube (max 5 min)
                // Le pipeline ÉCHOUE automatiquement si le QG n'est pas respecté
                timeout(time: 5, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        // ══════════════════════════════════════════════════════════════════
        // EXERCICE 2 — Livraison Continue : Docker & Trivy
        // ══════════════════════════════════════════════════════════════════

        stage('🐳 Docker Build') {
            steps {
                echo "=== Construction de l'image Docker : ${DOCKER_IMAGE}:${DOCKER_TAG} ==="
                sh "docker build -t ${DOCKER_IMAGE}:${DOCKER_TAG} -t ${DOCKER_IMAGE}:latest ."
                sh "docker images | grep ${DOCKER_IMAGE}"
            }
        }

        stage('🛡️ Security Scan (Trivy)') {
            steps {
                echo '=== Scan de vulnérabilités avec Trivy ==='
                sh '''
                    # Installer Trivy si absent
                    if ! command -v trivy &> /dev/null; then
                        curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh | sh -s -- -b /usr/local/bin
                    fi

                    # Scan avec sortie JUnit pour Jenkins
                    trivy image \
                        --exit-code 1 \
                        --severity HIGH,CRITICAL \
                        --format template \
                        --template "@/usr/local/share/trivy/templates/junit.tpl" \
                        -o reports/trivy-report.xml \
                        ${DOCKER_IMAGE}:${DOCKER_TAG}
                '''
                // Si exit-code 1 → Jenkins marque le build en ÉCHEC
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/trivy-report.xml'
                }
            }
        }

        stage('🚀 Docker Push') {
            steps {
                echo '=== Publication sur Docker Hub ==='
                sh '''
                    echo "${DOCKERHUB_CREDS_PSW}" | docker login -u "${DOCKERHUB_CREDS_USR}" --password-stdin
                    docker push ${DOCKER_IMAGE}:${DOCKER_TAG}
                    docker push ${DOCKER_IMAGE}:latest
                    docker logout
                '''
            }
        }

        // ══════════════════════════════════════════════════════════════════
        // EXERCICE 3 — Déploiement : Terraform + Ansible + K8s
        // ══════════════════════════════════════════════════════════════════

        stage('🏗️ Terraform Init & Plan') {
            steps {
                echo '=== Provisionnement infrastructure avec Terraform ==='
                dir('terraform') {
                    sh '''
                        terraform init
                        terraform validate
                        terraform plan -out=tfplan \
                            -var="docker_image=${DOCKER_IMAGE}:${DOCKER_TAG}"
                    '''
                    // Archiver le plan pour l'approbation
                    archiveArtifacts artifacts: 'tfplan'
                }
            }
        }

        stage('✅ Terraform Apply') {
            // Pause pour validation manuelle avant d'appliquer l'infra
            // (en prod, retirer input:true pour un déploiement 100% automatique)
            input {
                message "Appliquer l'infrastructure Terraform ?"
                ok "Oui, déployer"
            }
            steps {
                dir('terraform') {
                    sh 'terraform apply -auto-approve tfplan'
                    // Sauvegarder les outputs pour Ansible
                    sh 'terraform output -json > ../ansible/terraform-outputs.json'
                }
            }
        }

        stage('⚙️ Ansible Deploy') {
            steps {
                echo '=== Configuration et déploiement Kubernetes via Ansible ==='
                dir('ansible') {
                    sh '''
                        ansible-playbook \
                            -i inventory/minikube.ini \
                            playbooks/deploy.yml \
                            -e "docker_image=${DOCKER_IMAGE}" \
                            -e "docker_tag=${DOCKER_TAG}" \
                            -e "build_number=${BUILD_NUMBER}" \
                            -v
                    '''
                }
            }
        }

        stage('💨 Smoke Test') {
            steps {
                echo '=== Vérification accessibilité de l application ==='
                sh '''
                    # Attendre que les pods soient Ready (max 3 minutes)
                    kubectl rollout status deployment/devops-tp-api \
                        --namespace=devops-tp \
                        --timeout=180s

                    # Récupérer l URL Minikube
                    APP_URL=$(minikube service devops-tp-service --url -n devops-tp)
                    echo "Application disponible sur : $APP_URL"

                    # Test de santé
                    HEALTH=$(curl -s -o /dev/null -w "%{http_code}" $APP_URL/health)
                    if [ "$HEALTH" != "200" ]; then
                        echo "ÉCHEC : /health a retourné $HEALTH"
                        exit 1
                    fi
                    echo "✅ Smoke test réussi — API accessible et healthy"
                '''
            }
        }
    }

    // ── Notifications post-pipeline ───────────────────────────────────────
    post {
        success {
            echo "✅ Pipeline terminé avec succès — Image: ${DOCKER_IMAGE}:${DOCKER_TAG}"
        }
        failure {
            echo "❌ Pipeline échoué — Vérifier les logs ci-dessus"
            // emailext(
            //     to: 'equipe@exemple.com',
            //     subject: "❌ Build #${BUILD_NUMBER} échoué",
            //     body: "Voir : ${BUILD_URL}"
            // )
        }
        always {
            // Nettoyage de l image locale pour libérer l espace disque
            sh "docker rmi ${DOCKER_IMAGE}:${DOCKER_TAG} || true"
            cleanWs()
        }
    }
}
