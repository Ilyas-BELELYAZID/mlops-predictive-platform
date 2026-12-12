pipeline {
    agent any

    options {
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '10'))
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
    }

    environment {
        IMAGE_NAME          = 'mlops-predictive-api'
        K8S_NAMESPACE       = 'mlops'
        K8S_DEPLOYMENT      = 'mlops-predictive-api'
        MIN_ACCURACY        = '0.85'
        DOCKERHUB_CREDS_ID  = 'dockerhub-creds'
        KUBECONFIG_CREDS_ID = 'kubeconfig-minikube'
    }

    stages {
        stage('1. Checkout & Metadata') {
            steps {
                checkout scm
                script {
                    env.SHORT_SHA = sh(
                        script: 'git rev-parse --short HEAD',
                        returnStdout: true
                    ).trim()
                    env.IMAGE_TAG = "1.0.${env.BUILD_NUMBER}-${env.SHORT_SHA}"
                    env.MODEL_VERSION = env.IMAGE_TAG
                }
                echo "Building traceable MLOps release: ${env.IMAGE_TAG}"
            }
        }

        stage('2. Setup Python Environment') {
            steps {
                sh '''
                    if [ ! -x ".venv/bin/pip" ]; then
                        rm -rf .venv
                        python3 -m venv .venv
                    fi
                    .venv/bin/python -m pip install --upgrade pip
                    .venv/bin/python -m pip install -r requirements-dev.txt
                '''
            }
        }

        stage('3. CI Gate: Code Linting (Flake8)') {
            steps {
                sh '.venv/bin/flake8 app src tests'
            }
        }

        stage('4. ML Training & Quality Gate') {
            steps {
                sh '''
                    MODEL_VERSION="${MODEL_VERSION}" MIN_ACCURACY="${MIN_ACCURACY}" \
                        .venv/bin/python -m src.train
                '''
                archiveArtifacts artifacts: 'models/metrics.json', fingerprint: true
            }
        }

        stage('5. CI Gate: Unit & API Tests') {
            steps {
                sh '.venv/bin/pytest -v --junitxml=test-results.xml'
            }
            post {
                always {
                    junit 'test-results.xml'
                }
            }
        }

        stage('6. Docker Build & Push') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: "${DOCKERHUB_CREDS_ID}",
                        usernameVariable: 'DOCKER_USER',
                        passwordVariable: 'DOCKER_PASS'
                    )
                ]) {
                    sh '''
                        echo "${DOCKER_PASS}" | docker login -u "${DOCKER_USER}" --password-stdin

                        FULL_IMAGE="${DOCKER_USER}/${IMAGE_NAME}:${IMAGE_TAG}"
                        LATEST_IMAGE="${DOCKER_USER}/${IMAGE_NAME}:latest"

                        docker build \
                            --build-arg MODEL_VERSION="${MODEL_VERSION}" \
                            -t "${FULL_IMAGE}" \
                            -t "${LATEST_IMAGE}" \
                            .
                    '''
                    retry(3) {
                        sh '''
                            FULL_IMAGE="${DOCKER_USER}/${IMAGE_NAME}:${IMAGE_TAG}"
                            LATEST_IMAGE="${DOCKER_USER}/${IMAGE_NAME}:latest"

                            docker push "${FULL_IMAGE}"
                            docker push "${LATEST_IMAGE}"
                        '''
                    }
                }
            }
            post {
                always {
                    sh 'docker logout || true'
                }
            }
        }

        stage('7. CD Deploy to Kubernetes') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: "${DOCKERHUB_CREDS_ID}",
                        usernameVariable: 'DOCKER_USER',
                        passwordVariable: 'DOCKER_PASS'
                    ),
                    file(
                        credentialsId: "${KUBECONFIG_CREDS_ID}",
                        variable: 'KUBECONFIG'
                    )
                ]) {
                    sh '''
                        FULL_IMAGE="${DOCKER_USER}/${IMAGE_NAME}:${IMAGE_TAG}"

                        kubectl apply -f k8s/00-namespace.yaml
                        kubectl apply -f k8s/01-configmap.yaml
                        kubectl apply -f k8s/03-service.yaml
                        kubectl apply -f k8s/04-hpa.yaml

                        sed "s|image: .*mlops-predictive-api:.*|image: ${FULL_IMAGE}|" k8s/02-deployment.yaml \
                            | kubectl apply -f -

                        kubectl rollout status deployment/${K8S_DEPLOYMENT} \
                            -n ${K8S_NAMESPACE} --timeout=300s
                    '''
                }
            }
        }

        stage('8. Post-Deploy Verification') {
            steps {
                withCredentials([
                    file(
                        credentialsId: "${KUBECONFIG_CREDS_ID}",
                        variable: 'KUBECONFIG'
                    )
                ]) {
                    sh '''
                        kubectl get pods -n ${K8S_NAMESPACE} -o wide
                        kubectl get hpa -n ${K8S_NAMESPACE}
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "Pipeline SUCCEEDED! Version ${env.IMAGE_TAG} is live on Kubernetes."
        }
        failure {
            echo "Pipeline FAILED at ${env.IMAGE_TAG ?: 'early stage'}. Existing production pods remain healthy and untouched."
        }
        always {
            sh 'rm -f test-results.xml'
            sh 'docker image prune -f || true'
        }
    }
}