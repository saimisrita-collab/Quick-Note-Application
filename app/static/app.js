(() => {
  const content = document.getElementById("note-content");
  const counter = document.getElementById("char-counter");
  if (content && counter) {
    const update = () => { counter.textContent = `${content.value.length.toLocaleString()} / 20,000`; };
    content.addEventListener("input", update);
    update();
  }
})();
