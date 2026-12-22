# Model providers

Auralith is designed around a provider interface so users can choose a local model or configure an optional cloud service.

## Local inference

The first planned integration is Ollama. The actual model choice will be based on Windows compatibility, memory use, vision support where needed, latency, and measured task quality. Model recommendations will be documented only after testing on target hardware.

## Optional cloud providers

Cloud adapters may be added later. They must be opt-in, clearly identify which provider receives a request, and never imply that an account's consumer subscription includes API access.

## Provider contract

Adapters should expose capabilities and limitations explicitly, handle timeouts and errors, and avoid silently switching providers in a way that changes privacy expectations.
