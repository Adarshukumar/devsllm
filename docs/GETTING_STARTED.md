# Getting started

This guide takes you from an extracted project folder to your first request. You need **Python 3.10 or newer**, pip, and internet access for provider calls.

> **Before you begin:** A provider can be listed but still unavailable. A prompt sent with DevsLLM goes to a third-party provider.

## Install from PyPI

After a release is successfully published, install the package with:

```bash
python -m pip install devsllm
```

Until then, use the prepared distribution or follow the source-install steps below.

## Step 1: Open the project

Choose one of the following:

**Clone the published repository:**

```bash
git clone https://github.com/Adarshukumar/devsllm.git
cd devsllm
```

**Or extract the supplied ZIP** and open its folder:

```bash
cd devsllm-project
```

A clone contains the version currently published on GitHub; the ZIP contains this workspace version. In the workspace version, you should see `pyproject.toml` and a `devsllm/` folder at the project root; there is no `src/` folder.

## Step 2: Create and activate an environment

Create the environment:

```bash
python -m venv .venv
```

Activate it for your operating system:

**macOS / Linux**

```bash
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

Keep the environment activated for the remaining steps. If `python` is not available on your system, use the Python command configured for your installation, such as `python3` or `py`.

## Step 3: Install DevsLLM

From the folder containing `pyproject.toml`, run:

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

The editable install lets you change the local source without reinstalling after every edit. For a regular local install, use `python -m pip install .` instead. Reinstall after moving from the older `src/` layout.

## Step 4: Check the installation

```bash
devsllm version
devsllm providers
```

The first command should display a version. The second displays configuration-eligible providers. It does **not** contact each provider to verify that it works.

If the command is not found, check that your virtual environment is activated and repeat the install in Step 3. See [troubleshooting](TROUBLESHOOTING.md) for more help.

## Step 5: Send a prompt from the terminal

```bash
devsllm ask "Explain an API in one sentence."
```

This sends a real request to a third-party service. If successful, the response is printed in your terminal. Output and availability vary by provider. If the request fails, the error may include a trail of provider failures to help diagnose the problem.

## Step 6: Make a Python request

Create `hello.py` in the project folder and add:

```python
from devsllm import Client, NoProviderAvailable

client = Client(attempts=3, timeout=25)

try:
    print(client.ask("Explain an API in one sentence."))
except NoProviderAvailable as error:
    print("No provider succeeded:", error)
    for attempt in error.trail:
        print(" -", attempt)
```

Run the file from the same activated environment:

```bash
python hello.py
```

If no provider succeeds, read the failure trail and check your internet connection, provider configuration, and [troubleshooting guide](TROUBLESHOOTING.md).

> **Privacy:** Automatic failover can send the same prompt to multiple providers. Review their terms and privacy policies before sending sensitive information.

## Step 7: Choose what to learn next

| I want to… | Continue with… |
| :--- | :--- |
| Stream responses or choose a model | [Using DevsLLM](USAGE.md) |
| Configure an API key | [Using an API key](USAGE.md#3-use-an-api-key) |
| Run the local HTTP server | [Server guide](SERVER.md) |
| Understand risks and limitations | [Reliability review](RELIABILITY.md) |
| Fix a problem | [Troubleshooting](TROUBLESHOOTING.md) |

## Optional: Install extras

```bash
python -m pip install -e '.[impersonate]'  # optional browser fingerprinting
python -m pip install -e '.[dev]'          # development tools
python -m pip install -e '.[docs]'         # documentation tools
npm install -g agent-browser               # only for adapters that need it
```

Some adapters need credentials or a browser. Without optional `primp`, the standard-library transport does not reproduce a browser TLS fingerprint and may be blocked. See [provider notes](PROVIDERS.md).

To view the documentation site after installing the `docs` extra:

```bash
python -m mkdocs serve
```

Open the local address shown in your terminal. The site has light and dark modes.
