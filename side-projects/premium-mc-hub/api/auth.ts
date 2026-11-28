import type { VercelRequest, VercelResponse } from "@vercel/node";
import { createClient } from "@upstash/redis";
import { hash, verify } from "@node-rs/argon2";

const redis = createClient({
  url: process.env.UPSTASH_REDIS_REST_URL!,
  token: process.env.UPSTASH_REDIS_REST_TOKEN!,
});

const USERS_KEY = "mc:users:";
const SESSIONS_KEY = "mc:sessions:";
const SESSION_TTL = 60 * 60 * 24 * 7; // 7 days

function generateToken(): string {
  return crypto.randomUUID().replace(/-/g, "") + crypto.randomUUID().replace(/-/g, "");
}

function getSessionToken(req: VercelRequest): string | null {
  const auth = req.headers.authorization;
  if (auth?.startsWith("Bearer ")) return auth.slice(7);
  return req.cookies?.auth_token || null;
}

export default async function handler(req: VercelRequest, res: VercelResponse) {
  const { method } = req;
  const path = req.url?.split("/").pop() || "";

  try {
    if (method === "POST" && path === "login") {
      const { username, password } = req.body;
      if (!username || !password) {
        return res.status(400).json({ error: "Username and password required" });
      }

      const userData = await redis.get(`${USERS_KEY}${username.toLowerCase()}`);
      if (!userData) {
        // Timing-safe delay
        await verify("$argon2id$v=19$m=19456,t=2,p=1$dummy$salt", "dummy");
        return res.status(401).json({ error: "Invalid credentials" });
      }

      const user = JSON.parse(userData);
      const valid = await verify(user.password_hash, password);
      if (!valid) {
        return res.status(401).json({ error: "Invalid credentials" });
      }

      const token = generateToken();
      await redis.set(`${SESSIONS_KEY}${token}`, JSON.stringify({ userId: user.id, username }), { ex: SESSION_TTL });

      return res.status(200).json({
        user: { id: user.id, username: user.username, email: user.email },
        token,
      });
    }

    if (method === "POST" && path === "register") {
      const { username, email, password } = req.body;
      if (!username || !email || !password) {
        return res.status(400).json({ error: "Username, email, and password required" });
      }
      if (password.length < 8) {
        return res.status(400).json({ error: "Password must be at least 8 characters" });
      }

      const existing = await redis.get(`${USERS_KEY}${username.toLowerCase()}`);
      if (existing) {
        return res.status(409).json({ error: "Username already exists" });
      }

      const passwordHash = await hash(password, { memoryCost: 19456, timeCost: 2, parallelism: 1 });
      const user = {
        id: crypto.randomUUID(),
        username,
        email: email.toLowerCase(),
        password_hash: passwordHash,
        created_at: new Date().toISOString(),
      };

      await redis.set(`${USERS_KEY}${username.toLowerCase()}`, JSON.stringify(user));

      const token = generateToken();
      await redis.set(`${SESSIONS_KEY}${token}`, JSON.stringify({ userId: user.id, username }), { ex: SESSION_TTL });

      return res.status(201).json({
        user: { id: user.id, username: user.username, email: user.email },
        token,
      });
    }

    if (method === "GET" && path === "me") {
      const token = getSessionToken(req);
      if (!token) {
        return res.status(401).json({ error: "Not authenticated" });
      }

      const session = await redis.get(`${SESSIONS_KEY}${token}`);
      if (!session) {
        return res.status(401).json({ error: "Session expired" });
      }

      const { username } = JSON.parse(session);
      const userData = await redis.get(`${USERS_KEY}${username.toLowerCase()}`);
      if (!userData) {
        return res.status(401).json({ error: "User not found" });
      }

      const user = JSON.parse(userData);
      return res.status(200).json({ id: user.id, username: user.username, email: user.email });
    }

    if (method === "POST" && path === "logout") {
      const token = getSessionToken(req);
      if (token) {
        await redis.del(`${SESSIONS_KEY}${token}`);
      }
      return res.status(200).json({ ok: true });
    }

    return res.status(405).json({ error: "Method not allowed" });
  } catch (e) {
    console.error("Auth API error:", e);
    return res.status(500).json({ error: "Internal server error" });
  }
}
