(() => {
  const body = document.body;
  const loggedIn = body.dataset.loggedIn === "1";

  const rotatorPhrases = [
    "regional environment",
    "soil & nutrients",
    "temperature & air",
    "rainfall & pH",
  ];

  const chipMessagesLoggedIn = {
    soil: "Great — add your N, P, and K below. These drive how plants access food from the soil.",
    weather: "Perfect — temperature and humidity shape how crops transpire and grow each season.",
    rain: "Nice — rainfall and pH tell us how water and acidity suit different crops in your area.",
  };

  const chipMessagesGuest = {
    soil: "Soil nutrients matter — after you log in, you will enter N, P, and K in the form below.",
    weather: "Weather drives growth — log in to add temperature and humidity when you are ready.",
    rain: "Rain and pH shape water balance — log in to complete those fields with your readings.",
  };

  function authQuery() {
    const next = encodeURIComponent(body.dataset.authNext || "/");
    const anchor = encodeURIComponent(body.dataset.authAnchor || "recommend");
    const login = body.dataset.loginUrl || "/login";
    const reg = body.dataset.registerUrl || "/register";
    const q = `?next=${next}&anchor=${anchor}`;
    return { login: login + q, register: reg + q };
  }

  function initHero() {
    const rotator = document.getElementById("hero-rotator");
    const hint = document.getElementById("hero-hint");
    const chips = document.querySelectorAll(".hero-chip");
    if (!rotator) return;

    const chipMessages = loggedIn ? chipMessagesLoggedIn : chipMessagesGuest;

    let idx = 0;
    const tick = () => {
      idx = (idx + 1) % rotatorPhrases.length;
      rotator.style.opacity = "0";
      setTimeout(() => {
        rotator.textContent = rotatorPhrases[idx];
        rotator.style.opacity = "1";
      }, 220);
    };
    setInterval(tick, 3200);

    chips.forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.getAttribute("data-focus");
        chips.forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");
        if (hint && key && chipMessages[key]) {
          hint.textContent = chipMessages[key];
        }
        const map = {
          soil: ["N", "P", "K"],
          weather: ["temperature", "humidity"],
          rain: ["rainfall", "ph"],
        };
        const names = map[key] || [];
        if (!loggedIn) {
          const gate = document.querySelector(".login-gate");
          if (gate) gate.scrollIntoView({ behavior: "smooth", block: "center" });
          return;
        }
        names.forEach((name) => {
          const input = document.querySelector(`#predict-form input[name="${name}"]`);
          if (input) {
            input.focus();
            input.animate(
              [{ boxShadow: "0 0 0 0 rgba(45, 106, 79, 0.6)" }, { boxShadow: "0 0 0 6px rgba(45, 106, 79, 0)" }],
              { duration: 600 }
            );
          }
        });
      });
    });
  }

  const form = document.getElementById("predict-form");
  const result = document.getElementById("result");
  const cropOut = document.getElementById("crop-out");
  const algoOut = document.getElementById("algo-out");
  const err = document.getElementById("form-error");
  const altWrap = document.getElementById("alt-wrap");
  const altList = document.getElementById("alt-list");

  if (form && err) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      err.hidden = true;
      result.hidden = true;
      const fd = new FormData(form);
      const payload = {};
      for (const [k, v] of fd.entries()) payload[k] = v;
      try {
        const res = await fetch("/api/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
          credentials: "same-origin",
        });
        const data = await res.json();
        if (res.status === 401 && data.login_required) {
          const { login } = authQuery();
          err.innerHTML = `Please <a href="${login}">log in</a> to get recommendations.`;
          err.hidden = false;
          return;
        }
        if (!data.ok) {
          err.textContent = data.error || "Could not get recommendation.";
          err.hidden = false;
          return;
        }
        cropOut.textContent = data.recommended_crop.replace(/_/g, " ");
        algoOut.textContent = data.algorithm ? `Model used: ${data.algorithm}.` : "";
        altList.innerHTML = "";
        if (data.top_predictions && data.top_predictions.length > 1) {
          altWrap.hidden = false;
          data.top_predictions.slice(1).forEach((p) => {
            const li = document.createElement("li");
            li.textContent = `${p.crop} — ${(p.probability * 100).toFixed(1)}%`;
            altList.appendChild(li);
          });
        } else {
          altWrap.hidden = true;
        }
        result.hidden = false;
        result.scrollIntoView({ behavior: "smooth", block: "nearest" });
      } catch {
        err.textContent = "Network error. Is the server running?";
        err.hidden = false;
      }
    });
  }

  function scrollHash() {
    if (window.location.hash === "#recommend") {
      const el = document.getElementById("recommend");
      if (el) setTimeout(() => el.scrollIntoView({ behavior: "smooth", block: "start" }), 200);
    }
  }

  function boot() {
    initHero();
    scrollHash();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
