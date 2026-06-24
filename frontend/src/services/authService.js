const USERS_KEY = "samwaad_users";
const CURRENT_USER_KEY = "samwaad_current_user";

export function getUsers() {
  const users = localStorage.getItem(USERS_KEY);
  return users ? JSON.parse(users) : [];
}

export function signupUser({ name, email, password }) {
  const users = getUsers();

  const userExists = users.find(
    (user) => user.email.toLowerCase() === email.toLowerCase()
  );

  if (userExists) {
    return {
      success: false,
      message: "User already exists. Please sign in."
    };
  }

  const newUser = {
    id: Date.now(),
    name,
    email,
    password
  };

  const updatedUsers = [...users, newUser];

  localStorage.setItem(USERS_KEY, JSON.stringify(updatedUsers));
  localStorage.setItem(CURRENT_USER_KEY, JSON.stringify(newUser));

  return {
    success: true,
    user: newUser
  };
}

export function loginUser({ email, password }) {
  const users = getUsers();

  const user = users.find(
    (user) =>
      user.email.toLowerCase() === email.toLowerCase() &&
      user.password === password
  );

  if (!user) {
    return {
      success: false,
      message: "Invalid email or password."
    };
  }

  localStorage.setItem(CURRENT_USER_KEY, JSON.stringify(user));

  return {
    success: true,
    user
  };
}

export function getCurrentUser() {
  const user = localStorage.getItem(CURRENT_USER_KEY);
  return user ? JSON.parse(user) : null;
}

export function logoutUser() {
  localStorage.removeItem(CURRENT_USER_KEY);
}

export function isAuthenticated() {
  return !!getCurrentUser();
}