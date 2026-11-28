import type { VercelRequest, VercelResponse } from "@vercel/node";
import { createClient } from "@upstash/redis";

const redis = createClient({
  url: process.env.UPSTASH_REDIS_REST_URL!,
  token: process.env.UPSTASH_REDIS_REST_TOKEN!,
});

const VOTE_COOLDOWN_KEY = "mc:vote_cooldown:";
const VOTE_SITES_KEY = "mc:vote_sites";

export default async function handler(req: VercelRequest, res: VercelResponse) {
  const { siteId } = req.query;
  const { username } = req.body;

  if (!siteId || typeof siteId !== "string") {
    return res.status(400).json({ error: "Missing siteId" });
  }
  if (!username || typeof username !== "string") {
    return res.status(400).json({ error: "Missing username" });
  }

  try {
    const sites = JSON.parse(await redis.get(VOTE_SITES_KEY) || "[]");
    const site = sites.find((s: any) => s.id === siteId);
    if (!site) {
      return res.status(404).json({ error: "Vote site not found" });
    }

    // Check cooldown (24 hours)
    const cooldownKey = `${VOTE_COOLDOWN_KEY}${siteId}:${username}`;
    const lastVote = await redis.get(cooldownKey);
    if (lastVote) {
      const nextVote = new Date(parseInt(lastVote) + 24 * 60 * 60 * 1000);
      return res.status(429).json({ 
        error: "Already voted today", 
        next_vote_at: nextVote.toISOString() 
      });
    }

    // Record vote
    await redis.set(cooldownKey, Date.now().toString(), { ex: 24 * 60 * 60 });

    return res.status(200).json({
      success: true,
      message: "Vote recorded! Claim your reward in-game.",
      reward_claimed: false,
      next_vote_at: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
    });
  } catch (e) {
    console.error("Vote API error:", e);
    return res.status(500).json({ error: "Internal server error" });
  }
}
