// Alternative CI/CD pipeline for Jenkins (same stages as GitHub Actions)
pipeline {
    agent any
    environment {
        IMAGE = "task-api"
        TAG   = "${env.BUILD_NUMBER}"
        NS    = "devops-demo"
    }
    stages {
        stage('Checkout') { steps { checkout scm } }
        stage('Test') {
            steps {
                sh '''
                  python3 -m venv .venv
                  . .venv/bin/activate
                  pip install -r requirements-dev.txt
                  flake8 app tests
                  pytest -v --junitxml=test-results.xml
                '''
            }
            post { always { junit 'test-results.xml' } }
        }
        stage('Build Image') {
            steps { sh 'docker build --build-arg APP_VERSION=$TAG -t $IMAGE:$TAG -t $IMAGE:latest .' }
        }
        stage('Push Image') {
            when { branch 'main' }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub',
                        usernameVariable: 'U', passwordVariable: 'P')]) {
                    sh '''
                      echo "$P" | docker login -u "$U" --password-stdin
                      docker tag $IMAGE:$TAG $U/$IMAGE:$TAG
                      docker push $U/$IMAGE:$TAG
                    '''
                }
            }
        }
        stage('Deploy to Kubernetes') {
            when { branch 'main' }
            steps {
                withCredentials([file(credentialsId: 'kubeconfig', variable: 'KUBECONFIG'),
                                 usernamePassword(credentialsId: 'dockerhub',
                                     usernameVariable: 'U', passwordVariable: 'P')]) {
                    sh '''
                      kubectl apply -f k8s/
                      kubectl apply -f monitoring/k8s/
                      kubectl -n $NS set image deployment/task-api task-api=$U/$IMAGE:$TAG
                      kubectl -n $NS rollout status deployment/task-api --timeout=180s
                    '''
                }
            }
        }
    }
    post {
        failure { sh 'kubectl -n $NS rollout undo deployment/task-api || true' }
    }
}
