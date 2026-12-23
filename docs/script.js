"use strict";
(() => {
  const rows = [...document.querySelectorAll(".scene-table tbody tr")];
  if (!rows.length) return;
  const name = document.getElementById("scene-name");
  const description = document.getElementById("scene-description");
  const map = document.getElementById("scene-map");
  const preview = document.getElementById("scene-preview");
  const metadata = document.getElementById("scene-meta");
  const status = document.getElementById("scene-status");
  function select(row, updateHash) {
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
    preview.src = `assets/${scene}_animated.webp`;
    preview.alt = `Camera view from ${scene}`;
    metadata.textContent = `Collected ${row.dataset.date} · ${row.dataset.size} · ${row.dataset.duration} min · ${row.dataset.distance} km`;
    status.textContent = `${scene} selected. ${row.dataset.description}`;
    if (updateHash) history.replaceState(null, "", `#${scene}`);
  }
  function fromHash() {
    const row = rows.find(item => location.hash === `#berlin_${item.dataset.id}`);
    if (row) select(row, false);
  }
  rows.forEach(row => row.querySelector("button").addEventListener("click", () => {
    select(row, true);
    document.getElementById("scene-view").scrollIntoView({ block: "start" });
  }));
  window.addEventListener("hashchange", fromHash);
  fromHash();
})();
