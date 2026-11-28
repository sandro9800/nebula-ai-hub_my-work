import type { VercelRequest, VercelResponse } from "@vercel/node";
import { createClient } from "@upstash/redis";

const redis = createClient({
  url: process.env.UPSTASH_REDIS_REST_URL!,
  token: process.env.UPSTASH_REDIS_REST_TOKEN!,
});

const SERVERS_KEY = "mc:servers";
const VOTE_SITES_KEY = "mc:vote_sites";

const DEFAULT_SERVERS = [
  {
    id: "srv_1",
    name: "Avalon Networks",
    description: "Premium survival experience with custom plugins, economy, and active community.",
    ip: "play.avalon.net",
    port: 25565,
    version: "1.20.4",
    players_online: 127,
    players_max: 500,
    motd: "§6Welcome to §eAvalon §6Networks!",
    tags: ["Survival", "Economy", "PvE"],
    featured: true,
    created_at: "2024-01-15T10:00:00Z",
    updated_at: "2024-01-15T10:00:00Z",
  },
  {
    id: "srv_2",
    name: "Cosmic Skyblock",
    description: "Custom skyblock with unique islands, challenges, and seasonal rewards.",
    ip: "sky.cosmicmc.net",
    port: 25565,
    version: "1.20.4",
    players_online: 89,
    players_max: 300,
    motd: "§b§lCOSMIC §f§lSKYBLOCK",
    tags: ["Skyblock", "Custom", "Competitive"],
    featured: true,
    created_at: "2024-02-20T10:00:00Z",
    updated_at: "2024-02-20T10:00:00Z",
  },
  {
    id: "srv_3",
    name: "PixelMon Adventures",
    description: "Pokemon in Minecraft! Catch, train, and battle with 800+ Pokemon.",
    ip: "pixelmon.adventures.gg",
    port: 25565,
    version: "1.16.5",
    players_online: 234,
    players_max: 1000,
    motd: "§dGotta catch 'em all in Minecraft!",
    tags: ["Pixelmon", "Pokemon", "Adventure"],
    featured: false,
    created_at: "2024-03-10T10:00:00Z",
    updated_at: "2024-03-10T10:00:00Z",
  },
];

const DEFAULT_VOTE_SITES = [
  { id: "vs_1", name: "Minecraft-Server-List", url: "https://minecraft-server-list.com/server/avalon", reward: "$1000 in-game + 5 Vote Keys" },
  { id: "vs_2", name: "Planet Minecraft", url: "https://planetminecraft.com/server/avalon-networks", reward: "$500 in-game + 3 Vote Keys" },
  { id: "vs_3", name: "MinecraftServers.org", url: "https://minecraftservers.org/server/123456", reward: "$750 in-game + 4 Vote Keys" },
];

export default async function handler(req: VercelRequest, res: VercelResponse) {
  const { method, query } = req;
  const featured = query.featured === "true";
  const search = (query.search as string) || "";

  try {
    // Initialize data if needed
    const existing = await redis.get(SERVERS_KEY);
    if (!existing) {
      await redis.set(SERVERS_KEY, JSON.stringify(DEFAULT_SERVERS));
      await redis.set(VOTE_SITES_KEY, JSON.stringify(DEFAULT_VOTE_SITES));
    }

    if (method === "GET") {
      let servers = JSON.parse(await redis.get(SERVERS_KEY) || "[]");
      
      if (featured) {
        servers = servers.filter((s: any) => s.featured);
      }
      if (search) {
        const q = search.toLowerCase();
        servers = servers.filter((s: any) => 
          s.name.toLowerCase().includes(q) || 
          s.description.toLowerCase().includes(q) ||
          s.tags.some((t: string) => t.toLowerCase().includes(q))
        );
      }
      
      return res.status(200).json(servers);
    }

    return res.status(405).json({ error: "Method not allowed" });
  } catch (e) {
    console.error("Servers API error:", e);
    return res.status(500).json({ error: "Internal server error" });
  }
}
