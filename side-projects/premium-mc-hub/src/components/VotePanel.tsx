import { useState } from "react";
import type { VoteSite, VoteResponse } from "../types/api";
import { api } from "../lib/api";

interface VotePanelProps {
  username: string;
  onVoteSuccess?: (res: VoteResponse) => void;
}

export function VotePanel({ username, onVoteSuccess }: VotePanelProps) {
  const [sites, setSites] = useState<VoteSite[]>([]);
  const [loading, setLoading] = useState(true);
  const [voting, setVoting] = useState<string | null>(null);

  const loadSites = async () => {
    try {
      const data = await api.getVoteSites();
      setSites(data);
    } catch (e) {
      console.error("Failed to load vote sites", e);
    } finally {
      setLoading(false);
    }
  };

  const handleVote = async (site: VoteSite) => {
    setVoting(site.id);
    try {
      const res = await api.vote(site.id, username);
      if (res.success) {
        onVoteSuccess?.(res);
      }
      alert(res.message);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Vote failed");
    } finally {
      setVoting(null);
    }
  };

  if (loading) return <div className="vote-panel loading">Loading vote sites...</div>;

  return (
    <section className="vote-panel">
      <h2>Vote for Rewards</h2>
      <p>Support the server by voting on these sites:</p>
      <div className="vote-sites">
        {sites.map((site) => (
          <article key={site.id} className="vote-site">
            {site.icon_url && <img src={site.icon_url} alt={site.name} />}
            <div className="vote-info">
              <h4>{site.name}</h4>
              <p>Reward: {site.reward}</p>
            </div>
            <button
              className="btn-vote"
              onClick={() => handleVote(site)}
              disabled={voting === site.id}
            >
              {voting === site.id ? "Voting..." : "Vote Now"}
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}
