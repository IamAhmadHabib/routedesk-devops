pipeline {
    agent any
    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timestamps()
        timeout(time: 35, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }
    triggers { githubPush() }
    environment {
        KUBECONFIG = '/run/jenkins/rd-kube'
        BASE_URL = 'http://192.168.49.2:31080'
        PROM = 'http://192.168.49.2:31090'
        GRAFANA = 'http://192.168.49.2:31300'
    }
    stages {
        stage('Fetch') {
            steps {
                deleteDir()
                script {
                    def rev = checkout scm
                    env.TAG = "b${env.BUILD_NUMBER}-${rev.GIT_COMMIT.take(8)}"
                    echo "Repository  ${rev.GIT_URL}"
                    echo "Branch  ${rev.GIT_BRANCH}"
                    echo "Revision  ${rev.GIT_COMMIT}"
                }
                sh 'mkdir -p reports && git status --short --branch'
            }
        }
        stage('Build') {
            agent { docker { image 'python:3.12-slim'; reuseNode true } }
            environment { HOME = '/tmp' }
            steps { sh 'sh ci/build.sh' }
        }
        stage('Unit tests') {
            agent { docker { image 'python:3.12-slim'; reuseNode true } }
            steps { sh 'sh ci/unit.sh' }
            post { always { junit 'reports/unit-*.xml' } }
        }
        stage('Images') {
            steps { sh 'bash ci/images.sh' }
        }
        stage('Selenium') {
            steps { sh 'bash ci/functional.sh' }
            post { always { junit 'reports/functional.xml' } }
        }
        stage('Docker Hub') {
            steps { sh 'python3 ci/publish.py "$TAG"' }
        }
        stage('Minikube') {
            steps { sh 'bash ci/deploy.sh' }
        }
        stage('Monitoring') {
            steps { sh 'bash ci/monitor.sh' }
        }
        stage('Load and HPA') {
            steps { sh 'python3 -u ci/evaluate.py' }
        }
        stage('Recovery and rollout') {
            steps { sh 'python3 -u ci/resilience.py' }
        }
    }
    post {
        always {
            script {
                if (fileExists('reports/apps.yaml')) {
                    echo 'Verification window for the application and dashboards'
                    sleep time: 5, unit: 'MINUTES'
                }
                if (env.TAG && fileExists('ci/cleanup.sh')) {
                    sh 'bash ci/cleanup.sh'
                }
            }
        }
        cleanup {
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true, fingerprint: true
            deleteDir()
        }
    }
}
