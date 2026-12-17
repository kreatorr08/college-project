import { request } from "./api.js";

const find = id => document.getElementById(id);
const auth = find("auth");
const messages = find("messages");
const input = find("message");
let token, path;

function showChat(active) {
  auth.hidden = active;
  find("chat").hidden = find("logout").hidden = !active;
}

async function run(action) {
  const controls = document.querySelectorAll("input, button");
  controls.forEach(control => control.disabled = true);
  find("error").textContent = "";
  try {
    await action();
  } catch (error) {
    if (token && error.status === 401) {
      showChat(false);
      input.value = "";
      token = null;
      error.message = "Войдите заново";
    }
    find("error").textContent = error.status ? error.message : "Не удалось открыть чат или выполнить запрос";
  } finally {
    find("typing").hidden = true;
    controls.forEach(control => control.disabled = false);
    if (auth.hidden) input.focus();
  }
}

function append({ role, content }) {
  const line = document.createElement("p");
  line.className = role;
  line.textContent = content;
  messages.append(line);
  messages.scrollTop = messages.scrollHeight;
  return line;
}

auth.onsubmit = event => {
  event.preventDefault();
  const data = new FormData(auth);
  run(async () => {
    if (event.submitter?.value === "register") {
      await request("/auth/register", "POST", Object.fromEntries(data));
    }
    const login = await request("/auth/login", "POST", new URLSearchParams(data));
    token = login.access_token;
    const key = "hygge:" + data.get("username");
    const sessions = "/chat/sessions";
    let id = localStorage.getItem(key);
    let history = [];
    if (id) {
      try {
        history = await request(sessions + "/" + id + "/messages", "GET", null, token);
      } catch (error) {
        if (error.status !== 404) throw error;
        id = null;
      }
    }
    if (!id) {
      id = (await request(sessions, "POST", null, token)).id;
      localStorage.setItem(key, id);
    }
    path = sessions + "/" + id + "/messages";
    auth.reset();
    showChat(true);
    messages.replaceChildren();
    history.forEach(append);
  });
};

find("compose").onsubmit = event => {
  event.preventDefault();
  const content = input.value.trim();
  if (!content || input.disabled) return;
  run(async () => {
    const line = append({ role: "user", content });
    input.value = "";
    find("typing").hidden = false;
    try {
      const [result] = await Promise.all([
        request(path, "POST", { content }, token),
        new Promise(resolve => setTimeout(resolve, 700))
      ]);
      append(result.bot_message);
    } catch (error) {
      line.remove();
      input.value = content;
      throw error;
    }
  });
};

find("clear").onclick = () => run(async () => {
  await request(path, "DELETE", null, token);
  messages.replaceChildren();
});

find("logout").onclick = () => location.reload();
