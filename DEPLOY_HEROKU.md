# Deploying MJBodyshop to Heroku

This public GitHub version is the deployable Django app. Some local-only
features are deliberately not in this public repository, so a Heroku deploy
from GitHub will not include them.

## Costs first

Heroku dynos and Heroku Postgres are paid. Check current Heroku pricing
before creating anything, and check what you already have running so you do
not pay twice. Nothing in this guide creates an app or add-on for you.

## 1. Create the app and database

1. In the Heroku dashboard, create a new app (choose a name; it becomes
   `your-app-name.herokuapp.com`).
2. In the app's Resources tab, add **Heroku Postgres**. This sets the
   `DATABASE_URL` config var automatically. The app uses it automatically;
   without it, it falls back to a local SQLite file.
3. Do not rely on SQLite on Heroku: Heroku's disk is ephemeral, so a SQLite
   database (and locally uploaded photos) are lost when the dyno restarts or
   you redeploy. Postgres keeps job data persistent.

## 2. Set config vars

In the app's Settings tab, under Config Vars, set:

| Config var | Value |
| --- | --- |
| `DJANGO_SECRET_KEY` | A long random secret you generate yourself. Never commit it to GitHub or share it in chat. |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_ALLOWED_HOSTS` | `your-app-name.herokuapp.com` |
| `DATABASE_URL` | Set automatically by Heroku Postgres. Do not type it yourself. |

Optional, only if you set up Amazon S3 for persistent job photos:

| Config var | Value |
| --- | --- |
| `AWS_STORAGE_BUCKET_NAME` | Your S3 bucket name |
| `AWS_ACCESS_KEY_ID` | S3 access key |
| `AWS_SECRET_ACCESS_KEY` | S3 secret key |
| `AWS_S3_REGION_NAME` | Bucket region, for example `eu-west-2` |

Without S3, uploaded photos sit on Heroku's ephemeral disk and will be lost
on restart/redeploy. Job data in Postgres is not affected.

CSRF trusted origins are derived from `DJANGO_ALLOWED_HOSTS` for
`.herokuapp.com` hosts. Set `DJANGO_CSRF_TRUSTED_ORIGINS` only if you add a
custom domain, for example `https://www.example.co.uk`.

## 3. Deploy from GitHub

1. In the app's Deploy tab, connect GitHub and choose this repository,
   branch `main`.
2. Deploy the branch manually (or enable automatic deploys if you want every
   push to `main` to deploy).
3. The `Procfile` runs migrations in the release phase
   (`release: python manage.py migrate --noinput`) and serves the app with
   gunicorn (`web: gunicorn config.wsgi`). Static files are served by
   WhiteNoise; Heroku's Python buildpack runs `collectstatic` for you.

## 4. Create your login

After the first successful deploy, open More -> Run console in the Heroku
dashboard and run:

```text
python manage.py createsuperuser
```

Choose your own username and password there. Never put the password in code,
GitHub, or chat.

## 5. Check it, then install it on your phone

1. Open `https://your-app-name.herokuapp.com` and log in. Check the job
   board, admin (`/admin/`), and that styling loads.
2. Heroku provides HTTPS, which the installable web app (PWA) needs.
3. Android/Chrome: open the address, log in, menu -> **Install app** or
   **Add to Home screen**.
4. iPhone/Safari: open the address, log in, **Share -> Add to Home Screen**.

You get an MJBodyshop home-screen icon that opens full-screen. Live job data
needs an internet connection; offline shows a fallback page only.

## Local Windows development still works

Locally nothing changes: no `DATABASE_URL` means SQLite, debug defaults on,
and `python manage.py runserver` works as before after
`pip install -r requirements.txt`.
