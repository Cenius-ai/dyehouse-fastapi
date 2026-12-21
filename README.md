# Dyehouse — complete FastAPI recipe manager example app

**Dyehouse** is Apache-2.0-licensed and fully open-source: a recipe manager written in FastAPI that you can run, modify, and ship commercially without restrictions. Dyehouse is a server-rendered FastAPI + Jinja2 web application where a signed-in dyer keeps a private library of natural dye recipes by plant source, calculates mordant doses from fibre weight in grams using percentag…. Grab Dyehouse from this repo and self-host it, or [remix it on cenius.ai](https://cenius.ai/marketplace/p/dyehouse?ref=gh&utm_campaign=dyehouse-fastapi) — the platform grants full rebrand rights on every change.


[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE) ![Stack](https://img.shields.io/badge/Stack-FastAPI-3b82f6) [![Built with cenius.ai](https://img.shields.io/badge/Built%20with-cenius.ai-8b5cf6)](https://cenius.ai)

[![Open in cenius.ai](https://img.shields.io/badge/▶%20Open%20%26%20edit%20in-cenius.ai-8b5cf6?style=for-the-badge)](https://cenius.ai/marketplace/p/dyehouse?ref=gh&utm_campaign=dyehouse-fastapi)

> **▶ [Open & edit in cenius.ai](https://cenius.ai/marketplace/p/dyehouse?ref=gh&utm_campaign=dyehouse-fastapi)** — one click to an editable workspace: describe changes in plain English, get an instant preview, one-click deploy and host. Modifications made on the platform come with full rebrand & relicense rights.

_Local clone? See [Quick start](#quick-start) below. cenius.ai is the zero-setup path._

## Demo

![Dyehouse — recipe manager](.github/media/poster.png)

![Dyehouse demo — recipe manager built with FastAPI](.github/media/hero_flagship.gif)

▶ **[Full demo walkthrough](https://cenius.ai/marketplace/p/dyehouse?ref=gh&utm_campaign=dyehouse-fastapi)** — watch it on the project page · [download MP4](.github/media/demo.mp4)

## Screenshots

<img src=".github/media/shot-1.png" width="32%" alt="Dyehouse recipe manager screenshot 1"/> <img src=".github/media/shot-2.png" width="32%" alt="Dyehouse recipe manager screenshot 2"/> <img src=".github/media/shot-3.png" width="32%" alt="Dyehouse recipe manager screenshot 3"/>

## Quick start

```bash
./install.sh   # installs dependencies + seeds demo data
```

See [`INSTALL.md`](INSTALL.md) for full setup and usage instructions.

## Architecture

Open the repo and you'll find a complete FastAPI application (85 files). Top-level layout: `app/`, `static/`, `templates/`, `tests/`, `uploads/`. `install.sh` provisions dependencies and seeds demo data so the app starts with something real to explore. See [`INSTALL.md`](INSTALL.md) for complete setup instructions.

## Features

- Email/password accounts with private sessions
- Private dashboard overview
- Recipe CRUD by plant source
- Mordant ratio calculator per fibre weight
- Private swatch archive with uploaded photos
- Seeded demo account and starter library

## Usage guide

A walkthrough of the five things the app does, in the order a new dyer meets them.
Start with `sh install.sh`, then `sh start.sh`, then open <http://localhost:8000>.

### Sign in as the demo dyer

`/` is the public front page while you are signed out; it links to the sign-in card and shows
both demo credentials. The sign-in card prints them too — `demo@dyehouse.test` / `dyehouse123`
and `cenius@cenius.ai` / `cenius` — and the one-click **Sign in as the demo dyer** button signs
in as `demo@dyehouse.test`. Both demo accounts own a fully populated library (8 recipes across
8 plant sources, 6 swatches with photos), so every screen has real content on first paint;
once you sign in, `/` renders your dashboard directly.

Passwords are stored as salted bcrypt hashes (cost factor configurable through
`DYEHOUSE_BCRYPT_ROUNDS`, 12 by default) and are never written to a log.

Creating your own account from **Create an account** gives you an empty library: the dashboard
then shows the empty state with the two actions that start it off. Everything you record is
private to your account; another account's recipe or swatch id returns the styled 404 page.

### Record a dye recipe

**New recipe** (rail, or the dashboard's primary action) opens the form:

_Full guide: [`USAGE.md`](USAGE.md)_

## FAQ

### How do I get Dyehouse running locally?

Everything you need ships in this repo: clone it, run `./install.sh` to install dependencies and seed demo data, then follow [`INSTALL.md`](INSTALL.md) to start it. No external services required.

### How can I customize Dyehouse without editing code?

Open it on [cenius.ai](https://cenius.ai/marketplace/p/dyehouse?ref=gh&utm_campaign=dyehouse-fastapi) and describe the changes you want in plain English — the platform modifies the app and gives you a new, downloadable build.

### How is Dyehouse built technically?

Powered by FastAPI. This repo is the real thing — full source, seed data, and all — ready to clone and start up. Highlights include email/password accounts with private sessions.

### What license does Dyehouse use?

It is. Apache-2.0 licensing means you can build a product on it, sell it, or use it inside a company with no fees. Details: [LICENSE](LICENSE).

### Is white-labeling Dyehouse allowed?

Yes. The MIT license lets you remove the original branding and ship under your own name. For a guided approach, [remix it on cenius.ai](https://cenius.ai/marketplace/p/dyehouse?ref=gh&utm_campaign=dyehouse-fastapi): you get a fresh build with full rebrand and relicense rights.

## License & rebranding

Released under the [Apache License 2.0](LICENSE) (© 2026 Cenius AI) — free for personal and commercial use. The Cenius name/logo are trademarks (see NOTICE).

**Need a customized version?** [Remix this app on cenius.ai](https://cenius.ai/marketplace/p/dyehouse?ref=gh&utm_campaign=dyehouse-fastapi) — modifications made on the platform come with **full rebrand & relicense rights** over your derivative.

## Built with cenius.ai

This entire application — code, design, seeded demo data — was generated on **[cenius.ai](https://cenius.ai)** from a plain-English description.

- 🚀 [Build your own app on cenius.ai](https://cenius.ai)
- 🎛️ [Remix Dyehouse on the marketplace](https://cenius.ai/marketplace/p/dyehouse?ref=gh&utm_campaign=dyehouse-fastapi) — open it in a workspace, prompt for changes, and ship your own version.

More open-source apps: [the Cenius-ai catalog](https://github.com/Cenius-ai) · [showcase index](https://github.com/Cenius-ai/showcase)
