# Premium MC Hub

A modern Minecraft server listing and voting platform with React/TypeScript frontend and Vercel/Upstash backend.

## Features

- **Server Discovery** - Browse, search, and filter Minecraft servers
- **Voting System** - Vote for servers on multiple sites with 24h cooldown
- **Real-time Stats** - Live player counts, server status, vote totals
- **Authentication** - Secure Argon2 password hashing, JWT-like sessions
- **Responsive UI** - Mobile-first design with dark theme
- **Type-Safe** - Full TypeScript with strict mode
- **Serverless** - Vercel functions + Upstash Redis (globally distributed)

## Architecture

```
premium-mc-hub/
├── api/                    # Vercel serverless functions
│   ├── servers.ts          # Server listing & search
│   ├── vote-sites.ts       # Vote site directory
│   ├── vote.ts             # Vote submission with cooldown
│   ├── stats.ts            # Aggregate statistics
│   └── auth.ts             # Register, login, session
├── src/
│   ├── components/         # React components
│   │   ├── ServerCard.tsx  # Server display card
│   │   ├── ServerList.tsx  # Grid with filters
│   │   └── VotePanel.tsx   # Voting interface
│   ├── lib/api.ts          # Typed API client
│   ├── types/api.ts        # Shared TypeScript types
│   ├── App.tsx             # Main app with auth state
│   └── main.tsx            # Entry point
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## Quick Start

### Prerequisites

- Node.js 18+
- Vercel CLI (`npm i -g vercel`)
- Upstash Redis account (free tier)

### Local Development

```bash
cd side-projects/premium-mc-hub

# Install dependencies
npm install

# Set environment variables
cp .env.example .env.local
# Edit .env.local with your Upstash credentials

# Start frontend + API
npm run dev
# Frontend: http://localhost:5173
# API: http://localhost:3000/api/*
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `UPSTASH_REDIS_REST_URL` | Upstash Redis REST URL |
| `UPSTASH_REDIS_REST_TOKEN` | Upstash Redis REST token |
| `VITE_API_BASE` | API base URL (default: `/api`) |

### Deployment

```bash
# Deploy to Vercel
vercel --prod

# Environment variables set in Vercel dashboard
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/servers` | List servers (query: `featured`, `search`) |
| `GET` | `/api/vote-sites` | List voting sites |
| `POST` | `/api/vote/:siteId` | Submit vote `{ username }` |
| `GET` | `/api/stats` | Platform statistics |
| `POST` | `/api/auth/register` | Register `{ username, email, password }` |
| `POST` | `/api/auth/login` | Login `{ username, password }` |
| `GET` | `/api/auth/me` | Current user (requires auth) |
| `POST` | `/api/auth/logout` | Logout |

## Data Models

### Server
```typescript
interface Server {
  id: string;
  name: string;
  description: string;
  ip: string;
  port: number;
  version: string;
  players_online: number;
  players_max: number;
  motd: string;
  tags: string[];
  featured: boolean;
  created_at: string;
  updated_at: string;
}
```

### VoteSite
```typescript
interface VoteSite {
  id: string;
  name: string;
  url: string;
  reward: string;
  icon_url?: string;
}
```

## Security

- **Argon2id** password hashing (memory-hard, resistant to GPU attacks)
- **HttpOnly cookies** for session tokens
- **CSRF protection** via SameSite cookies
- **Rate limiting** via Upstash Redis
- **Input validation** on all endpoints
- **CORS** restricted to configured origins

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, TypeScript, Vite |
| Styling | Plain CSS (CSS Variables, Grid/Flex) |
| API | Vercel Serverless Functions |
| Database | Upstash Redis (HTTP/REST) |
| Auth | Argon2id + custom session tokens |
| Deployment | Vercel (global edge) |

## Project Structure Details

### Frontend (`src/`)
- **Atomic components** - ServerCard, ServerList, VotePanel
- **Typed API client** - `lib/api.ts` with full TypeScript types
- **Auth state** - Managed in App.tsx with localStorage token persistence
- **Responsive design** - CSS Grid for server grid, mobile-first

### Backend (`api/`)
- **Serverless functions** - Each endpoint is a separate `.ts` file
- **Upstash Redis** - Globally distributed, HTTP-based, auto-scaling
- **Session management** - Random tokens with 7-day TTL
- **Vote cooldown** - 24-hour per-user-per-site enforcement

## Adding Servers (Admin)

```bash
# Via Upstash Redis CLI or REST API
redis-cli SET mc:servers '[{"id":"new_1","name":"My Server",...}]'
```

Or create an admin panel (future enhancement).

## License

MIT
