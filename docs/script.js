"use strict";
(() => {
  const rows = [...document.querySelectorAll(".scene-table tbody tr")];
  const name = document.getElementById("scene-name");
  const description = document.getElementById("scene-description");
  const map = document.getElementById("scene-map");
  const preview = document.getElementById("scene-preview");
  const metadata = document.getElementById("scene-meta");
  const status = document.getElementById("scene-status");
  const toggle = document.getElementById("preview-toggle");
  let current = rows[0];
  let playing = false;
  function setPreview(active) {
    playing = active;
    preview.src = `assets/berlin_${current.dataset.id}_${active ? "animated" : "preview"}.webp`;
    toggle.textContent = active ? "Stop preview" : "Play preview";
    toggle.setAttribute("aria-pressed", String(active));
  }
  function select(row, updateHash) {
    current = row;
    rows.forEach(item => {
      const selected = item === row;
      item.classList.toggle("selected", selected);
      item.querySelector("button").setAttribute("aria-pressed", String(selected));
    });
    const scene = `berlin_${row.dataset.id}`;
    name.textContent = scene;
    description.textContent = row.dataset.description;
    map.src = `assets/${scene}_map.webp`;
    map.alt = `Reference trajectory for ${scene} on a map of Berlin waterways`;
    preview.alt = `Camera view from ${scene}`;
    metadata.textContent = `Collected ${row.dataset.date} · ${row.dataset.duration} min · ${row.dataset.distance} km`;
    setPreview(false);
    status.textContent = `${scene} selected. ${row.dataset.description}`;
    if (updateHash) history.replaceState(null, "", `#${scene}`);
  }
  function fromHash() {
    const row = rows.find(item => location.hash === `#berlin_${item.dataset.id}`);
    if (row) select(row, false);
  }
  rows.forEach(row => row.querySelector("button").addEventListener("click", () => { select(row, true); document.getElementById("scene-view").scrollIntoView({ block: "start" }); }));
  toggle.hidden = false;
  toggle.addEventListener("click", () => setPreview(!playing));
  // Stop animation when the page is hidden or reduced-motion is requested.
  document.addEventListener("visibilitychange", () => { if (document.hidden && playing) setPreview(false); });
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  reduced.addEventListener("change", event => { if (event.matches && playing) setPreview(false); });
  window.addEventListener("hashchange", fromHash);
  fromHash();
})();
