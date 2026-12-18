# Contributing to AdFlight

We welcome issues, feature proposals, custom Apify Actor adapters, AI provider plugins, and UI enhancements!

## Development Workflow

1. Fork the repository and create a feature branch (`git checkout -b feat/apify-video-parser`).
2. Run the FastAPI test suite:
   ```bash
   cd backend && pytest -v
   ```
3. If you add or modify any API endpoint or schema, regenerate the committed OpenAPI spec:
   ```bash
   cd backend && python scripts/export_openapi.py
   ```
4. Verify the Next.js production build:
   ```bash
   cd frontend && npm run build
   ```
5. Open a Pull Request describing your changes and testing steps.
