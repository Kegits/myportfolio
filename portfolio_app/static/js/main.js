(function () {
  "use strict";

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Sticky nav shadow ---------- */
  const nav = document.getElementById("nav");
  const onScroll = () => nav && nav.classList.toggle("scrolled", window.scrollY > 12);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ---------- Cursor glow ---------- */
  const glow = document.getElementById("cursorGlow");
  if (glow && !reduceMotion && window.matchMedia("(pointer: fine)").matches) {
    window.addEventListener("mousemove", (e) => {
      glow.style.opacity = "1";
      glow.style.left = e.clientX + "px";
      glow.style.top = e.clientY + "px";
    });
  }

  /* ---------- Typing effect ---------- */
  const typed = document.getElementById("typed");
  const phrases = ["Data Engineer", "Web Developer", "ML Builder", "Problem Solver"];
  if (typed) {
    if (reduceMotion) {
      typed.textContent = phrases[0];
    } else {
      let pi = 0, ci = 0, deleting = false;
      const tick = () => {
        const word = phrases[pi];
        ci += deleting ? -1 : 1;
        typed.textContent = word.slice(0, ci);
        let delay = deleting ? 40 : 90;
        if (!deleting && ci === word.length) { deleting = true; delay = 1600; }
        else if (deleting && ci === 0) { deleting = false; pi = (pi + 1) % phrases.length; delay = 350; }
        setTimeout(tick, delay);
      };
      tick();
    }
  }

  /* ---------- Scroll reveal ---------- */
  const revealEls = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && !reduceMotion) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12 });
    revealEls.forEach((el) => io.observe(el));
  } else {
    revealEls.forEach((el) => el.classList.add("visible"));
  }

  /* ---------- Animated counters ---------- */
  const counters = document.querySelectorAll(".stat-num[data-count]");
  const animateCounter = (el) => {
    const target = parseInt(el.dataset.count, 10) || 0;
    if (reduceMotion || target === 0) { el.textContent = target; return; }
    const start = performance.now();
    const dur = 1200;
    const step = (now) => {
      const p = Math.min((now - start) / dur, 1);
      el.textContent = Math.round(target * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };
  counters.forEach(animateCounter);

  /* ---------- Projects: filter, search, sort, show more ---------- */
  const grid = document.getElementById("projectsGrid");
  if (!grid) return;

  const cards = Array.from(grid.querySelectorAll(".card"));
  const searchInput = document.getElementById("searchInput");
  const filterWrap = document.getElementById("filters");
  const sortSelect = document.getElementById("sortSelect");
  const emptyState = document.getElementById("emptyState");
  const loadMoreBtn = document.getElementById("loadMore");
  const loadMoreWrap = loadMoreBtn ? loadMoreBtn.parentElement : null;
  const PAGE_SIZE = 9;

  const state = { query: "", filter: "all", sort: "featured", limit: PAGE_SIZE };

  const applyView = () => {
    const q = state.query.trim().toLowerCase();
    let shown = 0;
    const matching = [];

    cards.forEach((card) => {
      const name = (card.dataset.name || "").toLowerCase();
      const desc = (card.dataset.desc || "").toLowerCase();
      const lang = card.dataset.language || "";
      const topics = (card.dataset.topics || "").toLowerCase();
      const isDemo = card.dataset.featured === "true";

      const matchesQuery = !q || name.includes(q) || desc.includes(q) || lang.toLowerCase().includes(q) || topics.includes(q);
      const matchesFilter =
        state.filter === "all" ||
        (state.filter === "demo" ? isDemo : lang === state.filter);

      if (matchesQuery && matchesFilter) matching.push(card);
      else card.hidden = true;
    });

    matching.forEach((card) => {
      card.order = matching.indexOf(card);
      card.style.order = state.sort === "name" ? "" : card.order;
    });

    if (state.sort === "name") {
      matching.sort((a, b) => (a.dataset.name || "").localeCompare(b.dataset.name || ""));
    } else if (state.sort === "recent") {
      matching.sort((a, b) => (b.dataset.pushed || "").localeCompare(a.dataset.pushed || ""));
    }
    matching.forEach((card, i) => grid.appendChild(card));

    matching.forEach((card, i) => {
      if (i < state.limit) { card.hidden = false; shown++; }
      else card.hidden = true;
    });

    if (emptyState) emptyState.hidden = shown !== 0;
    if (loadMoreWrap) loadMoreWrap.hidden = matching.length <= state.limit;
    if (loadMoreBtn) {
      const remaining = matching.length - state.limit;
      loadMoreBtn.textContent = remaining > 0 ? `Show ${remaining} more project${remaining === 1 ? "" : "s"}` : "Show all projects";
    }
  };

  let searchTimer;
  if (searchInput) {
    searchInput.addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        state.query = searchInput.value;
        state.limit = PAGE_SIZE;
        applyView();
      }, 120);
    });
  }

  if (filterWrap) {
    filterWrap.addEventListener("click", (e) => {
      const btn = e.target.closest(".chip");
      if (!btn) return;
      filterWrap.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
      btn.classList.add("active");
      state.filter = btn.dataset.filter;
      state.limit = PAGE_SIZE;
      applyView();
    });
  }

  if (sortSelect) {
    sortSelect.addEventListener("change", () => {
      state.sort = sortSelect.value;
      state.limit = PAGE_SIZE;
      applyView();
    });
  }

  if (loadMoreBtn) {
    loadMoreBtn.addEventListener("click", () => {
      state.limit += PAGE_SIZE;
      applyView();
    });
  }

  applyView();

  /* ---------- Card spotlight hover ---------- */
  if (!reduceMotion && window.matchMedia("(pointer: fine)").matches) {
    cards.forEach((card) => {
      card.addEventListener("mousemove", (e) => {
        const rect = card.getBoundingClientRect();
        card.style.setProperty("--mx", e.clientX - rect.left + "px");
        card.style.setProperty("--my", e.clientY - rect.top + "px");
      });
    });
  }

  /* ---------- Project modal ---------- */
  const modal = document.getElementById("projectModal");
  const els = {
    title: document.getElementById("modalTitle"),
    desc: document.getElementById("modalDesc"),
    topics: document.getElementById("modalTopics"),
    lang: document.getElementById("modalLang"),
    stars: document.getElementById("modalStars"),
    forks: document.getElementById("modalForks"),
    pushed: document.getElementById("modalPushed"),
    dot: document.getElementById("modalDot"),
    demo: document.getElementById("modalDemo"),
    code: document.getElementById("modalCode"),
  };

  const formatDate = (iso) => {
    if (!iso) return "—";
    const d = new Date(iso);
    if (isNaN(d)) return "—";
    return d.toLocaleDateString(undefined, { month: "short", year: "numeric" });
  };

  const openModal = (card) => {
    if (!modal) return;
    els.title.textContent = card.dataset.name || "";
    els.desc.textContent = card.dataset.desc || "No description yet.";
    els.lang.textContent = card.dataset.language || "—";
    els.stars.textContent = card.dataset.stars || "0";
    els.forks.textContent = card.dataset.forks || "0";
    els.pushed.textContent = formatDate(card.dataset.pushed);
    if (els.dot) els.dot.style.setProperty("--dot", card.dataset.color || "#8b5cf6");
    els.code.href = card.dataset.url || "#";

    if (card.dataset.homepage) {
      els.demo.href = card.dataset.homepage;
      els.demo.hidden = false;
    } else {
      els.demo.hidden = true;
    }

    els.topics.innerHTML = "";
    (card.dataset.topics || "").split(",").map((t) => t.trim()).filter(Boolean).forEach((t) => {
      const span = document.createElement("span");
      span.className = "topic";
      span.textContent = "#" + t;
      els.topics.appendChild(span);
    });

    modal.hidden = false;
    document.body.style.overflow = "hidden";
    modal.querySelector(".modal-close").focus();
  };

  const closeModal = () => {
    if (!modal) return;
    modal.hidden = true;
    document.body.style.overflow = "";
  };

  cards.forEach((card) => {
    const detailsBtn = card.querySelector(".details-btn");
    if (detailsBtn) detailsBtn.addEventListener("click", () => openModal(card));
    card.addEventListener("dblclick", (e) => {
      if (e.target.closest("a")) return;
      openModal(card);
    });
  });

  if (modal) {
    modal.addEventListener("click", (e) => {
      if (e.target.hasAttribute("data-close")) closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !modal.hidden) closeModal();
    });
  }

  /* ---------- Auto-update: reload when a new deploy or new GitHub data is live ---------- */
  const versionMeta = document.querySelector('meta[name="app-version"]');
  const dataMeta = document.querySelector('meta[name="data-version"]');
  const currentVersion = versionMeta ? versionMeta.content : "";
  const currentData = dataMeta ? dataMeta.content : "";
  const CHECK_EVERY = 60000;
  let reloading = false;

  const isEditing = () => {
    const el = document.activeElement;
    return !!el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT");
  };

  const checkForUpdates = async () => {
    if (reloading || document.hidden || (!currentVersion && !currentData)) return;
    if (isEditing()) return; // do not interrupt typing; check again next time
    try {
      const res = await fetch("/version/", { cache: "no-store", headers: { Accept: "application/json" } });
      if (!res.ok) return;
      const info = await res.json();
      const versionChanged = currentVersion && info.version && info.version !== currentVersion;
      const dataChanged = currentData && info.data && info.data !== currentData;
      if (versionChanged || dataChanged) {
        reloading = true;
        window.location.reload();
      }
    } catch (err) {
      /* server unreachable for a moment: try again later */
    }
  };

  setInterval(checkForUpdates, CHECK_EVERY);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) checkForUpdates();
  });
})();
