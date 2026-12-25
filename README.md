# MEDHODYA

A free Vedic Jyotish platform for India, in Hindi and English: reproducible chart calculations, traditional interpretations with sources, and an AI companion that explains but never calculates.

**Status: in development, not launched.** Accounts, Kundli, Panchang, marriage matching, Muhurat, the Library and a Companion without AI work in Hindi and English. No Jyotishi has reviewed the interpretations, and the site says so. Readings from old books are built but hidden until a Jyotishi approves them.

Astrology is a traditional interpretive system. Its predictions are not scientifically established.

## Run it on your computer
Install [Node.js 22 or later](https://nodejs.org), [Docker](https://docs.docker.com/get-started/get-docker/) and [uv](https://docs.astral.sh/uv/getting-started/installation/). Start Docker, then run this in the project folder:

```
npm start
```

The first run downloads several large packages and can take a while. When it prints "Ready", open http://127.0.0.1:3000. Emails from the site appear at http://127.0.0.1:54324; nothing is really sent.

## Documents
| Read | For |
|---|---|
| [Product requirements](docs/PRODUCT_REQUIREMENTS.md) | What we are building and for whom |
| [System architecture](docs/SYSTEM_ARCHITECTURE.md) | How it fits together |
| [Technology choices](docs/TECH_STACK.md) | Tools, licensing, cost |
| [Database](docs/DATABASE_SCHEMA.md) | Tables, access, deletion |
| [API](docs/API_SPECIFICATION.md) | Endpoints |
| [Calculation conventions](docs/JYOTISH_CALCULATION_CONVENTIONS.md) | Ayanamsa, nodes, houses, Dasha |
| [Knowledge](docs/KNOWLEDGE_ARCHITECTURE.md) | Books, rights, rule review |
| [AI Companion](docs/AI_ASSISTANT_DESIGN.md) | Models, checks, memory |
| [Security and privacy](docs/SECURITY_AND_PRIVACY.md) | Threats, law, retention |
| [Testing](docs/TESTING_STRATEGY.md) | How accuracy is checked |
| [Roadmap](docs/DEVELOPMENT_ROADMAP.md) | Phases and Phase 1 scope |
| [Deployment](docs/DEPLOYMENT_GUIDE.md) | Environments and accounts |
