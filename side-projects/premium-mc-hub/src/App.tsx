import { useEffect, useState } from "react";
import { ServerList } from "./components/ServerList";
import { VotePanel } from "./components/VotePanel";
import { api, isAuthenticated, getAuthToken } from "./lib/api";
import type { StatsResponse } from "./types/api";
import "./App.css";

function App() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [user, setUser] = useState<{ username: string } | null>(null);
  const [showLogin, setShowLogin] = useState(false);

  useEffect(() => {
    loadStats();
    checkAuth();
  }, []);

  const loadStats = async () => {
    try {
      const data = await api.getStats();
      setStats(data);
    } catch {
      // ignore
    }
  };

  const checkAuth = async () => {
    if (isAuthenticated()) {
      try {
        const me = await api.me();
        setUser(me);
      } catch {
        // token invalid
      }
    }
  };

  const handleLogin = async (username: string, password: string) => {
    try {
      const res = await api.login({ username, password });
      api.setAuthToken(res.token);
      setUser(res.user);
      setShowLogin(false);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Login failed");
    }
  };

  const handleRegister = async (username: string, email: string, password: string) => {
    try {
      const res = await api.register({ username, email, password });
      api.setAuthToken(res.token);
      setUser(res.user);
      setShowLogin(false);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Registration failed");
    }
  };

  const handleLogout = async () => {
    await api.logout();
    api.clearAuthToken();
    setUser(null);
  };

  return (
    <div className="app">
      <header>
        <h1>Premium MC Hub</h1>
        <nav>
          {user ? (
            <>
              <span>Welcome, {user.username}</span>
              <button onClick={handleLogout}>Logout</button>
            </>
          ) : (
            <button onClick={() => setShowLogin(true)}>Login / Register</button>
          )}
        </nav>
      </header>

      <main>
        {stats && (
          <section className="stats">
            <div className="stat">
              <span className="value">{stats.total_servers}</span>
              <span className="label">Servers</span>
            </div>
            <div className="stat">
              <span className="value">{stats.total_players}</span>
              <span className="label">Players Online</span>
            </div>
            <div className="stat">
              <span className="value">{stats.total_votes}</span>
              <span className="label">Total Votes</span>
            </div>
          </section>
        )}

        <ServerList />

        {user && <VotePanel username={user.username} />}
      </main>

      {showLogin && (
        <div className="modal-overlay" onClick={() => setShowLogin(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>{user ? "Login" : "Register"}</h2>
            {!user ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const fd = new FormData(e.currentTarget);
                  handleRegister(
                    fd.get("username") as string,
                    fd.get("email") as string,
                    fd.get("password") as string
                  );
                }}
              >
                <input name="username" placeholder="Username" required />
                <input name="email" type="email" placeholder="Email" required />
                <input name="password" type="password" placeholder="Password" required />
                <button type="submit">Register</button>
              </form>
            ) : (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const fd = new FormData(e.currentTarget);
                  handleLogin(fd.get("username") as string, fd.get("password") as string);
                }}
              >
                <input name="username" placeholder="Username" required />
                <input name="password" type="password" placeholder="Password" required />
                <button type="submit">Login</button>
              </form>
            )}
            <button onClick={() => setShowLogin(false)}>Cancel</button>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
