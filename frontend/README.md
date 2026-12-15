# React + TypeScript + Vite

## Authentication API

Set `VITE_APP_BASE_URL` to the backend origin (without a trailing slash), or
leave it unset when requests are served from the same origin. Add the frontend
origin to the backend's `TRUSTED_ORIGINS`. Authentication requests include
cookies and fetch a CSRF token before each write; the backend's secure,
same-site cookies require a compatible HTTPS deployment.

Registration requires email verification. Login returns a challenge; submit it
with the emailed code using `verify2FA`, then dispatch `getCurrentUser` to load
the profile. Dispatch `getCurrentUser` on startup to restore an existing
session. Password reset and OAuth endpoints are not currently implemented by
the backend.

## Feature state

Projects, users, visitors, and chat each have a Redux slice, selectors, and
hooks under their feature's `state` folder. User and visitor management and
project writes require the permissions enforced by the backend. Visitor lists
are paginated. After a project or visitor mutation, `needsRefresh` indicates
that the displayed list should be fetched again; reload an open detail as well.
Project updates must include every editable field because the backend replaces
omitted fields with null.

Restore authentication with `getCurrentUser` before sending chat messages when
a session may already exist. Chat stores the current page's messages in memory;
guests continue their conversation using the server cookie, while signed-in
users send the conversation ID returned by the server. A failed chat request
can still have saved the user message on the server, so a retry may duplicate it.

This template provides a minimal setup to get React working in Vite with HMR and some Oxlint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the Oxlint configuration

If you are developing a production application, we recommend enabling type-aware lint rules by installing `tsrs` and editing `.oxlintrc.json`:

```json
{
  "$schema": "./node_modules/oxlint/configuration_schema.json",
  "plugins": ["react", "typescript", "oxc"],
  "options": {
    "typeAware": true
  },
  "rules": {
    "react/rules-of-hooks": "error",
    "react/only-export-components": ["warn", { "allowConstantExport": true }]
  }
}
```

See the [Oxlint rules documentation](https://oxc.rs/docs/guide/usage/linter/rules) for the full list of rules and categories.
