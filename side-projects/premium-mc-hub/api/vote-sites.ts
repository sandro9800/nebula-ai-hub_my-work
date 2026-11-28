import type { VercelRequest, VercelResponse } from "@vercel/node";
import { createClient } from "@upstash/redis";

const redis = createClient({
  url: process.env.UPSTASH_REDIS_REST_URL!,
  token: process.env.UPSTASH_REDIS_REST_TOKEN!,
});

const VOTE_SITES_KEY = "mc:vote_sites";

const DEFAULT_VOTE_SITES = [
  { id: "vs_1", name: "Minecraft-Server-List", url: "https://minecraft-server-list.com/server/avalon", reward: "$1000 in-game + 5 Vote Keys" },
  { id: "vs_2", name: "Planet Minecraft", url: "https://planetminecraft.com/server/avalon-networks", reward: "$500 in-game + 3 Vote Keys" },
  { id: "vs_3", name: "MinecraftServers.org", url: "https://minecraftservers.org/server/123456", reward: "$750 in-game + 4 Vote Keys" },
];

export default async function handler(req: VercelRequest, res: VercelResponse) {
  try {
    const existing = await redis.get(VOTE_SITES_KEY);
    if (!existing) {
      await redis.set(VOTE_SITES_KEY, JSON.stringify(DEFAULT_VOTE_SITES));
    }

    if (req.method === "GET") {
      const sites = JSON.parse(await redis.get(VOTE_SITES_KEY) || "[]");
      return res.status(200).json(sites);
    }

    return res.status(405).json({ error: "Method not allowed" });
  } catch (e) {
    console.error("Vote sites API error:", e);
    return res.status(500).json({ error: "Internal server error" });
  }
}
