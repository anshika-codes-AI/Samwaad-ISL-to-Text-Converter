const STORAGE_KEY = "samwaad_sessions";

export function getSessions() {
  const sessions = localStorage.getItem(STORAGE_KEY);
  return sessions ? JSON.parse(sessions) : [];
}

export function saveSession(session) {
  const sessions = getSessions();

  const newSession = {
    id: Date.now(),
    ...session
  };

  const updatedSessions = [newSession, ...sessions];

  localStorage.setItem(STORAGE_KEY, JSON.stringify(updatedSessions));

  return newSession;
}

export function deleteSession(id) {
  const sessions = getSessions();

  const updatedSessions = sessions.filter(
    (session) => session.id !== id
  );

  localStorage.setItem(STORAGE_KEY, JSON.stringify(updatedSessions));
}

export function clearSessions() {
  localStorage.removeItem(STORAGE_KEY);
}