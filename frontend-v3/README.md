# FASME frontend v3

Light, airy design based on a reference landing page. Office towers frame the product card.

```bash
npm install
npm run dev
```

Demo data by default. Sign in with `admin@company.ae` (any email starting with "admin") for the admin console,
or any other email for the staff view. The rule is in `login()` in `src/api.js`; replace it with the backend login.

To use the FastAPI backend, copy `.env.example` to `.env` and set `VITE_API_URL` and `VITE_USER_ID`.
