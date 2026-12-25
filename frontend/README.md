# Frontend requirements

- Node.js `^20.19.0 || >=22.12.0` and npm.
- Exact direct package versions are declared in `package.json`; `package-lock.json` locks the complete dependency tree.

From this directory, install the locked dependencies and run the app:

```powershell
npm ci
npm run dev
```

Create a production build with `npm run build`.
