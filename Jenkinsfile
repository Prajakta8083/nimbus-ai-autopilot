// Nimbus AI test pipeline. DESIGNED but NOT yet run on a real Jenkins server.
// Needs on the Jenkins side: Python 3.11+, plugins "HTML Publisher" and "Allure", a Linux agent.
pipeline {
    agent any
    triggers { cron('H 2 * * *') }          // nightly run around 02:00
    options { timeout(time: 20, unit: 'MINUTES') }

    stages {
        stage('Setup') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install -r requirements-dev.txt
                    python -m playwright install --with-deps chromium
                '''
            }
        }
        stage('Unit + API + UI + Performance') {
            steps {
                // GEMINI_API_KEY is NOT needed: default tests use a fake Gemini
                sh '. .venv/bin/activate && python tools/run_all.py'
            }
        }
        stage('Live smoke (nightly only)') {
            when { triggeredBy 'TimerTrigger' }
            environment { GEMINI_API_KEY = credentials('gemini-api-key'); RUN_LIVE = '1' }
            steps {
                sh '. .venv/bin/activate && pytest -m live -v'   // would have caught the retired model
            }
        }
        stage('Flakiness check (nightly only)') {
            when { triggeredBy 'TimerTrigger' }
            steps { sh '. .venv/bin/activate && python tools/analyze_flakiness.py' }
        }
    }
    post {
        always {
            junit 'reports/junit.xml'
            publishHTML(target: [reportDir: 'reports', reportFiles: 'report.html', reportName: 'Pytest Report', keepAll: true])
            publishHTML(target: [reportDir: 'reports/htmlcov', reportFiles: 'index.html', reportName: 'Coverage', keepAll: true])
            allure results: [[path: 'reports/allure-results']]
            archiveArtifacts artifacts: 'reports/performance.json, reports/flakiness.json, reports/playwright/**', allowEmptyArchive: true
        }
    }
}
