# Public demo deployment

*Español: [es/deploy.md](es/deploy.md)*

Mezzanine is designed to run on one computer, and that is how it is used for sessions and the
in-person demo. A public demo lets anyone try it from a browser, for example by scanning a QR
code during a presentation. It runs the same code in a public mode:

- **No session is recorded.** The API accepts the session calls and discards them, and the
  setup page tells visitors so. The participant ID defaults to `guest`.
- **Each visitor gets a fair share.** At most 120 requests per minute per client (a session
  makes a few per round). This is best effort: it relies on the forwarded client address. The
  cost is bounded regardless by the maximum number of server instances.
- **The camera still works only in the visitor's browser,** and MIDI devices are the visitor's
  own.

## Architecture

```
browser ──► Firebase Hosting ──► static interface (Nuxt, generated)
                 │               /api/soundfont, /api/models/face-landmarker (static, CDN)
                 └── /api/** ──► Cloud Run: the FastAPI app (MEZZANINE_PUBLIC_DEMO=1)
```

- The interface and the API share one origin, so the browser needs no CORS.
- The SoundFont (32 MB) and the face model are served as static files from the CDN at the URLs
  the interface already uses. Firebase Hosting serves static files before rewrites. Serving them
  this way also keeps the SoundFont below Cloud Run's 32 MiB response limit.
- The API image (`Dockerfile`) downloads the corpora, the SoundFont and the face model from
  their sources while it is built. It also parses the Bach chorales once and trains the models
  at startup, as it does locally. None of these files is in the repository or published by the
  site except the SoundFont and the face model, whose licenses allow it (see
  [ethics.md](ethics.md#compliance-licenses-and-data)).
- `MEZZANINE_PATH_PREFIX=/api` makes the API answer under `/api`, because Firebase Hosting
  forwards the path without removing the prefix.

## One-time setup

1. Create a Firebase project at <https://console.firebase.google.com> and upgrade it to the
   **Blaze** plan. Cloud Run needs a billing account. For a demo the use stays within the free
   tier; a budget alert in Google Cloud is a good idea.
2. Install the tools and sign in:
   ```bash
   brew install --cask google-cloud-sdk
   npm install -g firebase-tools
   gcloud auth login
   firebase login
   ```
3. Enable the APIs the deploy uses, and let the project's build account build Cloud Run images
   (new projects don't allow it by default, and the first deploy fails with `PERMISSION_DENIED`):
   ```bash
   gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com --project <project-id>
   gcloud projects add-iam-policy-binding <project-id> \
     --member="serviceAccount:<project-number>-compute@developer.gserviceaccount.com" \
     --role="roles/run.builder"
   ```
4. Have the data downloaded locally (`.venv/bin/python scripts/download_data.py`). The deploy
   script copies the SoundFont and the face model into the site.

## Deploy

```bash
scripts/deploy.sh <firebase-project-id>
```

The script:
1. builds the API image with Cloud Build and deploys it to Cloud Run as `mezzanine-api` in
   `us-central1`, with at most 2 instances;
2. generates the interface with `NUXT_PUBLIC_API_BASE=/api`;
3. adds the static files and deploys to Firebase Hosting.

The site is then at `https://<project-id>.web.app`.

The first request after a while without visitors starts an instance, and training takes about
15 s. Before a presentation, open the site once to wake it up. Alternatively, deploy with
`--min-instances 1` to keep one instance warm; that costs a little while it is running.

## Try the public mode locally

```bash
MEZZANINE_PUBLIC_DEMO=1 MEZZANINE_PATH_PREFIX=/api .venv/bin/uvicorn mezzanine.api.app:app --port 8081
```

Then `http://localhost:8081/api/docs`.
