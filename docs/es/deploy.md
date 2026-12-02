# Despliegue de la demo pública

*English: [../deploy.md](../deploy.md)*

Mezzanine está diseñado para correr en una sola computadora, y así se usa en las sesiones y en la
demo presencial. Una demo pública permite que cualquiera lo pruebe desde un navegador, por ejemplo
escaneando un código QR durante una presentación. Corre el mismo código en un modo público:

- **No se registra ninguna sesión.** La API acepta las llamadas de sesión y las descarta, y la
  pantalla de preparación se lo dice a quien visita. El identificador de participante es `guest`
  por defecto.
- **Cada visitante recibe una parte justa.** Como máximo 120 peticiones por minuto por cliente
  (una sesión hace unas pocas por ronda). Es un límite de mejor esfuerzo: depende de la dirección
  del cliente que reenvía el proxy. Aun así, el costo queda acotado por el número máximo de
  instancias del servidor.
- **La cámara sigue funcionando solo en el navegador de quien visita,** y los dispositivos MIDI
  son los suyos.

## Arquitectura

```
navegador ──► Firebase Hosting ──► interfaz estática (Nuxt, generada)
                   │               /api/soundfont, /api/models/face-landmarker (estáticos, CDN)
                   └── /api/** ──► Cloud Run: la aplicación FastAPI (MEZZANINE_PUBLIC_DEMO=1)
```

- La interfaz y la API comparten origen, así que el navegador no necesita CORS.
- El SoundFont (32 MB) y el modelo de la cara se sirven como archivos estáticos desde el CDN, en
  las URL que la interfaz ya usa. Firebase Hosting sirve los archivos estáticos antes que las
  reescrituras. Servirlos así también deja el SoundFont por debajo del límite de respuesta de
  32 MiB de Cloud Run.
- La imagen de la API (`Dockerfile`) descarga los corpus, el SoundFont y el modelo de la cara
  desde sus fuentes al construirse. También procesa una vez los corales de Bach y entrena los
  modelos al arrancar, igual que en local. Ninguno de estos archivos está en el repositorio ni lo
  publica el sitio, salvo el SoundFont y el modelo de la cara, cuyas licencias lo permiten (ver
  [ethics.md](ethics.md#cumplimiento-licencias-y-datos)).
- `MEZZANINE_PATH_PREFIX=/api` hace que la API responda bajo `/api`, porque Firebase Hosting
  reenvía la ruta sin quitar el prefijo.

## Configuración inicial (una sola vez)

1. Crear un proyecto de Firebase en <https://console.firebase.google.com> y pasarlo al plan
   **Blaze**. Cloud Run necesita una cuenta de facturación. Para una demo el uso queda dentro del
   nivel gratuito; conviene crear una alerta de presupuesto en Google Cloud.
2. Instalar las herramientas e iniciar sesión:
   ```bash
   brew install --cask google-cloud-sdk
   npm install -g firebase-tools
   gcloud auth login
   firebase login
   ```
3. Activar las APIs que usa el despliegue y permitir que la cuenta de construcción del proyecto
   construya imágenes de Cloud Run (en proyectos nuevos no está permitido y el primer despliegue
   falla con `PERMISSION_DENIED`):
   ```bash
   gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com --project <id-del-proyecto>
   gcloud projects add-iam-policy-binding <id-del-proyecto> \
     --member="serviceAccount:<número-del-proyecto>-compute@developer.gserviceaccount.com" \
     --role="roles/run.builder"
   ```
4. Tener los datos descargados en local (`.venv/bin/python scripts/download_data.py`). El script
   de despliegue copia el SoundFont y el modelo de la cara al sitio.

## Desplegar

```bash
scripts/deploy.sh <id-del-proyecto-de-firebase>
```

El script:
1. construye la imagen de la API con Cloud Build y la despliega en Cloud Run como
   `mezzanine-api` en `us-central1`, con un máximo de 2 instancias;
2. genera la interfaz con `NUXT_PUBLIC_API_BASE=/api`;
3. agrega los archivos estáticos y despliega en Firebase Hosting.

El sitio queda en `https://<id-del-proyecto>.web.app`.

La primera petición después de un rato sin visitas arranca una instancia, y el entrenamiento toma
unos 15 s. Antes de una presentación, abre el sitio una vez para despertarlo. Otra opción es
desplegar con `--min-instances 1` para mantener una instancia activa; eso cuesta un poco mientras
está encendida.

## Probar el modo público en local

```bash
MEZZANINE_PUBLIC_DEMO=1 MEZZANINE_PATH_PREFIX=/api .venv/bin/uvicorn mezzanine.api.app:app --port 8081
```

Luego abrir `http://localhost:8081/api/docs`.
