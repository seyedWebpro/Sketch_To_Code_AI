# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 2.1.x   | :white_check_mark: |
| < 2.1   | :x:                |

## API Key & Secret Handling

- **Never commit `.env` files or real `GEMINI_API_KEY` values** to version control. Always use `.env.example` as a template.
- Uploaded sketches stored in `uploads/` are automatically pruned via an LRU cap (`cleanup_old_uploads(max_files=40)`) and excluded from git via `.gitignore`.
- Generated HTML previews run inside an isolated `<iframe>` sandbox in the studio UI.

## Reporting a Vulnerability

If you discover a security vulnerability (e.g., XSS in the code-cleaner pipeline, path traversal in upload handling, or unsafe deserialization):

1. **Do not** open a public GitHub issue with exploit details.
2. Use GitHub's **Private Vulnerability Reporting** ("Security" → "Advisories" → "Report a vulnerability") if enabled on the repository, or contact the maintainers directly.
3. Include a clear description, reproduction steps, and potential impact. We aim to acknowledge reports within 48 hours.
