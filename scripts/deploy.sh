#!/usr/bin/env bash
# Deploy the public demo: the API to Cloud Run and the interface to Firebase Hosting.
# Usage: scripts/deploy.sh <firebase-project-id>   (see docs/deploy.md for the one-time setup)
set -euo pipefail

PROJECT="${1:?Usage: scripts/deploy.sh <firebase-project-id>}"
REGION="us-central1" # must match the rewrite in firebase.json
SERVICE="mezzanine-api"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "==> API: building the image and deploying it to Cloud Run"
gcloud run deploy "$SERVICE" \
  --project "$PROJECT" --region "$REGION" --source . \
  --allow-unauthenticated \
  --memory 1Gi --cpu 1 \
  --min-instances 0 --max-instances 2 \
  --timeout 60 \
  --quiet # accept creating the image repository on the first deploy

echo "==> Interface: static build that calls the API under /api"
(cd web && pnpm install --frozen-lockfile && NUXT_PUBLIC_API_BASE=/api pnpm generate)

# The SoundFont (32 MB) and the face model are served as static files, from the CDN, at the URLs
# the interface asks the API for; Firebase Hosting serves static files before rewrites
PUBLIC="web/.output/public"
mkdir -p "$PUBLIC/api/models"
cp data/soundfonts/GeneralUser-GS.sf2 "$PUBLIC/api/soundfont"
cp data/models/face_landmarker.task "$PUBLIC/api/models/face-landmarker"

echo "==> Interface: deploying to Firebase Hosting"
firebase deploy --only hosting --project "$PROJECT"
