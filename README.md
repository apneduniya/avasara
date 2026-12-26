<h1 align="center">Avasara 🎯</h1>

<p align="center">Hackathons, gigs, grants and events, <b>matched to you</b> and sent <b>straight to your DMs</b> 📬</p>

<div align="center">

[![Site: useavasara.com](https://img.shields.io/badge/Site-useavasara.com-2F5BEA?style=for-the-badge)](https://useavasara.com)
[![Pull requests welcome](https://img.shields.io/badge/PRs-welcome-1a7f37?style=for-the-badge&logo=github&logoColor=white)](https://github.com/apneduniya/avasara/pulls)
[![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?style=for-the-badge&logo=python&logoColor=white)](api)
[![Next.js](https://img.shields.io/badge/Next.js-web-111114?style=for-the-badge&logo=nextdotjs&logoColor=white)](platform)
[![MIT licence](https://img.shields.io/badge/Licence-MIT-E8590C?style=for-the-badge)](LICENSE)

</div>

<p align="center">
  <a href="https://useavasara.com"><img src=".github/assets/home.webp" alt="The Avasara home page: Let the opportunity find you, above a phone full of opportunity alerts" width="1000"></a>
</p>

<p align="center"><i>"Avasara" means opportunity. The idea is that it finds you, not the other way round.</i></p>

## 🎥 DEMO

[![Watch the demo video](https://i.vimeocdn.com/video/2008512123-7fd3492cb683e1ee2b72c798b648d6f217a2a3eb1210f5d79ac7d32a80ab2de8-d?mw=1200)](https://player.vimeo.com/video/1074352352?h=6996007093)

*The first version, from the hackathon where it started.*

## 📙 Features

- 🔎 **Looks everywhere for you**: hackathons, bounties, grants, jobs and events from many platforms.
- 🧠 **Ranks by fit**: your skills and preferences decide what comes first.
- 📬 **Comes to you**: alerts on Telegram, or through [Poke](https://poke.com).
- 👍 **Learns from you**: your feedback changes what you see next.
- 🤖 **MCP server**: your own AI assistant can search for opportunities.
- ⚡ **No waiting**: your list is ranked in the background, before you open it.

## 🧠 How it works

```mermaid
flowchart LR
    A[Platforms] --> B[scraper]
    B --> C[(Postgres)]
    B --> D[ranker]
    D --> C
    D --> E[notifier]
    E --> F[Telegram and Poke]
    C --> G[api]
    G --> H[Website and MCP]
```

Each box is its own small service. They pass work to each other through RabbitMQ, so a slow scrape never holds up an alert. More in [the docs](docs/README.md).

## 🚀 Quick Start

**You need:** Docker. Postgres, Redis and RabbitMQ are included.

```bash
git clone https://github.com/apneduniya/avasara.git
cd avasara
cp .env.example .env
```

Fill in `.env`. You need at least a Telegram bot token and one AI key. Then:

```bash
docker compose -f docker-compose.dev.yml up -d --build
```

The API is at http://localhost:8000. For the website:

```bash
cd platform
npm install
npm run dev
```

## 🗂 Project layout

| Path | What's inside |
|---|---|
| [`scraper`](scraper) | Finds opportunities |
| [`ranker`](ranker) | Decides who each one suits |
| [`notifier`](notifier), [`telegram-bot`](telegram-bot) | Alerts and chat |
| [`api`](api) | The API |
| [`mcp`](mcp) | Search for AI assistants |
| [`platform`](platform) | The website |
| [`shared`](shared), [`infra`](infra) | Code every service uses |
| [`docs`](docs/README.md) | Architecture, ranking, database and deployment |

## 🤗 Contributing

1. Fork the repository.
2. Create a new branch: `git checkout -b feature-name`.
3. Make your changes.
4. Push your branch: `git push origin feature-name`.
5. Create a pull request.

## 🙏 Acknowledgements

- [Edu Chain](https://educhain.xyz/), whose team helped when the first version got stuck.
- [@leen-neel](https://github.com/leen-neel) for work on the landing page.

## 🧾 License

[MIT](LICENSE).

<p align="center">Made with ❤️ by <a href="https://thatsmeadarsh.com">Adarsh Gupta</a></p>
