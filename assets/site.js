// OpenCollimator website script: night mode, before/after comparison, release links.
const REPO = "KMasztalerz/opencollimator";

// Red night-vision mode, remembered between visits
(function nightMode() {
  const root = document.documentElement;
  const store = {
    get: () => { try { return localStorage.getItem("oc-night"); } catch (e) { return null; } },
    set: (v) => { try { localStorage.setItem("oc-night", v); } catch (e) { /* storage unavailable */ } },
  };
  if (store.get() === "1") root.classList.add("night");
  document.querySelectorAll("[data-night-toggle]").forEach((btn) => {
    const sync = () => {
      const on = root.classList.contains("night");
      btn.setAttribute("aria-pressed", String(on));
      btn.textContent = on ? "Normal colours" : "Red light mode";
    };
    sync();
    btn.addEventListener("click", () => {
      root.classList.toggle("night");
      store.set(root.classList.contains("night") ? "1" : "0");
      sync();
    });
  });
})();

// Before/after slider with defocused / in-focus views
(function compare() {
  const box = document.querySelector("[data-compare]");
  if (!box) return;
  const ba = box.querySelector(".ba");
  const range = ba.querySelector("input[type=range]");
  const before = ba.querySelector("img.before");
  const after = ba.querySelector("img.after");
  const caption = box.querySelector(".caption");
  const views = {
    defocus: {
      before: "assets/defocus-before.png",
      after: "assets/defocus-after.png",
      text: "Defocused star with a tilted mirror (left) and after collimation (right).",
    },
    focus: {
      before: "assets/focus-before.png",
      after: "assets/focus-after.png",
      text: "Focused star with a tilted mirror (left) and after collimation (right).",
    },
  };
  range.addEventListener("input", () => ba.style.setProperty("--pos", range.value + "%"));
  box.querySelectorAll("[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const v = views[btn.dataset.view];
      before.src = v.before;
      after.src = v.after;
      caption.textContent = v.text;
      box.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
    });
  });
})();

// Fill download buttons from the latest GitHub release, if there is one
(async function releases() {
  const slots = document.querySelectorAll("[data-asset]");
  const versionEls = document.querySelectorAll("[data-version]");
  if (!slots.length && !versionEls.length) return;
  try {
    const res = await fetch(`https://api.github.com/repos/${REPO}/releases/latest`);
    if (!res.ok) return; // no release yet: buttons keep pointing at the releases page
    const rel = await res.json();
    versionEls.forEach((el) => (el.textContent = rel.tag_name));
    slots.forEach((a) => {
      const re = new RegExp(a.dataset.asset, "i");
      const asset = (rel.assets || []).find((x) => re.test(x.name));
      if (asset && /^https:\/\//.test(asset.browser_download_url)) {
        a.href = asset.browser_download_url;
        const size = a.querySelector("[data-size]");
        if (size) size.textContent = `${(asset.size / 1048576).toFixed(0)} MB`;
      }
    });
  } catch (e) {
    /* offline or rate-limited: keep the fallback links */
  }
})();

// Hide screenshots that have not been added yet
document.querySelectorAll("img[data-fallback]").forEach((img) => {
  const hide = () => (img.closest("figure") || img).remove();
  if (img.complete && img.naturalWidth === 0) hide();
  else img.addEventListener("error", hide);
});
