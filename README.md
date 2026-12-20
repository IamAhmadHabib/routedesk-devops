# RouteDesk
RouteDesk plans a round trip through two to eight campus stops. A browser talks to the web service, dispatch validates and saves deliveries in Redis, and the planner searches all visiting orders for the shortest round trip. Distances use a small example coordinate grid in kilometres.

## Run the pipeline
1. Use a Linux Jenkins agent with Git, Python 3, Docker Engine, kubectl, curl and OpenSSL. Install Pipeline, Git, GitHub, Docker Pipeline and JUnit. The job uses an isolated Minikube Docker profile named minikube with containerd, metrics-server and the standard storage provisioner. Check the node IP in Jenkinsfile.
2. Create the routedesk namespace. Provide a kubeconfig at /run/jenkins/rd-kube with a routedesk context, namespace administration and read access to pod metrics in this namespace. Keep this file outside source control. The node ports 31080, 31090 and 31300 must be reachable from the agent.
3. Build the Selenium runner if it is not already present with `docker build -t todo-selenium-tests:latest -f ci/Dockerfile.selenium .`. The lab reuses an existing runner with the same versions of Chromium, Selenium and pytest. Tests are mounted from this repository.
4. Provide Docker Hub push access for the three routedesk repositories. Use the Jenkins user's Docker credential helper or supply short-lived per-repository registry tokens in a mode-600 /run/jenkins/rd-grants JSON object mapped by repository name. The publishing step consumes that file once. No login is committed. Change the image namespace throughout the project if using your own registry account.
5. Create a Pipeline from SCM using the main branch, Jenkinsfile, and a push webhook to the Jenkins /github-webhook/ endpoint. Enable the GitHub hook trigger. A revision receives a build-number and commit tag, with a second web image that displays total distance.
6. Check JUnit results and the reports archive. The deployment stays up for a three-minute review after verification. Cleanup deletes this application's labelled objects and the build's image tags. Each run uses disposable Redis data. Use an isolated lab cluster and do not keep real records in this demo.

## Experiments
For a short laboratory run, set the Minikube metrics-server interval to 15 seconds. Wait for the first CPU reading. The load controller checks that the metrics API and the HPA have valid readings before recording a baseline.

The pipeline runs 14 unit cases and four browser workflows. It records the workload, HPA readings, HTTP probes, pod replacements and storage identity. The fixed control caps the planner at one replica. Jenkins restores the four-replica ceiling at unchanged demand. Locust keeps eight users active through the transition and final sample. The separate Grafana dashboards cover request rates, response times, CPU, memory, health and scaling.

## Files
- `web/`, `dispatch/`, `planner/` and `common.py` implement the services and instrumentation.
- `ci/` contains build, pytest, Selenium, registry, workload, recovery and cleanup scripts.
- `k8s/` defines the deployments, services, dynamic storage claim and CPU autoscaler. Minikube creates its matching persistent volume.
- `monitoring/` contains Prometheus discovery, a namespace-scoped metrics collector and Grafana provisioning files.
