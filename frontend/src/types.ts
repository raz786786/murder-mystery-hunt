export type UserRole = "admin" | "team";

export interface Track {
  id: string;
  name: string;
  description: string;
  color: string;
  is_active: boolean;
  clue_count?: number;
  team_count?: number;
}

export interface User {
  id: string;
  username: string;
  role: UserRole;
  team_name?: string;
  members?: string;
  track_id?: string | null;
  track_name?: string | null;
  game_unlocked?: boolean;
  total_points: number;
  is_eliminated: boolean;
  eliminated_at?: string | null;
}

export type MinigameType = "trivia" | "photo_match" | "pin_code";

export interface TriviaQuestion {
  id: string;
  question: string;
  options: string[];
  correct_index?: number;
}

export interface PhotoMatchItem {
  id: string;
  name: string;
  image_url: string;
  is_correct?: boolean;
}

export interface MinigameData {
  id: string;
  clue_id: string;
  type: MinigameType;
  title: string;
  instructions: string;
  config: {
    pass_score?: number;
    questions?: TriviaQuestion[];
    prompt?: string;
    required_count?: number;
    items?: PhotoMatchItem[];
    secret_pin?: string;
    hint?: string;
  };
}

export interface PhotoSubmission {
  id: string;
  team_id: string;
  clue_id: string;
  image_url: string;
  caption: string;
  status: "pending" | "approved" | "rejected";
  admin_note: string;
  submitted_at: string;
  reviewed_at?: string | null;
  team_name?: string;
  team_members?: string;
  clue_code_name?: string;
  clue_title?: string;
  clue_order_index?: number;
  clue_photo_prompt?: string;
  clue_location_hint?: string;
}

export type ClueStatus =
  | "locked"
  | "active"
  | "awaiting_photo"
  | "pending_review"
  | "rejected"
  | "completed";

export interface GateQuestion {
  id: string;
  kind: "text" | "photo";
  question: string;
  image_url?: string | null;
  options: string[];
}

export interface CaseClue {
  id: string;
  order_index: number;
  code_name: string;
  title: string;
  status: ClueStatus;
  briefing_text: string;
  revealed_clue_text: string | null;
  location_hint: string | null;
  faculty_contact_hint: string;
  gate_passed?: boolean;
  gate_locked_until?: string | null;
  gate_penalty_seconds?: number;
  gate_questions?: GateQuestion[];
  hint_1?: string | null;
  hint_2?: string | null;
  has_hint_1?: boolean;
  has_hint_2?: boolean;
  hint_1_in_sec?: number;
  hint_2_in_sec?: number;
  evidence_fragment?: string | null;
  requires_photo_proof: boolean;
  photo_prompt: string;
  base_points: number;
  min_points: number;
  decay_per_min: number;
  unlocked_at: string | null;
  minigame_solved_at: string | null;
  completed_at: string | null;
  points_awarded: number;
  minigame: MinigameData | null;
  latest_photo: PhotoSubmission | null;
}

export interface CaseboardResponse {
  event: {
    event_title: string;
    event_subtitle: string;
    is_active: boolean;
    final_bonus_points: number;
  };
  team: User & { track_color?: string };
  track?: Track | null;
  cases_locked?: boolean;
  clues: CaseClue[];
  collected_fragments?: string[];
  all_evidence_fragments?: Array<{ route: string; fragment: string }>;
  final_convergence_clue?: string | null;
  suspect_profiles?: Array<{ name: string; details: string }>;
  completed_count: number;
  total_clues: number;
  final_unlocked: boolean;
  has_solved_final: boolean;
  final_twist?: {
    headline: string;
    paragraphs: string[];
    mastermind: string;
    victory_phrase: string;
  } | null;
  accusations: Array<{
    id: string;
    suspect: string;
    weapon: string;
    location: string;
    secret_code: string;
    is_correct: boolean;
    points_awarded: number;
    submitted_at: string;
  }>;
}

export interface LeaderboardEntry {
  rank: number;
  team_id?: string;
  team_name: string;
  username?: string;
  members?: string;
  track_id?: string | null;
  track_name?: string | null;
  track_color?: string;
  total_points: number;
  completed_clues: number;
  total_clues: number;
  solved_final: boolean;
  is_eliminated: boolean;
  is_self?: boolean;
  last_scored_at?: string | null;
}

export interface EventSettings {
  id: number;
  event_title: string;
  event_subtitle: string;
  join_code: string;
  is_active: boolean;
  final_suspect: string;
  final_weapon: string;
  final_location: string;
  final_secret_code: string;
  final_bonus_points: number;
  gate_penalty_seconds?: number;
}

export interface SquadDirectoryEntry {
  rank: number;
  team_name: string;
  track_name?: string | null;
  track_color?: string;
  total_points: number;
  completed_clues: number;
  total_clues: number;
  solved_final: boolean;
  is_eliminated: boolean;
  member_count: number;
  is_self?: boolean;
  members?: string;
}
