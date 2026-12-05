# FASME frontend v3

Light, airy design based on a reference landing page. Office towers frame the product card.

The UI needs the FastAPI backend (see the root README).

```bash
npm install
npm run dev     # http://localhost:5173
```

Set `VITE_API_URL` in `.env` if the backend is not on `http://localhost:8000`. The backend only
accepts browser requests from `http://localhost:5173`.

Sign in with a backend user ID and password. Platform admins get the admin console (documents and
people); everyone else gets the assistant. The sign-in is kept in memory, so reloading the page
signs you out.
