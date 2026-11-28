/** API types for Premium MC Hub. */

export interface Server {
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

export interface VoteSite {
  id: string;
  name: string;
  url: string;
  reward: string;
  icon_url?: string;
}

export interface VoteResponse {
  success: boolean;
  message: string;
  reward_claimed?: boolean;
  next_vote_at?: string;
}

export interface StatsResponse {
  total_servers: number;
  total_players: number;
  total_votes: number;
  servers: Array<{
    id: string;
    name: string;
    players_online: number;
    players_max: number;
  }>;
}

export interface AuthResponse {
  user: {
    id: string;
    username: string;
    email: string;
  };
  token: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
}

export interface ApiError {
  error: string;
  code?: string;
}
