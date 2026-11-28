import { useEffect, useState } from "react";
import { Server } from "../types/api";
import { api } from "../lib/api";
import { ServerCard } from "./ServerCard";

export function ServerList() {
  const [servers, setServers] = useState<Server[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [featuredOnly, setFeaturedOnly] = useState(false);

  const loadServers = async () => {
    try {
      setLoading(true);
      const data = await api.getServers({
        featured: featuredOnly || undefined,
        search: search || undefined,
      });
      setServers(data);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load servers");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadServers();
  }, [featuredOnly, search]);

  const handleVote = async (serverId: string) => {
    // Simple vote flow - would need auth in real app
    alert("Voting requires login. Implement auth flow.");
  };

  if (loading) return <div className="loading">Loading servers...</div>;
  if (error) return <div className="error">Error: {error}</div>;

  return (
    <div className="server-list">
      <div className="filters">
        <input
          type="search"
          placeholder="Search servers..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <label>
          <input
            type="checkbox"
            checked={featuredOnly}
            onChange={(e) => setFeaturedOnly(e.target.checked)}
          />
          Featured only
        </label>
      </div>

      {servers.length === 0 ? (
        <p className="empty">No servers found</p>
      ) : (
        <div className="grid">
          {servers.map((server) => (
            <ServerCard key={server.id} server={server} onVote={handleVote} />
          ))}
        </div>
      )}
    </div>
  );
}
