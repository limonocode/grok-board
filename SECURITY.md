# Security

- Never commit API keys, Wi-Fi credentials, NVS partitions, flash dumps or server addresses. Configuration lives in environment variables on the server.
- CI runs gitleaks over the full git history on every push.
- Report vulnerabilities privately via GitHub security advisories.
