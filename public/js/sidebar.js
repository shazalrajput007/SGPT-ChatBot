const listEl = document.getElementById("conversation-list");

export function renderSidebar(conversations, activeId, { onSelect, onDelete }) {
  listEl.innerHTML = "";

  if (!conversations.length) {
    const empty = document.createElement("div");
    empty.className = "sidebar-empty";
    empty.textContent = "Abhi koi chat nahi";
    listEl.appendChild(empty);
    return;
  }

  for (const conv of conversations) {
    const item = document.createElement("div");
    item.className = `conv-item ${conv.id === activeId ? "active" : ""}`;

    const titleBtn = document.createElement("button");
    titleBtn.type = "button";
    titleBtn.className = "conv-title";
    titleBtn.textContent = conv.title;
    titleBtn.title = conv.title;
    titleBtn.addEventListener("click", () => onSelect(conv.id));

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "conv-delete";
    delBtn.title = "Delete";
    delBtn.textContent = "×";
    delBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      onDelete(conv.id);
    });

    item.appendChild(titleBtn);
    item.appendChild(delBtn);
    listEl.appendChild(item);
  }
}

export function renderUserFooter(user, onLogout) {
  const footer = document.getElementById("sidebar-footer");
  footer.innerHTML = "";

  if (user.avatar_url) {
    const img = document.createElement("img");
    img.className = "user-avatar";
    img.src = user.avatar_url;
    img.alt = "";
    img.referrerPolicy = "no-referrer"; // Google ki avatar images ke liye zaroori
    footer.appendChild(img);
  }

  const name = document.createElement("span");
  name.className = "user-name";
  name.textContent = user.name || user.email;
  name.title = user.email;
  footer.appendChild(name);

  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "logout-btn";
  btn.textContent = "Logout";
  btn.addEventListener("click", onLogout);
  footer.appendChild(btn);
}