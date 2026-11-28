# Swagger UI files

This folder contains the local copy of Swagger UI used by the API documentation. Keeping it here lets the docs work offline.

Version: `swagger-ui-dist` 5.34.1, released 2026-10-30. It is licensed under Apache-2.0; see `LICENSE` and `NOTICE`.

Only the two files below are used by the app. Their SHA-256 checksums are listed so an update can be verified.

| File | SHA-256 |
|---|---|
| swagger-ui-bundle.js | 36eeb4d5640b9c036b1d0f854499af1cceebbdb260b790a03a18be5e8488fbf5 |
| swagger-ui.css | c3cfe8248c4b0b89673600fb829924eafbac6de4bc4b2b06f5f5243483074d0a |

## Updating Swagger UI

Run `npm pack swagger-ui-dist@<version>`, copy the UI files, `LICENSE` and `NOTICE` into this folder, then update this note and the checksums.
