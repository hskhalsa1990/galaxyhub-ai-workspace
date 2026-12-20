// GalaxyHub dashboard. Talks to the backend (python_backend.py).
// Text is always inserted with textContent, never innerHTML, so model output cannot inject markup.
(function () {
  "use strict";

  var API = window.GALAXYHUB_API ||
    (location.protocol + "//" + (location.hostname || "127.0.0.1") + ":8000");

  var chatEl = document.getElementById("chat");
  var promptEl = document.getElementById("prompt");
  var providerEl = document.getElementById("provider");
  var statusEl = document.getElementById("status");
  var titleEl = document.getElementById("title");
  var chatView = document.getElementById("chat-view");
  var listView = document.getElementById("list-view");
  var listEl = document.getElementById("list");
  var searchForm = document.getElementById("search-form");
  var searchEl = document.getElementById("search");
  var noteForm = document.getElementById("note-form");
  var noteEl = document.getElementById("note");
  var history = [];
  var busy = false;

  function addMessage(role, text) {
    var div = document.createElement("div");
    div.className = "message " + role;
    div.textContent = text;
    chatEl.appendChild(div);
    chatEl.scrollTop = chatEl.scrollHeight;
    return div;
  }

  function getJSON(path) {
    return fetch(API + path).then(function (r) {
      if (!r.ok) { throw new Error("HTTP " + r.status); }
      return r.json();
    });
  }

  function checkBackend() {
    getJSON("/").then(function (d) {
      statusEl.textContent = "Backend: online (v" + d.version + ")";
      statusEl.className = "status ok";
    }).catch(function () {
      statusEl.textContent = "Backend: offline (start menu 17)";
      statusEl.className = "status bad";
    });
  }

  function send() {
    var text = promptEl.value.trim();
    if (!text || busy) { return; }
    busy = true;
    promptEl.value = "";
    addMessage("user", text);
    history.push({ role: "user", content: text });
    var waiting = addMessage("ai", "…");
    fetch(API + "/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provider: providerEl.value, messages: history })
    }).then(function (r) {
      return r.json().then(function (d) { return { ok: r.ok, data: d }; });
    }).then(function (res) {
      if (!res.ok) { throw new Error(res.data.error || "Request failed"); }
      waiting.textContent = res.data.answer || "(empty answer)";
      history.push({ role: "assistant", content: res.data.answer });
    }).catch(function (err) {
      history.pop();
      waiting.className = "message error";
      waiting.textContent = "Error: " + err.message;
    }).then(function () { busy = false; promptEl.focus(); });
  }

  function show(view) {
    var isChat = view === "chat";
    chatView.hidden = !isChat;
    listView.hidden = isChat;
    titleEl.textContent = { chat: "AI Chat", memory: "Memory", vault: "Knowledge Vault", prompts: "Prompt Library", chats: "Saved Chats", projects: "Projects", modules: "Modules" }[view];
    if (isChat) { return; }
    noteForm.hidden = view !== "memory";
    searchForm.hidden = view !== "vault";
    loadList(view);
  }

  function showChat(name) {
    getJSON("/chats/" + encodeURIComponent(name)).then(function (d) {
      listEl.textContent = "";
      var pre = document.createElement("pre");
      pre.className = "transcript";
      pre.textContent = d.text;
      var li = document.createElement("li");
      li.appendChild(pre);
      listEl.appendChild(li);
    }).catch(function (err) { addItem("Could not load chat: " + err.message); });
  }

  function usePrompt(name) {
    getJSON("/prompts/" + encodeURIComponent(name)).then(function (d) {
      promptEl.value = d.text;
      show("chat");
      promptEl.focus();
    }).catch(function (err) { addItem("Could not load prompt: " + err.message); });
  }

  function loadList(view) {
    listEl.textContent = "";
    var path = "/" + view;
    if (view === "vault" && searchEl.value.trim()) {
      path += "?q=" + encodeURIComponent(searchEl.value.trim());
    }
    getJSON(path).then(function (d) {
      var items = d.notes || d.chats || d.prompts || d.projects || d.modules || [];
      if (!items.length) { addItem("Nothing here yet."); }
      items.forEach(function (it, i) {
        if (view === "chats") { addItem(it, 0, function () { showChat(it); }); }
        else if (view === "prompts") { addItem(it, 0, function () { usePrompt(it); }); }
        else if (view === "vault") { addItem(it.title + (it.date ? " (" + it.date + ")" : "") + (it.link ? "  " + it.link : "")); }
        else if (typeof it === "string") { addItem(it); }
        else if (it.text) { addItem("[" + it.time + "] " + it.text, i + 1); }
        else { addItem(it.title + " (" + it.name + ")"); }
      });
    }).catch(function (err) { addItem("Could not load: " + err.message); });
  }

  function request(method, path, body) {
    return fetch(API + path, {
      method: method,
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined
    }).then(function (r) {
      return r.json().then(function (d) {
        if (!r.ok) { throw new Error(d.error || "HTTP " + r.status); }
        return d;
      });
    });
  }

  function addItem(text, noteNumber, onClick) {
    var li = document.createElement("li");
    li.textContent = text;
    if (onClick) {
      li.className = "clickable";
      li.title = "Click to use in chat";
      li.addEventListener("click", onClick);
    }
    if (noteNumber) {
      var del = document.createElement("button");
      del.className = "del";
      del.textContent = "Forget";
      del.addEventListener("click", function () {
        request("DELETE", "/memory/" + noteNumber).then(function () { loadList("memory"); })
          .catch(function (err) { addItem("Could not delete: " + err.message); });
      });
      li.appendChild(del);
    }
    listEl.appendChild(li);
  }

  Array.prototype.forEach.call(document.querySelectorAll("[data-view]"), function (b) {
    b.addEventListener("click", function () { show(b.getAttribute("data-view")); });
  });
  document.getElementById("clear").addEventListener("click", function () {
    history = [];
    chatEl.textContent = "";
    addMessage("ai", "History cleared.");
  });
  searchForm.addEventListener("submit", function (e) {
    e.preventDefault();
    loadList("vault");
  });
  noteForm.addEventListener("submit", function (e) {
    e.preventDefault();
    var text = noteEl.value.trim();
    if (!text) { return; }
    request("POST", "/memory", { text: text }).then(function () {
      noteEl.value = "";
      loadList("memory");
    }).catch(function (err) { addItem("Could not save: " + err.message); });
  });
  promptEl.addEventListener("keydown", function (e) { if (e.key === "Enter") { send(); } });

  checkBackend();
  setInterval(checkBackend, 15000);
})();
