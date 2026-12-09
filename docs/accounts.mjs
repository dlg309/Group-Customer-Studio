export const VOLUNTEER = "volunteer@harbor.example";
export const COORDINATOR = "coordinator@harbor.example";

export const DEMO_ACCOUNTS = [
  { email: VOLUNTEER, name: "Demo volunteer", role: "customer", password: "HarborVolunteer26!" },
  { email: COORDINATOR, name: "Demo coordinator", role: "admin", password: "HarborCoordinator26!" },
];

const normalize = (email) => email.trim().toLowerCase();

export function demoAccount(demo, email) {
  return DEMO_ACCOUNTS.find((account) => account.email === email)
    ?? demo.accounts.find((account) => account.email === email);
}

async function passwordDigest(password, salt) {
  const bytes = new TextEncoder().encode(salt + ":" + password);
  const digest = await globalThis.crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), (value) => value.toString(16).padStart(2, "0")).join("");
}

export async function volunteerRegistration(nameInput, emailInput, password) {
  const name = nameInput.trim();
  const email = normalize(emailInput);
  if (!name || name.length > 40) throw new Error("Enter a fictional name of 1 to 40 characters.");
  if (email.length > 100 || !/^[a-z0-9][a-z0-9._+-]*@[a-z0-9-]+(?:\.[a-z0-9-]+)*\.example$/.test(email)) {
    throw new Error("Use a fictional email ending in .example.");
  }
  if (password.length < 8 || password.length > 64) throw new Error("Use a fictional password of 8 to 64 characters.");
  const salt = globalThis.crypto.randomUUID();
  return { email, name, role: "customer", salt, digest: await passwordDigest(password, salt) };
}

export function addVolunteer(demo, account) {
  if (demoAccount(demo, account.email)) throw new Error("That email already has a demo account.");
  return { ...demo, accounts: [...demo.accounts, account] };
}

export async function authenticate(demo, emailInput, password) {
  const account = demoAccount(demo, normalize(emailInput));
  const valid = account && (account.salt
    ? account.digest === await passwordDigest(password, account.salt)
    : password === account.password);
  if (!valid) throw new Error("The demo email or password is incorrect.");
  return account;
}

export function ownRequests(demo, email) {
  return demo.requests.filter((request) => request.owner === email);
}
