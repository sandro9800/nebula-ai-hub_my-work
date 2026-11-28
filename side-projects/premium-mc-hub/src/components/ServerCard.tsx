import { Server } from "../types/api";

interface ServerCardProps {
  server: Server;
  onVote?: (serverId: string) => void;
}

export function ServerCard({ server, onVote }: ServerCardProps) {
  const playerPercent =
    server.players_max > 0
      ? Math.round((server.players_online / server.players_max) * 100)
      : 0;

  return (
    <article className="server-card">
      <header>
        <h3>{server.name}</h3>
        {server.featured && <span className="badge featured">Featured</span>}
      </header>

      <p className="description">{server.description}</p>

      <div className="server-meta">
        <span className="ip">{server.ip}:{server.port}</span>
        <span className="version">v{server.version}</span>
      </div>

      <div className="players">
        <div className="player-bar">
          <div
            className="player-fill"
            style={{ width: `${playerPercent}%` }}
          />
        </div>
        <span className="player-count">
          {server.players_online} / {server.players_max}
        </span>
      </div>

      <div className="motd">{server.motd}</div>

      <footer>
        <div className="tags">
          {server.tags.map((tag) => (
            <span key={tag} className="tag">
              {tag}
            </span>
          ))}
        </div>
        {onVote && (
          <button
            className="btn-vote"
            onClick={() => onVote(server.id)}
            disabled={server.players_online >= server.players_max}
          >
            Vote
          </button>
        )}
      </footer>
    </article>
  );
}
