![DevsLLM — one interface for text chat across providers](assets/devsllm-banner.svg)

# DevsLLM documentation

A practical guide to installing, using, and understanding DevsLLM. Start with the first step if you're new, or jump to the topic you need.

## Start here

| Step | What you'll do | Guide |
| :--- | :--- | :--- |
| **1 · Install** | Set up Python, create an environment, and install the project. | [Getting started](GETTING_STARTED.md) |
| **2 · Make a request** | Send your first prompt from the CLI or Python. | [Your first request](GETTING_STARTED.md#step-5-send-a-prompt-from-the-terminal) |
| **3 · Configure** | Choose a provider, use an API key, or stream a reply. | [Using DevsLLM](USAGE.md) |
| **4 · Run locally** | Start the HTTP server and send a request. | [Server guide](SERVER.md) |
| **5 · Review** | Understand privacy, reliability, and deployment limits. | [Reliability review](RELIABILITY.md) |

> **Important:** A provider listed as eligible is not necessarily online. Requests are sent to third-party providers; automatic failover may send the same prompt to more than one.

## Find a guide

| Topic | What you'll find |
| :--- | :--- |
| [🧩 API reference](API.md) | Client settings, completions, catalogue methods, and errors. |
| [🖥️ CLI](CLI.md) | Terminal commands and options. |
| [🔌 Providers](PROVIDERS.md) | Provider notes, opt-in flags, and the adapter contract. |
| [🌐 HTTP server](SERVER.md) | Endpoints, request formats, streaming, and deployment cautions. |
| [📖 Recipes](RECIPES.md) | Patterns for common use cases. |
| [🗺️ Architecture](ARCHITECTURE.md) | Routing, failover, timeouts, and project internals. |
| [💭 Design notes](DESIGN.md) | Design decisions and trade-offs. |
| [🧪 Testing](TESTING.md) | The offline testing approach and future verification guidance. |
| [🛡️ Reliability and security](RELIABILITY.md) | Known risks and remaining work. |
| [🩺 Troubleshooting](TROUBLESHOOTING.md) | Common problems and possible fixes. |
| [🗂️ File inventory](FILE_INVENTORY.md) | A static map of project files and definitions. |

---

**Ready to begin?** [Go to the installation guide →](GETTING_STARTED.md)
