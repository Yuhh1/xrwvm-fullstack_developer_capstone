# Best Cars Dealership — Full-Stack Dealer Reviews

Customers can search US dealerships by state, sign up, log in, and post car reviews. Django stores accounts and car models in SQLite. React provides the user interface. Express and MongoDB store dealerships and reviews. A Flask service scores review sentiment with VADER.

## Run the containerized project

From the repository root, set a local Django secret and start the services.

```sh
export DJANGO_SECRET_KEY="$(openssl rand -hex 32)"
docker compose up -d --build
```

Open http://localhost:8000/ for Django. Use http://localhost:3030/fetchDealers/Kansas for the Express endpoint and http://localhost:5050/analyze/Fantastic for the sentiment endpoint. Create a customer using **Register**. To create a Django administrator, run `docker compose exec web python manage.py createsuperuser`. Django and MongoDB use named volumes so data survives container restarts.

## CI and container delivery

GitHub Actions builds React, migrates and seeds Django, starts the real backend services, and exercises the UI with a visible Chromium browser. The `capstone-evidence` artifact contains screenshots from this isolated runner. A successful push to `main` then deploys the four services to a fresh Kubernetes cluster, checks the Django pages and backend responses, and delivers the three tested images as a downloadable archive tagged with the commit SHA.

For a separate deployment, set Django's `backend_url` and `sentiment_analyzer_url` to the actual service origins. Supply a unique `DJANGO_SECRET_KEY`, configure `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` for the public domain, and mount persistent storage at `/data` for Django and `/data/db` for MongoDB. The web container listens on port 8000 and the sentiment container on port 5000. Both accept a `PORT` override.

## Run in the Kubernetes lab

In the lab terminal, clone this repository and run `bash scripts/deploy_lab.sh` from the checkout after its CI/CD run succeeds. It builds and pushes the images to the assigned IBM Container Registry namespace, deploys them with MongoDB, and saves application data on the lab storage class. For prebuilt images, set `IMAGE_PREFIX` and `IMAGE_TAG` before running the helper.

If the lab reports that its storage class is missing, use `LAB_SESSION_STORAGE=1 bash scripts/deploy_lab.sh` for a session-only deployment. In this mode replacing the pod clears the lab accounts and reviews.

Keep port forwarding running. In **Launch Application**, open port **8000** for Django, and port **5000** with the path `/analyze/Fantastic` for sentiment. The URL to submit for the Django deployment is the one that opens the dealership landing page.
