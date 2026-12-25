"use client";

import { useSyncExternalStore } from "react";
import type { Birth, Place, Turn } from "./api";

/**
 * Conversations, one chart, and the choices about them. They live in this page, and go when it is closed.
 * Each is written to this device only after the person asks for that, and none is ever kept on the server.
 */
export type Profile = { birth: Birth; place: Place };
export type Message = { id: string; question: string; turn: Turn; helpful?: boolean };
export type Chat = { id: string; title: string; at: number; messages: Message[] };
type State = {
  chats: Chat[]; // newest first
  open: string | null;
  profile: Profile | null;
  keepChats: boolean;
  keepProfile: boolean;
  /** General questions may be sent to Google. */
  ai: boolean;
};

const EMPTY: State = { chats: [], open: null, profile: null, keepChats: false, keepProfile: false, ai: false };
const KEYS = { chats: "medhodya.chats.1", profile: "medhodya.profile.1", ai: "medhodya.ai.1" };
const MOST_CHATS = 50;

let state = EMPTY;
let loaded = false;
const listeners = new Set<() => void>();

function stored<T>(key: string): T | null {
  try {
    return JSON.parse(localStorage.getItem(key) ?? "null") as T | null;
  } catch {
    return null; // storage is blocked, or what it holds is not ours
  }
}

function read(): State {
  const chats = stored<Chat[]>(KEYS.chats);
  const profile = stored<Profile>(KEYS.profile);
  return {
    ...state,
    chats: Array.isArray(chats) ? chats : state.chats,
    profile: profile?.birth ? profile : state.profile,
    keepChats: Array.isArray(chats),
    keepProfile: !!profile?.birth,
    ai: stored<{ agreed: string }>(KEYS.ai) !== null,
  };
}

function write(key: string, value: unknown) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}

function set(change: Partial<State>) {
  state = { ...state, ...change };
  if ("chats" in change || "keepChats" in change) {
    // When the device is full, the oldest conversations go first.
    let kept = state.chats.filter((c) => c.messages.length > 0).slice(0, MOST_CHATS);
    if (!state.keepChats) write(KEYS.chats, null);
    else while (!write(KEYS.chats, kept) && kept.length > 1) kept = kept.slice(0, -1);
  }
  if ("profile" in change || "keepProfile" in change) write(KEYS.profile, state.keepProfile ? state.profile : null);
  if ("ai" in change) write(KEYS.ai, state.ai ? { agreed: new Date().toISOString() } : null);
  for (const tell of listeners) tell();
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  const other = (event: StorageEvent) => {
    if (event.key !== null && !Object.values(KEYS).includes(event.key)) return;
    // Deleted in another tab: it must not come back from this one.
    const cleared = event.newValue === null;
    if (cleared && (event.key === KEYS.chats || event.key === null)) state = { ...state, chats: [], open: null };
    if (cleared && (event.key === KEYS.profile || event.key === null)) state = { ...state, profile: null };
    state = read();
    for (const tell of listeners) tell();
  };
  window.addEventListener("storage", other);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", other);
  };
}

function snapshot() {
  if (!loaded) {
    loaded = true;
    state = read();
  }
  return state;
}

export const useDevice = () => useSyncExternalStore(subscribe, snapshot, () => EMPTY);

const change = (id: string, how: (chat: Chat) => Chat) => set({ chats: state.chats.map((c) => (c.id === id ? how(c) : c)) });

export const device = {
  start: () => set({ open: null }),
  openChat: (id: string) => set({ open: id }),
  /** Adds to a conversation, or begins one. `instead` is a message that this one answers better. Returns its id. */
  add(chat: string | null, question: string, turn: Turn, instead?: string): string {
    const message: Message = { id: crypto.randomUUID(), question, turn };
    const old = state.chats.find((c) => c.id === chat);
    const next = old
      ? { ...old, at: Date.now(), messages: [...old.messages.filter((m) => m.id !== instead), message] }
      : { id: crypto.randomUUID(), title: question, at: Date.now(), messages: [message] };
    set({ chats: [next, ...state.chats.filter((c) => c.id !== next.id)], open: state.open === chat ? next.id : state.open });
    return next.id;
  },
  rename: (id: string, title: string) => change(id, (c) => ({ ...c, title })),
  clear: (id: string) => change(id, (c) => ({ ...c, messages: [] })),
  remove: (id: string) => set({ chats: state.chats.filter((c) => c.id !== id), open: state.open === id ? null : state.open }),
  removeAll: () => set({ chats: [], open: null }),
  rate: (chat: string, message: string, helpful: boolean) =>
    change(chat, (c) => ({ ...c, messages: c.messages.map((m) => (m.id === message ? { ...m, helpful } : m)) })),
  keepChats: (keepChats: boolean) => set({ keepChats }),
  connect: (profile: Profile, keepProfile: boolean) => set({ profile, keepProfile }),
  disconnect: () => set({ profile: null, keepProfile: false }),
  allowAi: (ai: boolean) => set({ ai }),
};
