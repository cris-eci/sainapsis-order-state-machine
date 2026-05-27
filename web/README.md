# Frontend

Next.js UI for the order state machine assessment. It connects to the FastAPI
backend and provides:

- Create order form.
- Order lookup by id.
- Current state viewer.
- Available transition selector.
- Live state machine diagram with current-state highlighting.

## Run Locally

```bash
cp .env.local.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`.

## Environment

Set the backend base URL in `.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

For the deployed backend:

```bash
NEXT_PUBLIC_API_URL=https://tpbd5wqy1b.execute-api.us-east-1.amazonaws.com
```

## Evidence

The demo video shows the full interaction flow. Static frontend evidence is
kept in `../docs/04-FRONTEND.md` and focuses on the main screens only: home,
create order, order detail, live state machine diagram, and mobile views.

## Quality Gates

```bash
npm run lint
npm run test
npm run build
```
