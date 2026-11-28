import type { VercelRequest, VercelResponse } from "@vercel/node";
import { createClient } from "@upstash/redis";

const redis = createClient({
  url: process.env.UPSTASH_REDIS_REST_URL!,
  token: process.env.UPSTASH_REDIS_REST_TOKEN!,
});

const SERVERS_KEY = "mc:servers";
const VOTES_TOTAL_KEY = "mc:votes_total";

const DEFAULT_SERVERS = [
  { id: "srv_1", name: "Avalon Networks", players_online: 127, players_max: 500 },
  { id: "srv_2", name: "Cosmic Skyblock", players_online: 89, players_max: 300 },
  { id: "srv_3", name: "PixelMon Adventures", players_online: 234, players_max: 1000 },
];

export default async function handler(req: VercelRequest, res: VercelResponse) {
  try {
    const existing = await redis.get(SERVERS_KEY);
    if (!existing) {
      await redis.set(SERVERS_KEY, JSON.stringify(DEFAULT_SERVERS));
    }

    if (req.method === "GET") {
      const servers = JSON.parse(await redis.get(SERVERS_KEY) || "[]");
      const totalVotes = parseInt(await redis.get(VOTES_TOTAL_KEY) || "0", 10);

      return res.status(200).json({
        total_servers: servers.length,
        total_players: servers.reduce((sum: number, s: any) => sum + s.players_online, 0),
        total_votes: totalVotes,
        servers: servers.map((s: any) => ({
          id: s.id,
          name: s.name,
          players_online: s.players_online,
          players_max: s.players_max,
        })),
      });
    }

    return res.status(405).json({ error: "Method not allowed" });
  } catch (e) {
    console.error("Stats API error:", e);
    return res.status(500).json({ error: "Internal server error" });
  }
}
