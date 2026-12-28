# Model providers

Auralith is provider-independent by design. Users choose local models or configure cloud providers, and may assign different models to different workspaces and task profiles. No provider or model is mandatory.

## Provider categories

- **Local inference:** the first planned integration is Ollama. Other local runtimes may be added through adapters.
- **Official cloud APIs:** provider-specific adapters for services supported by Auralith.
- **Compatible endpoints:** OpenAI-compatible or other documented API formats where the endpoint's compatibility is verified.
- **Community adapters:** additional providers may be contributed and reviewed.

Auralith will maintain a provider integration list, not claim that every model from every company is automatically compatible. Provider names, model IDs, API features, and pricing can change. Availability must be checked against current provider documentation and the user's account.

## User choice and task profiles

Users should be able to configure separate model profiles for:
- Everyday assistant chat.
- CyberLab.
- Coding and technical work.
- Research and background tasks.
- Vision or other specialized tasks where supported.

Users choose the provider and model for each profile. The router must respect these choices. It must not silently fail over to a different provider or transmit content to a cloud service without clear authorization.

## Capability detection

Adapters should report capabilities and limitations, including text generation, vision, tool calling, structured output, streaming, context limits, and supported request formats. Auralith must not assume a model can perform a task merely because it is listed or marketed for that purpose. Unsupported features should be disabled or explained clearly.

## Bring your own key (BYOK)

For cloud APIs, users create their own provider account and supply their own API key. Auralith does not sell API access or bundle provider usage into a paid Auralith plan.

- Users pay providers directly under the provider's own terms.
- Auralith does not collect or process API payments, payment cards, subscriptions, credits, invoices, or refunds.
- Where practical, the UI may link to official provider account, API-key, pricing, and billing pages.
- Auralith may show provider-returned usage or clearly labeled estimates, but does not guarantee charges or replace the provider's billing dashboard.
- A ChatGPT or other consumer subscription must never be represented as automatically including API access.

## Credential handling

Use the operating-system credential store where available. Never commit API keys, include them in diagnostic logs, or expose them in crash reports. Provide controls to test a connection, revoke/remove a saved key, and disconnect a provider. Explain which provider receives each request.

## Local-first privacy

Local inference should be the default option where practical. Before sending content to a cloud provider, identify the selected provider and make the data flow clear. No silent cloud fallback is permitted.

## First integration

Ollama is the first planned provider integration. Initial work should implement a small provider interface and a tested connection path without requiring a model download for unit tests. Model selection and hardware recommendations must be based on measured compatibility and task quality, not assumptions.
