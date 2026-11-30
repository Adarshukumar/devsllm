"""Run me: python examples/quickstart.py

Shows the four things devsllm does: catalogue, one-shot, streaming, failover.
"""

from devsllm import Client, NoProviderAvailable

client = Client(attempts=3, print_provider_info=True)

print(f"{len(client.available())} of {len(client.get_chat_providers())} providers are ready\n")

# 1. one-shot
print("ask  ->", client.ask("Reply with exactly: DEVS OK").strip())

# 2. OpenAI-shaped call with a pinned provider/model
try:
    reply = client.chat.completions.create(
        model="Gemini/gemini-3.6-flash",
        messages=[{"role": "user", "content": "say PONG"}],
        max_tokens=10,
    )
    print("pin  ->", (reply.choices[0].message.content or "").strip())
except NoProviderAvailable as exc:
    print("pin  -> failed:", exc)

# 3. streaming
print("stream -> ", end="")
for chunk in client.chat.completions.create(
    model="auto",
    stream=True,
    messages=[{"role": "user", "content": "count 1 to 3, comma separated"}],
):
    print(chunk.choices[0].delta.content or "", end="", flush=True)
print()

# 4. failover trail
try:
    client.ask("hi", model="auto", exclude=list(client.available()))
except NoProviderAvailable as exc:
    print("excluded everything ->", str(exc)[:80])
